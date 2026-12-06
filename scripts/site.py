"""Write the static site: index.html (map, numbers, fields, citations, papers by year) and papers.html (every
formalized paper, with links to the paper and to its Lean formalization). Plain HTML, CSS and SVG; no JavaScript.

Usage: python3 site.py <paperlib.json> <citations.json> <papers.json> <site dir>
"""
import collections
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style import FAMILIES, OTHER, SURFACE, TEXT1, TEXT2, fam  # noqa: E402

E = html.escape
CSS = f'''
:root{{color-scheme:dark;--surface:{SURFACE};--text1:{TEXT1};--text2:{TEXT2};--line:#2c2c2c;--link:#7fb6f5}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--surface);color:var(--text1);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
main{{max-width:1180px;margin:0 auto;padding:2.2rem 1.25rem 4rem}} nav{{display:flex;gap:1.2rem;font-size:.95rem;margin-bottom:1.6rem}}
h1{{font-size:2.1rem;font-weight:650;margin:0 0 .5rem;letter-spacing:-.01em}} h2{{font-size:1.3rem;font-weight:600;margin:2.8rem 0 .6rem}}
p{{color:var(--text2);max-width:48rem}} a{{color:var(--link);text-decoration:none}} a:hover{{text-decoration:underline}}
.heroes{{display:grid;grid-template-columns:repeat(auto-fit,minmax(10.5rem,1fr));gap:.75rem;margin:1.6rem 0}}
.hero{{border:1px solid var(--line);border-radius:12px;padding:.9rem 1rem}} .num{{font-size:1.6rem;font-weight:650;font-variant-numeric:tabular-nums}}
.lab{{color:var(--text2);font-size:.85rem}}
figure{{margin:1.2rem 0 0}} .mapwrap{{border:1px solid var(--line);border-radius:14px;overflow:hidden;background:var(--surface)}}
object.map{{display:block;width:100%;aspect-ratio:1/1}}
figcaption{{color:var(--text2);font-size:.9rem;margin-top:.6rem;max-width:54rem}}
ul.legend{{list-style:none;padding:0;margin:.8rem 0 0;display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;font-size:.9rem}}
.sw{{display:inline-block;width:.75rem;height:.75rem;border-radius:50%;margin-right:.45rem;vertical-align:-.05rem}}
table{{width:100%;border-collapse:collapse;font-size:.92rem;margin-top:.6rem}} th,td{{padding:.45rem .5rem;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
th{{color:var(--text2);font-weight:500}} td.n,th.n{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
td.bar{{width:28%}} td.bar span{{display:block;height:.55rem;border-radius:0 4px 4px 0;margin-top:.45rem}}
tbody tr:hover td{{background:#212121}} .by{{color:var(--text2);font-size:.82rem}} .note{{font-size:.85rem;color:var(--text2);margin-top:2.6rem}}
svg.years rect.b{{fill:#338ced}} svg.years rect.b:hover{{fill:#7fb6f5}} svg.years text{{fill:var(--text2);font-size:11px}}
form.search{{display:flex;gap:.5rem;flex-wrap:wrap;margin:1rem 0 .4rem}} form.search input[type=search]{{flex:1;min-width:16rem;padding:.6rem .8rem;border-radius:10px;border:1px solid #3a3a3a;background:#202020;color:var(--text1);font-size:1rem}}
form.search button{{padding:.6rem 1.1rem;border-radius:10px;border:1px solid #3a3a3a;background:#2a2f3a;color:var(--text1);font-size:1rem;cursor:pointer}}
.years-nav{{display:flex;flex-wrap:wrap;gap:.3rem .8rem;font-size:.88rem;margin:1rem 0}} .tag{{color:var(--text2);font-size:.8rem;white-space:nowrap}}
details.yr>summary{{cursor:pointer;font-size:1.15rem;font-weight:600;margin:1.4rem 0 .3rem}} details.yr>summary span{{color:var(--text2);font-weight:400;font-size:.9rem}}
'''


def shell(title, desc, body):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            f'initial-scale=1"><title>{E(title)}</title><meta name="description" content="{E(desc)}"><meta property="og:title" '
            f'content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:image" '
            f'content="https://robertboy18.github.io/paperlib-graph/paperlib-map.png"><meta name="twitter:card" content="summary_large_image"><style>{CSS}</style></head>'
            f'<body><main><nav><a href="index.html">Map</a><a href="papers.html">All papers</a><a href="https://github.com/'
            f'google-deepmind/formal-papers">formal-papers on GitHub</a></nav>{body}</main></body></html>')


