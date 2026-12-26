"""Compare index.html with the versions of the two repositories it links to.

    python check.py path/to/SeldenLean path/to/selden-transfer-audit

The page repeats things that live in the library: theorem names and line numbers, the five-case
example and its prices, and figures from the reader data. Its drawings show the same things. This
script reads each of them again from the repositories, at the commits the page links to, and exits 1
with a list of what is different. It reads the drawings back from the page and does not use draw.py,
so a mistake there is caught too. It needs Python 3.9, Git, and clones that have the two commits.
"""
import csv
import functools
import html
import io
import json
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = "https://github.com/vinicius-pi/SeldenLean"
# Other pages link to these parts of the site, so they have to keep working.
ANCHORS = ["top", "workbench", "capstone", "topology", "article-6", "transfer-audit", "reproduce", "contact"]
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()

source = (HERE / "index.html").read_text(encoding="utf-8")
text = " ".join(html.unescape(re.sub(r"<[^>]+>", "", source)).split())
problems = []


def check(ok, problem):
    if not ok:
        problems.append(problem)


@functools.lru_cache(None)
def read(path, clone=None, commit=None):
    """A file of the library, or of another clone, at the commit the page links to."""
    clone, commit = clone or library, commit or pin
    shown = subprocess.run(["git", "-C", clone, "show", f"{commit}:{path}"], capture_output=True)
    if shown.returncode:
        sys.exit(f"Cannot read {path} at {commit} in {clone}. Does that clone need a git fetch?\n"
                 + shown.stderr.decode("utf-8", "replace").strip())
    return shown.stdout.decode("utf-8")


def lines_of(path, name):
    """Where a theorem and its doc comment are, as in a GitHub link. The rest of a theorem is indented."""
    lines = read(path).split("\n")
    at = next((i for i, line in enumerate(lines) if re.match(rf"theorem {re.escape(name)}\b", line)), None)
    if at is None:
        return "nowhere"
    first = max((i for i in range(at) if lines[i].startswith("/--")), default=at)
    last = at
    while last + 1 < len(lines) and lines[last + 1][:1] in ("", " "):
        last += 1
    while not lines[last]:
        last -= 1
    return f"L{first + 1}-L{last + 1}"


def check_links():
    for path, end in re.findall(rf'{REPO}/blob/{pin}/([^"#]+)(?:#L\d+-L(\d+))?"', source):
        check(int(end or 0) <= read(path).count("\n"), f"{path} has no line {end}")
    check(source.count("statement</a>") == source.count("proof</a>") == len(results), "a result is not in the usual form")


def check_results():
    listed = [name.removeprefix("Selden.") for name in json.loads(read("comparator.json"))["theorem_names"]]
    names = [name for name, _, _ in results]
    check(sorted(names) == sorted(listed), f"the page has {names} and the library has {listed}")
    check(f"the {WORDS[len(listed)]} statements" in text, f"the library has {len(listed)} statements")
    for name, statement, proof in results:
        short, path = name.split(".")[-1], proof.split("#")[0]
        for what, link, target in [("statement", statement, "Challenge.lean"), ("proof", proof, path)]:
            want = f"{target}#{lines_of(target, short)}"
            check(link == want, f"the {what} of {name} is at {want}, not {link}")
        check(path.startswith("Selden/"), f"the proof of {name} is linked to {path}")
    size = sum(read(path).count("\n") for path in ("Selden/Basic.lean", "Challenge.lean"))
    stated = number(r"about (\d+) lines in all", text)
    check(abs(size - stated) <= 10, f"the definitions and statements take {size} lines, not about {stated}")


