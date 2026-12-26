"""Draw the figures in index.html from the library.

    python draw.py path/to/SeldenLean path/to/selden-transfer-audit

Every drawing on the page follows one rule. A line is a reader, and lines run together where the
readers agree. A square is a fact. A thin line across the readers is a case. The shapes come from the
two repositories, at the commits the page links to. This script rewrites each <svg data-draw="...">
in index.html and leaves the rest of the page alone. It needs Python 3.9, Git, and clones that have
the two commits.

The words, letters and numbers around a drawing are ordinary text in index.html. check.py compares
those, and the lines drawn here, with the library.
"""
import csv
import io
import random
import re
import subprocess
import sys
from pathlib import Path

PAGE = Path(__file__).resolve().parent / "index.html"
FIRST, MIDDLE, LAST = (0x95, 0xC3, 0xEB), (0xE6, 0xEC, 0xF1), (0xEB, 0xC4, 0x87)


def read(repository, path):
    """A file of one of the two repositories, at the commit the page links to."""
    commit = re.search(rf"github\.com/vinicius-pi/{repository}/blob/(\w{{40}})/", page)[1]
    shown = subprocess.run(["git", "-C", clones[repository], "show", f"{commit}:{path}"], capture_output=True)
    if shown.returncode:
        sys.exit(f"Cannot read {path} at {commit} in {clones[repository]}. Does that clone need a git fetch?")
    return shown.stdout.decode("utf-8")


def color(i, n):
    """Reader i of n: blue for the first, near white in the middle, sand for the last."""
    t = 2 * i / (n - 1)
    a, b, t = (FIRST, MIDDLE, t) if t < 1 else (MIDDLE, LAST, t - 1)
    return "#" + "".join(f"{round(p + (q - p) * t):02x}" for p, q in zip(a, b))


def svg(width, height, *shapes):
    """The page stretches a drawing to fit, so one drawing serves every screen. Lines keep their width."""
    return f'viewBox="0 0 {width} {height}" preserveAspectRatio="none" aria-hidden="true">' + "".join(shapes)


# Article 6: 27 people read the same 8 judgments

def readers(width=1400, height=470, top=8, version=24.3, reader=2.4):
    """At each judgment the people who recorded the same facts run side by side, and other versions keep apart."""
    facts = {}
    for row in csv.DictReader(io.StringIO(read("SeldenLean", "data/article6.csv"))):
        facts.setdefault(row["judgment"], {})[row["reader"]] = (row["met"], row["not met"])
    people = sorted({person for judgment in facts.values() for person in judgment})
    judgments = [[[p for p in people if judgment[p] == v] for v in dict.fromkeys(judgment[p] for p in people)]
                 for _, judgment in sorted(facts.items()) if len(judgment) == len(people)]
    judgments.sort(key=lambda versions: (len(versions), -max(map(len, versions))))

    def place(versions):
        y, at = top, {}
        for group in versions:
            for person in group:
                at[person] = y
                y += reader
            y += version - reader
        return at

    judgments = settle(judgments, people, place)
    across = [161 + 158 * i for i in range(len(judgments))]    # style.css puts the counts at the same places
    down = [place(versions) for versions in judgments]
    start = {p: top + 4 + reader * i for i, p in enumerate(sorted(people, key=down[0].get))}
    end = sorted(people, key=down[-1].get)
    lines = ""
    for p in people:
        points = [(-10, start[p]), (48, start[p])]
        for x, at in zip(across, down):
            points += [(x - 8, at[p]), (x + 8, at[p])]
        points.append((width + 10, down[-1][p]))
        lines += f'<path d="{level(points)}" stroke="{color(end.index(p), len(people))}"/>'
    # The judgments' lines start above the drawing, so they also run past the counts. The page cuts them off there.
    cases = "".join(f"M{x} -90V{max(at.values()) + 12:.0f}" for x, at in zip(across, down))
    marks = "".join(f"M{x} {at[group[0]] - 2:.1f}V{at[group[-1]] + 2:.1f}"
                    for x, at, versions in zip(across, down, judgments) for group in versions)
    return svg(width, height, f'<path class="case" d="{cases}"/>', f'<g class="people">{lines}</g>',
               f'<path class="marks" d="{marks}"/>')