def years_chart(papers):
    c = collections.Counter(p['year'] for p in papers if isinstance(p['year'], int))
    early = sum(v for y, v in c.items() if y < 2008)
    ys = list(range(2008, max(c) + 1))
    vals = [('before 2008', early)] + [(str(y), c.get(y, 0)) for y in ys]
    W, H, L, B = 1100, 260, 56, 28
    bw = (W - L - 10) / len(vals)
    top = max(v for _, v in vals)
    out = [f'<svg class="years" viewBox="0 0 {W} {H}" role="img" aria-label="Formalized papers by year of the original paper">']
    for tick in (0, 1000, 2000, 3000, 4000, 5000):
        if tick > top:
            break
        y = H - B - (H - B - 12) * tick / top
        out.append(f'<line x1="{L}" x2="{W - 10}" y1="{y:.1f}" y2="{y:.1f}" stroke="#2c2c2c"/><text x="{L - 8}" y="{y + 4:.1f}" text-anchor="end">{tick:,}</text>')
    for k, (lab, v) in enumerate(vals):
        h = (H - B - 12) * v / top
        x = L + k * bw + 2
        out.append(f'<rect class="b" x="{x:.1f}" y="{H - B - h:.1f}" width="{bw - 4:.1f}" height="{max(h, 0):.1f}" rx="3"><title>{E(lab)}: {v:,} papers</title></rect>')
        if lab == 'before 2008' or int(lab) % 2 == 0:
            out.append(f'<text x="{x + (bw - 4) / 2:.1f}" y="{H - 8}" text-anchor="middle">{E(lab if lab != "before 2008" else "≤2007")}</text>')
    out.append('</svg>')
    return ''.join(out)


def index(d, cites, papers, site, commit):
    t = d['totals']
    fields = sorted(d['fields'].items(), key=lambda x: -x[1]['lines'])
    big = fields[0][1]['lines']
    legend = ''.join(f'<li><span class="sw" style="background:{c}"></span>{E(n)}</li>' for n, c, _ in FAMILIES) + \
        f'<li><span class="sw" style="background:{OTHER[1]}"></span>{OTHER[0]}</li>'
    rows = ''
    for f, v in fields:
        col = fam(f)[1]
        rows += (f'<tr><td><span class="sw" style="background:{col}"></span><a href="https://github.com/google-deepmind/'
                 f'formal-papers/tree/{commit}/PaperLib/{E(f)}">{E(f)}</a></td><td class="n">{v["modules"]:,}</td>'
                 f'<td class="n">{v["theorems"]:,}</td><td class="n">{v["lines"]:,}</td><td class="bar"><span style="'
                 f'width:{100 * v["lines"] / big:.1f}%;background:{col}"></span></td></tr>')
    works = ''
    for i, w in enumerate(cites['top'][:25], 1):
        title = E(w['title'])
        link = f'<a href="{E(w["url"])}">{title}</a>' if w.get('url') else title
        au = E(', '.join(x for x in w['authors'] if x) + (' et al.' if w.get('more_authors') else ''))
        yr = f', {w["year"]}' if w.get('year') else ''
        works += f'<tr><td class="n">{i}</td><td>{link}<div class="by">{au}{yr}</div></td><td class="n">{w["modules"]:,}</td><td class="n">{len(w["fields"])}</td></tr>'
    hero = [('formalized papers', len(papers)), ('Lean modules in PaperLib', t['modules']), ('theorems and lemmas', t['theorems']),
            ('lines of Lean', t['lines']), ('definitions', t['defs']), ('books and papers cited', cites['distinct_works'])]
    heroes = ''.join(f'<div class="hero"><div class="num">{v:,}</div><div class="lab">{E(k)}</div></div>' for k, v in hero)
    body = f'''<h1>A map of PaperLib</h1>
<p>PaperLib is the shared Lean 4 library behind Google DeepMind's <a href="https://github.com/google-deepmind/formal-papers">formal-papers</a>: background theory written autonomously by AI systems so that {len(papers):,} research papers could be formalized on top of it. Every circle below is one area of the library, sized by how much Lean it holds. Hover over a circle for its numbers and the works it cites most; click it to open its folder on GitHub.</p>
<div class="heroes">{heroes}</div>
<figure><div class="mapwrap"><object class="map" type="image/svg+xml" data="paperlib-map.svg" aria-label="Map of the areas of PaperLib"></object></div>
<ul class="legend">{legend}</ul>
<figcaption>Figure 1. The {len(d["areas"]):,} areas of PaperLib (the first two levels of its folder tree). Circle area grows with the lines of Lean in an area; lines join areas that import each other at least three times, in the colour of the larger one. Layout by ForceAtlas2 (LinLog mode).</figcaption></figure>
<h2>The papers</h2>
<p>Every paper in the collection has its own Lean formalization on top of PaperLib. <a href="papers.html">The full list</a> links each one to the original paper and to its Lean code, with a search box.</p>
<figure>{years_chart(papers)}<figcaption>Figure 2. Formalized papers by the year of the original paper. All {len(papers):,} build with no sorry.</figcaption></figure>
<h2>Fields</h2>
<table><thead><tr><th>Field</th><th class="n">Modules</th><th class="n">Theorems and lemmas</th><th class="n">Lines of Lean</th><th></th></tr></thead><tbody>{rows}</tbody></table>
<h2>What PaperLib cites most</h2>
<p>Each module carries annotations naming the books and papers it formalizes from. These are the works cited by the most modules, out of {cites["distinct_works"]:,} distinct works.</p>
<table><thead><tr><th class="n">#</th><th>Work</th><th class="n">Modules</th><th class="n">Fields</th></tr></thead><tbody>{works}</tbody></table>
<p class="note">Counted from <a href="https://github.com/google-deepmind/formal-papers/tree/{commit}">formal-papers at {commit[:9]}</a> and its year repositories. Declarations are counted from the source text (theorem and lemma keywords), not from a build. PaperLib's maintainers say the library was written by AI systems and that they expect mistakes: Lean checks each proof, not whether each statement says what it should. <a href="https://github.com/Robertboy18/paperlib-graph">How this page is made</a>.</p>'''
    open(os.path.join(site, 'index.html'), 'w').write(shell('A map of PaperLib',
        f"Every area of Google DeepMind's PaperLib, the AI-written Lean 4 library behind {len(papers):,} formalized papers, and what it cites.", body))