def check_five_cases():
    examples = read("Selden/Examples.lean")
    rules = re.findall(r"\| (true|false|_), (K\d|_) => \[(\w)\]", examples)
    missing = lambda reader, case: next(x for r, k, x in rules if r in (reader, "_") and k in (case, "_"))
    cases = re.search(r"ofGaps \[true, false\] \[([\w, ]+)\]", examples)[1].split(", ")
    want = [(case, missing("true", case), missing("false", case)) for case in cases]
    rows = re.findall(r'scope="row">(K\d)</th><td[^>]*>(\w)</td><td[^>]*>(\w)</td></tr>', source)
    check(rows == want, f"the five cases are {want}, not {rows}")

    # Each opening plane has one label. A shared fact has just one marker.
    scene = ET.fromstring('<svg' + part('<div class="scene">', '</svg>').split('<svg', 1)[1] + '</svg>')
    sheets = [(g.get("data-sheet"), g.findtext('text[@class="case-id"]')) for g in scene.findall('g[@data-sheet]')]
    check(sheets == [(case, case) for case in reversed(cases)], "the case planes or their labels are wrong")
    shown = [(g.get("data-facts"), [node.text for node in g.iter("text")]) for g in scene.findall('g[@data-facts]')]
    check(shown == [(case, list(dict.fromkeys([a, b]))) for case, a, b in want],
          f"the opening diagram shows the wrong missing facts: {shown}")

    prices = [int(p) for p in re.findall(r"some (\d+)", re.search(r"\[some \d+(, some \d+)+\]", examples)[0])]
    aside, facts = (list(map(int, re.findall(r"<td>(\d+)</td>", re.search(rf"{row}</th>.*", source)[0])))
                    for row in ("Cases set aside", "Facts to cite"))
    check(aside == list(range(len(facts))), "the first row of the price table should count 0, 1, 2")
    check(facts == prices[:len(facts)] and set(prices[len(facts):]) <= {facts[-1]}, f"the prices are {prices}, not {facts}")
    check(number(r"cases := \[K1, K2, K5\] \}\.price [^=]*= some (\d+)", examples) == prices[0], "the wrong two do save something")

    # What the script starts from: every fact cited, and the price with nothing set aside.
    letters = cited(part('<div id="letters"', "</div>"))
    check(letters == list(dict.fromkeys(x for row in want for x in row[1:])), f"the opinion does not cite {letters}")
    check(number(r'id="count">(\d+)<', source) == prices[0], f"the example starts at {prices[0]}")

    # The two lines part at a case exactly when the two readers name different facts. The table gives such
    # a case 17 parts of the width, and any other case 10.
    at, disputed = 0, {}
    for case, a, b in want:
        room = 170 if a != b else 100
        if a != b:
            disputed[case] = (at, at + room)
        at += room
    for name in ("cases-across", "cases-down"):
        groups = re.findall(r'<g data-case="(\w+)"><path class="first"', drawing(name))
        check(dict(zip(groups, parted(name))) == disputed, f"in {name} the lines should part at {disputed}")

    # What is left to cite with none, one and two cases set aside.
    steps = re.findall(r"<div[^>]*>(.*?)</div>\s*<b>(\d+)</b> <small>(.*?) set aside", part('class="steps"', "</ol>"), re.S)
    check([int(price) for _, price, _ in steps] == facts, f"the exchange rate is {facts}")
    for squares, _, gone in steps:
        left = {fact for case, *pair in want if case not in gone for fact in pair}
        check(sorted(cited(squares)) == sorted(left), f"with {gone} set aside an opinion cites {sorted(left)}")


def check_two_lawyers():
    example = read("Selden/Examples.lean").split("namespace Notice")[1]
    had = re.search(r"\[if w then (\w+) else (\w+)\]", example).groups()
    yours = re.search(r"def dispute[^⟨]*⟨\[(\w+), (\w+)\]", example).groups()
    lacked = [next(fact for fact in yours if fact != own) for own in had]
    figure = part('class="lawyers"', "</figure>")
    check(re.findall(r"<small>(?:Gave |Kept a )(\w+)</small>", figure) == list(had),
          f"the two lawyers say the earlier plaintiff had {had}")
    check(re.findall(r"</small>no (\w+)<", figure) == lacked == cited(figure), f"the two lawyers dispute {lacked}")
    check(parted("lawyers") == [(0, 170)], "the lawyers' lines should part at the one case")
    check('transform="matrix(0 1 1 0 0 20)"' in figure, "the two readings must align with the lawyers")
    check('price dispute .plaintiff 0 = some 1' in example and 'price dispute .plaintiff 0 = some 2' in example,
          "check the number of facts for a single reading and both together")


def check_many_readers():
    """In one drawing every reader ends at a fact of their own. In the other they all end at the same one."""
    for name, end in (("ceiling", r" ([\d.]+)H100"), ("agree", r" 80 (50)")):
        readers = re.findall(r'<path stroke="(\S+)" d="M16 50C[^ ]+ 50 \d+ ([\d.]+) ', drawing(name))
        ends = re.findall(rf'<path stroke="(\S+)" d="M16 50C[^"]*{end}"/>', drawing(name))
        squares = re.findall(r'<path class="square[^"]*"(?: stroke="(\S+)")? d="M100 ([\d.]+)h', drawing(name))
        check(len(set(readers)) == len(ends) == 12 and squares == (readers if name == "ceiling" else [("", "50")]),
              f"in {name} the lines and the squares do not match")
        caption = part(f'data-draw="{name}"', "</figure>")
        facts = f"{len(squares)} facts" if name == "ceiling" else "1 extra fact at most"
        check(f"<figcaption><span>{len(readers)} readings</span> <span>{facts}</span></figcaption>" in caption,
              f"check the caption for {name} with scripts disabled")


