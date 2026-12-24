"""Compare index.html with the version of SeldenLean it links to.

    python check.py path/to/SeldenLean

The page repeats things that live in the library: theorem names and line numbers, the five-case
example and its prices, and figures from the reader data. This script reads each of them again from
the library, at the commit the page links to, and exits 1 with a list of what is different. It needs
Python 3.9, Git, and a clone of SeldenLean that has the commit.
"""
import functools
import html
import json
import re
import struct
import subprocess
import sys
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
def read(path):
    """A file of the library at the commit the page links to."""
    shown = subprocess.run(["git", "-C", library, "show", f"{pin}:{path}"], capture_output=True)
    if shown.returncode:
        sys.exit(f"Cannot read {path} at {pin} in {library}. Does that clone need a git fetch?\n"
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
    rows = re.findall(r'<th scope="row">(K\d)</th><td[^>]*>(\w)</td><td[^>]*>(\w)</td></tr>', source)
    check(rows == want, f"the five cases are {want}, not {rows}")

    prices = [int(p) for p in re.findall(r"some (\d+)", re.search(r"\[some \d+(, some \d+)+\]", examples)[0])]
    aside, facts = (list(map(int, re.findall(r"<td>(\d+)</td>", re.search(rf"{row}</th>.*", source)[0])))
                    for row in ("Cases set aside", "Facts to cite"))
    check(aside == list(range(len(facts))), "the first row of the price table should count 0, 1, 2")
    check(facts == prices[:len(facts)] and set(prices[len(facts):]) <= {facts[-1]}, f"the prices are {prices}, not {facts}")
    check(number(r"cases := \[K1, K2, K5\] \}\.price [^=]*= some (\d+)", examples) == prices[0], "the wrong two do save something")

    # What the script starts from: every letter shown, and the price with nothing set aside.
    letters = re.findall(r"<span>(\w)</span>", source)
    check(letters == sorted({x for row in want for x in row[1:]}), f"the example has other letters than {letters}")
    check(number(r'id="count">(\d+)<', source) == prices[0], f"the example starts at {prices[0]}")


def check_readers():
    report = read("data/article6.txt")
    people = number(r"judgments by (\d+) people", report)
    read_by_all = number(r"read by all \d+ people: (\d+)", report)
    shared = number(r"read by two people or more: (\d+)", report)
    accounts = [int(n) for n in re.search(r"different accounts of the facts: ([\d, ]+)", report)[1].split(", ")]
    about_loser = number(r"only what the loser had: (\d+)", report) + number(r"both: (\d+)", report)
    loser, winner = (number(rf"recorded for the {side}: (\d+)", report) for side in ("loser", "winner"))
    check(min(accounts) > 1, "there is a judgment on which everyone recorded the same facts")
    for sentence in [
        f"{people} people annotated judgments",
        f"All {people} read the same {read_by_all} judgments. On none of the {read_by_all} did everyone record the same facts",
        f"one judgment came back in {max(accounts)} different versions",
        f"in {about_loser} of the {shared} judgments that more than one person read",
        f"{loser} of them, against {winner:,} for the winner",
    ]:
        check(sentence in text, f"the data says: {sentence}")
    review = "No mathematician or lawyer has reviewed the definitions independently."
    check((review in text) == (review in read("docs/research-metadata.yaml")), "the page and the metadata disagree about review")


def check_page():
    ids = re.findall(r'\bid="([^"]+)"', source)
    check(len(ids) == len(set(ids)), "an id is used twice")
    wanted = ANCHORS + re.findall(r'href="#([^"]+)"', source) + re.findall(
        r"(?:byId\('|querySelector(?:All)?\('#)([\w-]+)", (HERE / "workbench.js").read_text(encoding="utf-8"))
    for name in wanted:
        check(name in ids, f"nothing on the page has the id {name}")
    for name in re.findall(r'(?:href|src|content)="(?:https://seldenlean\.tech)?/([\w.-]+)"', source):
        check((HERE / name).is_file(), f"there is no file {name}")
    card = struct.unpack(">II", (HERE / "preview.png").read_bytes()[16:24])
    want = tuple(number(rf'og:image:{side}" content="(\d+)"', source) for side in ("width", "height"))
    check(card == want, f"preview.png is {card}, not {want}")


def number(pattern, where):
    found = re.search(pattern, where)
    if not found:
        sys.exit(f"Cannot find {pattern!r}. If the wording changed, change this check with it.")
    return int(found[1])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    library = sys.argv[1]
    pins = set(re.findall(rf"{REPO}/(?:blob|commit)/(\w+)", source) + re.findall(r"git checkout (\w+)", source))
    if len(pins) != 1 or not re.fullmatch(r"[0-9a-f]{40}", *pins):
        sys.exit(f"The page should link to one full commit of SeldenLean. It links to {sorted(pins)}")
    pin = pins.pop()
    results = re.findall(rf'<li><code>([\w.]+)</code> <a href="{REPO}/blob/{pin}/([^"]+)"[^>]*>statement</a> '
                         rf'<a href="{REPO}/blob/{pin}/([^"]+)"[^>]*>proof</a></li>', source)
    for part in (check_links, check_results, check_five_cases, check_readers, check_page):
        part()
    if problems:
        sys.exit("index.html does not match SeldenLean " + pin[:7] + ":\n  " + "\n  ".join(problems))
    print(f"index.html matches SeldenLean {pin[:7]}: {len(results)} results and their line numbers, "
          "the five cases, the prices and the reader data")
