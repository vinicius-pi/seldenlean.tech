# seldenlean.tech

The website of [SeldenLean](https://github.com/vinicius-pi/SeldenLean). GitHub Pages serves this folder as it is, so there is nothing to build.

| File | What it is |
| --- | --- |
| `index.html` | The whole page. The text and the numbers are all there without JavaScript. |
| `workbench.js` | The switches in the five-case example |
| `style.css` | How it looks |
| `preview.png` | The card people see when the link is shared: the headline and the first table, 1200 × 630 |
| `check.py` | Compares the page with the library |

To see it on your machine, run this here and open <http://localhost:8000>:

```sh
python -m http.server 8000
```

## When the library changes

Every link to the library's files points at one commit, so nothing that happens over there can move a line number here. To bring the page up to a newer commit, replace the old one everywhere in `index.html` and run:

```sh
python check.py path/to/SeldenLean
```

It reads the theorem names, their line numbers, the five cases, the prices and the reader figures from the library at that commit, and lists whatever no longer matches. It cannot tell whether a sentence still describes its theorem, so read those yourself.

Other pages link to some sections by name, among them `#workbench`, `#article-6` and `#contact`. The check fails if one of those names goes missing.

The previous version of this site, with the licenses of the libraries it was built from, is at [31a3fd1](https://github.com/vinicius-pi/seldenlean.tech/tree/31a3fd17ebacada7ed12388e9758857feb4ba9cd).
