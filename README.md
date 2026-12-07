# A map of PaperLib

**Live: https://robertboy18.github.io/paperlib-graph/**

[PaperLib](https://github.com/google-deepmind/formal-papers) is the shared Lean 4 library behind Google DeepMind's
formal-papers: background theory written autonomously by AI systems so that 25,031 research papers could be formalized
on top of it. This repository draws it.

The map shows every area of the library as one circle, sized by how much Lean it holds and joined to the areas it
imports. Drag a circle and the areas linked to it follow; scroll to zoom. Click one and a side panel lists its numbers,
the works it cites most, and every formalized paper that imports it, with links to the paper and to its Lean code. A
second page searches all 25,031 papers as you type, by title, author, arXiv number, category or PaperLib area.

How the lines are made: every PaperLib module starts with `import` lines. A line joins two areas when modules of one
import modules of the other, at least three times; thicker lines mean more imports.

![The areas of PaperLib](docs/paperlib-map.png)

## Rebuilding it

You need Python 3 with `networkx`, `numpy`, `scipy` and `pyyaml`, the GitHub CLI (`gh`), and `cairosvg` for the PNG.

```bash
git clone --depth 1 https://github.com/google-deepmind/formal-papers
scripts/fetch_papers.sh papers          # every formal-papers-* repository: each paper's formalization.yaml and Lean files
python3 scripts/analyze.py formal-papers data/paperlib.json
python3 scripts/citations.py formal-papers data/paperlib.json data/citations.json
python3 scripts/layout.py data/paperlib.json data/citations.json map.svg      # positions -> data/map-positions.json
python3 -c "import cairosvg; cairosvg.svg2png(url='map.svg', write_to='docs/paperlib-map.png', output_width=2000)"
python3 scripts/export.py data/paperlib.json data/citations.json data/map-positions.json papers docs
python3 scripts/site.py data/paperlib.json data/citations.json docs/papers.json docs
```

- `analyze.py` reads the Lean sources, no build needed. Per module it records the field, the area, the lines, the
  `theorem` and `lemma` declarations, the definitions and the PaperLib imports.
- `citations.py` reads PaperLib's annotation files.
- `export.py` reads each paper's `formalization.yaml` and the PaperLib modules its Lean files import, and writes the
  data the pages load.
- `layout.py` lays the areas out with ForceAtlas2 (LinLog mode).
- `site.py` writes the pages; their small amount of browser code is inline.

The counts come from the source text, so they are close to, but not exactly, what Lean itself would report.
PaperLib's maintainers say the library was written by AI systems and that they expect mistakes.

## License

Apache 2.0, like formal-papers. The data in `data/` is derived from Google DeepMind's formal-papers repositories.
