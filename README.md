# seldenlean.tech

The website of [SeldenLean](https://github.com/vinicius-pi/SeldenLean). GitHub Pages serves this folder as it is, so there is nothing to build. To see it on your machine, open `index.html` in a browser.

| File | What it is |
| --- | --- |
| `index.html` | The whole page. The text, the numbers and the drawings are all there without JavaScript. |
| `style.css` | How it looks |
| `workbench.js` | The buttons in the five-case example |
| `draw.py` | Draws the figures from the library and writes them into `index.html` |
| `check.py` | Compares the page, drawings included, with the library |
| `preview.png` | The card people see when the link is shared: the headline and the first drawing, 1200 × 630 |

## The drawings

They all follow one rule. A line is a reader, and lines run together where the readers agree. A square is a fact, outlined where it was missing and solid where an opinion cites it. A thin line across the readers is a case. Blue and sand belong to the readers, and coral marks a dead end.

The first drawing is real data: the 27 people who read the same 8 judgments, from the library's [`data/article6.csv`](https://github.com/vinicius-pi/SeldenLean/blob/main/data/article6.csv).

## When the library changes

Every link from the page to the library's files points at one commit, so nothing that happens over there can move a line number here. To bring the page up to a newer commit, replace the old one everywhere in `index.html` and run:

```sh
python draw.py path/to/SeldenLean path/to/selden-transfer-audit
python check.py path/to/SeldenLean path/to/selden-transfer-audit
```

The second path is a clone of [selden-transfer-audit](https://github.com/vinicius-pi/selden-transfer-audit), which the last drawing comes from. `check.py` reads the theorem names, their line numbers, the five cases, the prices and the reader figures from the two repositories, reads the drawings back from the page, and lists whatever no longer matches. It cannot tell whether a sentence still describes its theorem, so read those yourself. `preview.png` is a picture, so make a new one if the headline or the first drawing changes.

Other pages link to some sections by name, among them `#workbench`, `#article-6` and `#contact`. The check fails if one of those names goes missing.

An earlier version of this site, with the licenses of the libraries it was built from, is at [31a3fd1](https://github.com/vinicius-pi/seldenlean.tech/tree/31a3fd17ebacada7ed12388e9758857feb4ba9cd).
