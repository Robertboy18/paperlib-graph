# A map of PaperLib

**Live: https://robertboy18.github.io/paperlib-graph/**

[PaperLib](https://github.com/google-deepmind/formal-papers) is the shared Lean 4 library behind Google DeepMind's
formal-papers: background theory written autonomously by AI systems so that 25,031 research papers could be formalized
on top of it. This repository draws it.

The map shows every area of the library as one circle, sized by how much Lean it holds and joined to the areas it
imports. Hover a circle for its numbers and the works it cites most; click it to open its folder on GitHub. The site
also lists every formalized paper, with a link to the original paper and one to its Lean formalization, plus the
numbers for each field and the books and papers PaperLib cites most. It is plain HTML, CSS and SVG.

![The areas of PaperLib](docs/paperlib-map.png)

## Rebuilding it

You need Python 3 with `networkx`, `numpy`, `scipy` and `pyyaml`, the GitHub CLI (`gh`), and `cairosvg` for the PNG.

```bash
git clone --depth 1 https://github.com/google-deepmind/formal-papers
scripts/fetch_papers.sh papers          # only the formalization.yaml of each paper, from the 42 formal-papers-* repos
python3 scripts/analyze.py formal-papers data/paperlib.json
python3 scripts/citations.py formal-papers data/paperlib.json data/citations.json
python3 scripts/papers.py papers data/papers.json
python3 scripts/layout.py data/paperlib.json data/citations.json docs/paperlib-map.svg
python3 -c "import cairosvg; cairosvg.svg2png(url='docs/paperlib-map.svg', write_to='docs/paperlib-map.png', output_width=2000)"
python3 scripts/site.py data/paperlib.json data/citations.json data/papers.json docs
```

- `analyze.py` reads the Lean sources, no build needed. Per module it records the field, the area, the lines, the
  `theorem` and `lemma` declarations, the definitions and the PaperLib imports.
- `citations.py` reads PaperLib's annotation files.
- `papers.py` reads each paper's `formalization.yaml`.
- `layout.py` lays the areas out with ForceAtlas2 (LinLog mode).
- `site.py` writes the pages.

The counts come from the source text, so they are close to, but not exactly, what Lean itself would report.
PaperLib's maintainers say the library was written by AI systems and that they expect mistakes.

## License

Apache 2.0, like formal-papers. The data in `data/` is derived from Google DeepMind's formal-papers repositories.