def level(points):
    """A line that is level at each point."""
    x0, y0 = points[0]
    d = f"M{x0} {y0:.1f}"
    for x1, y1 in points[1:]:
        half = (x0 + x1) / 2
        d += f"H{x1}" if abs(y1 - y0) < .05 else f"C{half:.0f} {y0:.1f} {half:.0f} {y1:.1f} {x1} {y1:.1f}"
        x0, y0 = x1, y1
    return d


def settle(judgments, people, place):
    """Put the versions of each judgment in the order that makes the lines travel least.

    It starts from ten shuffles, always the same ten, and keeps the best result. Each start is improved
    by pulling every judgment toward its neighbors, then by moving one version at a time.
    """
    shuffle, best = random.Random(27), None
    last = len(judgments) - 1

    def arrange(versions, height):
        return sorted((sorted(group, key=height.get) for group in versions),
                      key=lambda group: sum(map(height.get, group)) / len(group))

    def travel(layout, gaps=range(last)):
        total = 0
        for gap in gaps:
            here, there = place(layout[gap]), place(layout[gap + 1])
            total += sum(abs(here[p] - there[p]) ** 1.6 for p in people)
        return total

    for _ in range(10):
        height = {p: shuffle.random() for p in people}
        layout = [arrange(versions, height) for versions in judgments]
        for sweep in range(14):
            for j in range(last + 1) if sweep % 2 == 0 else range(last, -1, -1):
                near = [place(layout[k]) for k in (j - 1, j + 1) if 0 <= k <= last]
                layout[j] = arrange(judgments[j], {p: sum(at[p] for at in near) / len(near) for p in people})
        better = True
        while better:
            better = False
            for j in range(last + 1):
                gaps = [gap for gap in (j - 1, j) if 0 <= gap < last]
                least = travel(layout, gaps)
                for old in range(len(layout[j])):
                    for new in range(len(layout[j])):
                        before = layout[j]
                        layout[j] = before[:old] + before[old + 1:]
                        layout[j].insert(new, before[old])
                        if travel(layout, gaps) < least - 1e-6:
                            least, better = travel(layout, gaps), True
                            break
                        layout[j] = before
        for j in range(last + 1):
            near = place(layout[j + 1] if j < last else layout[j - 1])
            layout[j] = [sorted(group, key=near.get) for group in layout[j]]
        if best is None or travel(layout) < travel(best):
            best = layout
    return best


# Two readers

def apart(at, length, down=False):
    """The two readers' lines past a case they disagree about. They part, and then they meet again."""
    lines = ""
    for reader, way in (("first", [(0, 50), (.1, 50), (.1, 16), (.26, 16), (.46, 16), (.7, 16), (.76, 50), (1, 50)]),
                        ("second", [(0, 50), (.24, 50), (.3, 84), (.54, 84), (.74, 84), (.9, 84), (.9, 50), (1, 50)])):
        p = [(round(at + length * along), side) for along, side in way]
        p = [f"{side} {along}" if down else f"{along} {side}" for along, side in p]
        lines += f'<path class="{reader}" d="M{p[0]}C{p[1]} {p[2]} {p[3]}L{p[4]}C{p[5]} {p[6]} {p[7]}"/>'
    return lines


def together(stretches, down=False):
    """One white line where the readers agree. It covers the ends of their own lines, which are level there."""
    line = "".join(f"M50 {start - 2}V{end + 2}" if down else f"M{start - 2} 50H{end + 2}" for start, end in stretches)
    return f'<path class="both" d="{line}"/>'


def lawyers():
    """Run the two readings down the page, from the old judgment to the new ruling."""
    branches = (f'<path class="{reader}" d="M0 50C24 50 16 {y} 45 {y}L125 {y}C154 {y} 146 50 170 50"/>'
                for reader, y in (("first", 16), ("second", 84)))
    return svg(100, 210, '<g transform="matrix(0 1 1 0 0 20)">', *branches,
               together([(-18, 0), (170, 188)]), '</g>')