def check_two_tests():
    tests = read("Selden/TestCase.lean").split("namespace TwoTests")[1]
    had = lambda name: re.search(rf"def {name} : Facts Factor :=\s*⟨\[([\w, ]+)\]", tests)[1].split(", ")
    wins = re.search(r"yours ↔ f = if w then (\w+) else (\w+)", tests).groups()
    first, second = part('class="tests"', "</figure>").split('class="test"')[1:]
    shown = lambda test: re.sub(r"<[^>]+>", " ", re.search(r"<code>(.*?)</code>", test)[1]).split()
    check(shown(first) == had("strangers"), f"the first test has the facts {had('strangers')}")
    check(sorted(shown(second)) == sorted(had("withYours")), f"the second test has the facts {had('withYours')}")
    check(tuple(cited(first)) == wins and not cited(second), f"after the first test you cite one of {wins}, then nothing")
    for name, test, end, crosses in (("test-first", first, "100", 0), ("test-second", second, "90", 2)):
        lines = re.findall(r'class="(\w+)" d="M8 50C[^H]*H(\d+)"', drawing(name))
        check(lines == [("first", end), ("second", end)] and stops(test) == crosses,
              "the lines should go through the first test and stop after the second")


def check_readers():
    report = read("data/article6.txt")
    people = number(r"judgments by (\d+) people", report)
    read_by_all = number(r"read by all \d+ people: (\d+)", report)
    shared = number(r"read by two people or more: (\d+)", report)
    accounts = [int(n) for n in re.search(r"different accounts of the facts: ([\d, ]+)", report)[1].split(", ")]
    same = number(r"recorded the same facts: (\d+)", report)
    about_winner = number(r"only what the winner had: (\d+)", report)
    about_loser = number(r"only what the loser had: (\d+)", report) + number(r"both: (\d+)", report)
    loser, winner = (number(rf"recorded for the {side}: (\d+)", report) for side in ("loser", "winner"))
    check(min(accounts) > 1, "there is a judgment on which everyone recorded the same facts")
    for sentence in [
        f"{people} people read the same {read_by_all} judgments. Each line is one person",
        f"{people} people annotated judgments",
        f"All {people} read the same {read_by_all} judgments. On none of the {read_by_all} did everyone record the same facts",
        f"one judgment came back in {max(accounts)} different versions",
        f"in {about_loser} of the {shared} judgments that more than one person read",
        f"{loser} of them, against {winner:,} for the winner",
    ]:
        check(sentence in text, f"the data says: {sentence}")
    review = "No mathematician or lawyer has reviewed the definitions independently."
    check((review in text) == (review in read("docs/research-metadata.yaml")), "the page and the metadata disagree about review")

    # One dot for each judgment, in three groups, and a number under each group.
    groups = [same, about_winner, about_loser]
    figure = part('class="judgments"', "</figure>")
    drawn = [line.count("M") for line in re.findall(r'<path class="\w+" d="([^"]+)"', drawing("judgments"))]
    check(drawn == groups == [int(n) for n in re.findall(r"<b>(\d+)</b>", figure)] and sum(groups) == shared,
          f"the {shared} judgments fall into groups of {groups}")
    columns = [int(n) for n in re.findall(r"(\d+)fr", figure)]
    check(columns[::2] == groups and sum(columns) == number(r'viewBox="0 0 (\d+) ', figure),
          "the numbers are not under their groups")
    markers = re.findall(r'<path class="(\w+)" d="([^"]+)"', drawing("judgments"))
    check([name for name, _ in markers] == ["same", "winner", "loser"], "judgment groups out of order")
    for i, (name, path) in enumerate(markers):
        left = sum(columns[:2*i])
        dots = [(float(x), int(y)) for x, y in re.findall(r"M([\d.]+) (\d+)h\.01", path)]
        check(len(set(dots)) == groups[i] and all(left < x < left + groups[i] and y in range(5, 100, 10)
                                                  for x, y in dots), f"check the dots for {name}")
        check(all(abs(x - a) >= 8 or abs(y - b) >= 10 for n, (x, y) in enumerate(dots)
                  for a, b in dots[:n]), f"overlapping dots for {name}")
    only_loser = number(r"only what the loser had: (\d+)", report)
    both_sides = number(r"both: (\d+)", report)
    check(f"Of the {about_loser}, {only_loser} concerned the loser’s facts alone and {both_sides} concerned both sides." in text,
          "check the breakdown of disagreements involving the loser")
    bars = re.findall(r'--share: ([\d.]+)%"><b>([\d,]+)</b>', source)
    check(bars == [("100", f"{winner:,}"), (f"{100 * loser / winner:.2f}", str(loser))],
          f"the bars should show {winner} and {loser}")