def papers_page(papers, site):
    by_year = collections.defaultdict(list)
    for p in papers:
        y = p['year'] if isinstance(p['year'], int) else None
        by_year[y if (y is not None and y >= 2008) else 'Before 2008'].append(p)
    order = sorted((k for k in by_year if k != 'Before 2008'), reverse=True) + (['Before 2008'] if 'Before 2008' in by_year else [])
    nav = ' '.join(f'<a href="#y{k}">{k}</a>' for k in order)
    secs = []
    for k in order:
        rows = []
        for p in sorted(by_year[k], key=lambda p: p['title'].lower()):
            au = ', '.join(p['authors'][:3]) + (' et al.' if len(p['authors']) > 3 else '')
            src = f'<a href="{E(p["url"])}">{E(p["title"])}</a>' if p.get('url') else E(p['title'])
            meta = ' · '.join(x for x in [E(au), E(p.get('venue') or ''), E(' '.join(p['categories'][:3]))] if x)
            rows.append(f'<tr><td>{src}<div class="by">{meta}</div></td><td class="n">{p["year"] if p["year"] is not None else ""}</td>'
                        f'<td class="n"><a href="{E(p["lean"])}">Lean</a></td></tr>')
        secs.append(f'<details class="yr" id="y{k}" open><summary>{k} <span>{len(by_year[k]):,} papers</span></summary>'
                    f'<table><thead><tr><th>Paper</th><th class="n">Year</th><th class="n">Formalization</th></tr></thead>'
                    f'<tbody>{"".join(rows)}</tbody></table></details>')
    body = f'''<h1>All {len(papers):,} formalized papers</h1>
<p>Each title links to the original paper; "Lean" opens its formalization in Google DeepMind's formal-papers repositories. To find a paper on this page, use your browser's find (Ctrl+F or Cmd+F): every title, author, venue and arXiv category is on it. The box below searches the formalizations themselves on GitHub, by title, author, arXiv number or any word in their Lean code.</p>
<form class="search" action="https://github.com/search" method="get" target="_blank">
<input type="hidden" name="type" value="code"><input type="search" name="q" value="org:google-deepmind path:formalization.yaml " aria-label="Search the formalizations on GitHub">
<button type="submit">Search on GitHub</button></form>
<div class="years-nav">{nav}</div>
{"".join(secs)}'''
    open(os.path.join(site, 'papers.html'), 'w').write(shell(f'All {len(papers):,} formalized papers',
        f"Every paper formalized in Lean in Google DeepMind's formal-papers, with links to the paper and its formalization.", body))


def main(summary, citations, papers_json, site):
    d = json.load(open(summary))
    cites = json.load(open(citations))
    papers = json.load(open(papers_json))['papers']
    commit = d['source']['commit']
    index(d, cites, papers, site, commit)
    papers_page(papers, site)
    print('site:', ', '.join(f'{f} {os.path.getsize(os.path.join(site, f)) / 1e6:.1f} MB' for f in sorted(os.listdir(site))))


if __name__ == '__main__':
    main(*sys.argv[1:5])