def cases(down=False):
    """The five cases, across a wide screen or down a phone. A case gets more room where the readers part."""
    examples = read("SeldenLean", "Selden/Examples.lean")
    rules = re.findall(r"\| (true|false|_), (K\d|_) => \[(\w)\]", examples)
    missing = lambda reader, case: next(x for r, k, x in rules if r in (reader, "_") and k in (case, "_"))
    names = re.search(r"ofGaps \[true, false\] \[([\w, ]+)\]", examples)[1].split(", ")
    lines, agreed, at = "", [[-50 if down else -1200]], 0
    for case in names:
        room = 100
        if missing("true", case) != missing("false", case):
            room = 170
            lines += f'<g data-case="{case}">{apart(at, room, down)}</g>'
            agreed[-1].append(at)
            agreed.append([at + room])
        at += room
    agreed[-1].append(at - 50)    # the line ends at the last square
    lines += together(agreed, down)
    return svg(100, at, lines) if down else svg(at, 100, lines)


def tests(end):
    """Two readers, told apart by the answer to a test case. Their lines stop early if the case is lost."""
    return svg(100, 100, *(f'<path class="{reader}" d="M8 50C15 50 14 {y} 22 {y}H{end}"/>'
                           for reader, y in (("first", 18), ("second", 82))), '<path class="both" d="M0 50H9"/>')


# Any number of readers. Twelve stand for n.

def many(shape, n=12):
    """The same shape for each reader, from the top of the drawing to the bottom."""
    return "".join(shape.format(y=round(4 + 92 * i / (n - 1), 1), color=color(i, n)) for i in range(n))


def ceiling():
    """Each reader leads to another fact. A square is a line with no length, drawn as wide as the square."""
    return svg(100, 100, '<path class="both" d="M0 50H16"/>',
               many('<path stroke="{color}" d="M16 50C48 50 44 {y} 78 {y}H100"/>'),
               many('<path class="square" stroke="{color}" d="M100 {y}h.01"/>'))


def agree():
    """The readers differ for a while and end at the same fact."""
    return svg(100, 100, '<path class="both" d="M0 50H16"/>',
               many('<path stroke="{color}" d="M16 50C32 50 28 {y} 44 {y}H50C66 {y} 62 50 80 50"/>'),
               '<path class="both" d="M80 50H100"/><path class="square both" d="M100 50h.01"/>')


# Counts

def judgments(gap=16):
    """One dot per judgment. Each group fills columns of ten from the bottom up."""
    report = read("SeldenLean", "data/article6.txt")
    count = lambda what: int(re.search(rf"{what}: (\d+)", report)[1])
    groups = {"same": count("recorded the same facts"), "winner": count("only what the winner had"),
              "loser": count("only what the loser had") + count("both")}
    shapes, at = "", 0
    for name, size in groups.items():
        pitch = size / ((size + 9) // 10)
        dots = (f"M{at + (i // 10 + .5) * pitch:.2f} {95 - 10 * (i % 10)}h.01" for i in range(size))
        shapes += f'<path class="{name}" d="' + "".join(dots) + '"/>'
        at += size + gap
    return svg(at - gap, 100, shapes)


def plan():
    """Four readings of a rule. A line stops where the approved plan fails on that reading."""
    fixture = read("selden-transfer-audit", "lean/ExportFixture.lean")
    passes = re.search(r"each_reading :.*?=\s*\[((?:true|false)[\w, ]+)\]", fixture, re.S)[1].split(", ")
    return svg(100, 100, *(f'<path stroke="{color(i, len(passes))}" d="M0 {14 + 24 * i}H{100 if ok == "true" else 72}"/>'
                           for i, ok in enumerate(passes)))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    clones = {"SeldenLean": sys.argv[1], "selden-transfer-audit": sys.argv[2]}
    page = PAGE.read_text(encoding="utf-8")
    drawings = {"readers": readers(), "lawyers": lawyers(), "cases-across": cases(), "cases-down": cases(down=True),
                "ceiling": ceiling(), "agree": agree(), "test-first": tests(100), "test-second": tests(90),
                "judgments": judgments(), "plan": plan()}
    drawn = page
    for name, drawing in drawings.items():
        place = rf'(<svg [^>]*data-draw="{name}")[^>]*>.*?</svg>'
        if len(re.findall(place, drawn, re.S)) != 1:
            sys.exit(f"index.html should have one <svg> for the drawing {name}.")
        drawn = re.sub(place, lambda found: f"{found[1]} {drawing}</svg>", drawn, flags=re.S)
    PAGE.write_bytes(drawn.encode("utf-8"))
    print(f"{len(drawings)} drawings {'written to' if drawn != page else 'already up to date in'} index.html")