def check_hero():
    """One line for each reader, in the order of their numbers. At each judgment two lines touch exactly
    when the two readers recorded the same facts."""
    facts = {}
    for row in csv.DictReader(io.StringIO(read("data/article6.csv"))):
        facts.setdefault(row["judgment"], {})[row["reader"]] = (row["met"], row["not met"])
    people = sorted({person for judgment in facts.values() for person in judgment})
    # A judgment, or a place in the drawing, becomes a list that says for each reader who is the first one like them.
    alike = lambda values: [values.index(value) for value in values]
    want = [alike([judgment[p] for p in people]) for judgment in facts.values() if len(judgment) == len(people)]

    people_lines, marks_line = drawing("readers").split('class="marks"')
    lines = re.findall(r'<path d="([^"]+)" stroke=', people_lines)
    marks = {}
    for x, top, bottom in re.findall(r"M(\d+) ([\d.]+)V([\d.]+)", marks_line):
        marks.setdefault(int(x), []).append((float(top), float(bottom)))
    drawn = []
    for x, bundles in sorted(marks.items()):
        heights = [height(line, x) for line in lines]
        # A mark covers the lines of one version and nothing else, from 2 above the first to 2 below the last.
        members = [sorted(y for y in heights if top < y < bottom) for top, bottom in bundles]
        check(all(ys and abs(ys[0] - top - 2) < .2 and abs(bottom - ys[-1] - 2) < .2 for ys, (top, bottom) in zip(members, bundles))
              and sorted(sum(members, [])) == sorted(set(heights)), f"a mark is not on its lines, {x} units from the left")
        apart = [below[0] - above[-1] for above, below in zip(members, members[1:]) if above and below]
        check(min(apart, default=99) > 10 and all(b - a < 3 for ys in members for a, b in zip(ys, ys[1:])),
              "it is unclear which lines touch")
        drawn.append(alike([next((i for i, ys in enumerate(members) if y in ys), None) for y in heights]))
    check(sorted(drawn) == sorted(want), "at some judgment the lines do not touch exactly where the readers agree")
    shown = [int(n) for n in re.findall(r"<li>(\d+)", part('id="versions"', "</ol>"))]
    check(shown == [len(set(versions)) for versions in drawn], f"the counts over the judgments are wrong: {shown}")


def check_related():
    """Four readings of a rule. A line stops where the approved plan fails on that reading."""
    commit, path = re.search(r"selden-transfer-audit/blob/(\w{40})/(lean/\w+\.lean)", source).groups()
    fixture = read(path, audit, commit)
    passes = re.search(r"each_reading :.*?=\s*\[((?:true|false)[\w, ]+)\]", fixture, re.S)[1].split(", ")
    ends = re.findall(r'd="M0 \d+H(\d+)"', drawing("plan"))
    check(ends == ["100" if ok == "true" else "72" for ok in passes], f"the plan passes on the readings {passes}")
    check(stops(part('class="plan"', "</figure>")) == passes.count("false"), "every line that stops needs a cross")
    receipt = json.loads(read("evidence/agent.receipt.json", audit, commit))["witness"]
    rows = re.findall(r'<li><span>([^<]+) <small>([^<]+)</small></span> <span>([^<]+)</span></li>',
                      part('class="plan"', "</figure>"))
    labels = [(f"{unit} · {scope}", outcome) for unit, scope, outcome in rows]
    check(labels ==
          [(name, "Accept" if result else "Reject") for name, result in receipt["individual_accepts"].items()],
          "audit labels must match the signed-off plan's individual outcomes")
    check([outcome for _, outcome in labels] == ["Accept" if result == "true" else "Reject" for result in passes],
          "audit labels disagree with Lean")


def check_page():
    ids = re.findall(r'\bid="([^"]+)"', source)
    check(len(ids) == len(set(ids)), "an id is used twice")
    wanted = ANCHORS + re.findall(r'href="#([^"]+)"', source) + re.findall(
        r"(?:byId\('|querySelector(?:All)?\('#)([\w-]+)", (HERE / "workbench.js").read_text(encoding="utf-8"))
    for name in wanted:
        check(name in ids, f"nothing on the page has the id {name}")
    for name in re.findall(r'(?:href|src|content)="(?:https://seldenlean\.tech/)?([\w-]+\.\w+)"', source):
        check((HERE / name).is_file(), f"there is no file {name}")
    for name in re.findall(r'data-draw="([^"]+)"', source):
        check(name in read_back, f"no check reads the drawing {name}")
    card = struct.unpack(">II", (HERE / "preview.png").read_bytes()[16:24])
    want = tuple(number(rf'og:image:{side}" content="(\d+)"', source) for side in ("width", "height"))
    check(card == want, f"preview.png is {card}, not {want}")


def part(start, end):
    """The page from one string to the next."""
    if start not in source:
        sys.exit(f"Cannot find {start!r} on the page. If a drawing changed, change its check with it.")
    return source.split(start, 1)[1].split(end, 1)[0]


def drawing(name):
    read_back.add(name)
    return part(f'data-draw="{name}"', "</svg>")


def cited(squares):
    """The facts in solid squares: what an opinion cites."""
    return re.findall(r'class="fact cited[^"]*">(\w+)<', squares)


def stops(figure):
    """How many crosses mark the end of a line that stops early."""
    return figure.count('class="stop"')


def parted(name):
    """Where the two readers' lines part, from and to. One white line has to fill the rest."""
    figure, down, gaps = drawing(name), name.endswith("down"), []
    for lines in zip(*(re.findall(rf'class="{reader}" d="([^"]+)"', figure) for reader in ("first", "second"))):
        points = [[tuple(map(int, p))[::-1 if down else 1] for p in re.findall(r"(-?\d+) (-?\d+)", line)] for line in lines]
        sides = [sorted({side for _, side in line}) for line in points]
        check(sides == [[16, 50], [50, 84]], f"in {name} the two readers have changed places, or do not part")
        gaps.append((points[0][0][0], points[0][-1][0]))
        check(gaps[-1] == (points[1][0][0], points[1][-1][0]), f"in {name} the two lines do not meet")
    white = "".join(re.findall(r'class="both" d="([^"]*)"', figure))
    white = re.findall(r"M50 (-?\d+)V(-?\d+)" if down else r"M(-?\d+) 50H(-?\d+)", white)
    # The white line covers the first and last 2 units of the curves.
    between = [(int(before[1]) - 2, int(after[0]) + 2) for before, after in zip(white, white[1:])]
    check(between == gaps, f"in {name} the white line is not where the readers agree")
    return gaps


def height(line, x):
    """How far down a reader's line is at a judgment. It runs level there."""
    here, y = map(float, re.match(r"M(\S+) (\S+?)[HC]", line).groups())
    for level, curve in re.findall(r"H(\S+?)(?=[HC]|$)|C([^HC]+)", line):
        if level and here <= x <= float(level):
            return y
        here, y = (float(level), y) if level else map(float, curve.split()[-2:])
    sys.exit(f"A reader's line is not level at {x}.")


def number(pattern, where):
    found = re.search(pattern, where)
    if not found:
        sys.exit(f"Cannot find {pattern!r}. If the wording changed, change this check with it.")
    return int(found[1])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    library, audit = sys.argv[1:]
    pins = set(re.findall(rf"{REPO}/(?:blob|commit)/(\w+)", source) + re.findall(r"git checkout (\w+)", source))
    if len(pins) != 1 or not re.fullmatch(r"[0-9a-f]{40}", *pins):
        sys.exit(f"The page should link to one full commit of SeldenLean. It links to {sorted(pins)}")
    pin = pins.pop()
    results = re.findall(rf'<li><code>([\w.]+)</code> <a href="{REPO}/blob/{pin}/([^"]+)"[^>]*>statement</a> '
                         rf'<a href="{REPO}/blob/{pin}/([^"]+)"[^>]*>proof</a></li>', source)
    read_back = set()
    for run in (check_links, check_results, check_hero, check_two_lawyers, check_five_cases, check_many_readers,
                check_two_tests, check_readers, check_related, check_page):
        run()
    if problems:
        sys.exit("index.html does not match SeldenLean " + pin[:7] + ":\n  " + "\n  ".join(problems))
    print(f"index.html matches SeldenLean {pin[:7]}: {len(results)} results and their line numbers, "
          f"the five cases, the prices, the reader data and all {len(read_back)} drawings")
