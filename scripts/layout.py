"""Lay out PaperLib's areas with ForceAtlas2 (LinLog mode) and write the map as a self-contained SVG.

Circles have native SVG tooltips (<title>) and link to the area's folder on GitHub; hover highlighting is CSS. No
JavaScript. Usage: python3 layout.py <paperlib.json> <citations.json> <out.svg> [min link weight]
"""
import html
import json
import math
import os
import sys

import networkx as nx
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style import SURFACE, fam  # noqa: E402

CANVAS, PAD, R_MIN, R_MAX = 2000.0, 40.0, 2.2, 34.0


def cite_line(w):
    a = ', '.join(x for x in w['authors'] if x) + (' et al.' if w.get('more_authors') else '')
    return f"{a} ({w['year']}), {w['title']}" if w.get('year') else f"{a}, {w['title']}"


def relax(P, R, rounds=300, gap=1.5):
    """Push overlapping circles apart (screen units) without moving the layout much."""
    for _ in range(rounds):
        tree = cKDTree(P)
        pairs = tree.query_pairs(2 * R.max() + gap, output_type='ndarray')
        if len(pairs) == 0:
            break
        i, j = pairs[:, 0], pairs[:, 1]
        d = P[j] - P[i]
        dist = np.hypot(d[:, 0], d[:, 1]) + 1e-9
        need = R[i] + R[j] + gap - dist
        m = need > 0
        if not m.any():
            break
        push = (d[m] / dist[m, None]) * (need[m, None] / 2)
        np.add.at(P, i[m], -push)
        np.add.at(P, j[m], push)
    return P


def main(summary, citations, out, min_w='3'):
    min_w = int(min_w)
    d = json.load(open(summary))
    cites = json.load(open(citations))
    commit = d['source']['commit']
    areas = d['areas']
    names = sorted(areas)
    big = max(a['lines'] for a in areas.values())
    G = nx.Graph()
    G.add_nodes_from(names)
    for e in d['edges']:
        if e['from'] == e['to']:
            continue
        w = G.edges[e['from'], e['to']]['weight'] + e['imports'] if G.has_edge(e['from'], e['to']) else e['imports']
        G.add_edge(e['from'], e['to'], weight=w)
    mass = {n: 1.0 + math.log1p(areas[n]['lines'] / 1000.0) for n in names}
    pos = nx.forceatlas2_layout(G, max_iter=500, scaling_ratio=2.0, gravity=1.0, strong_gravity=True,
                                node_mass=mass, weight='weight', linlog=True, distributed_action=True, seed=7)
    P = np.array([pos[n] for n in names], dtype=float)
    c = np.median(P, axis=0)
    P -= c
    rad = np.percentile(np.hypot(P[:, 0], P[:, 1]), 98)
    P *= (CANVAS / 2 - PAD - 60) / rad                       # the 98% bulk fills the canvas
    r = np.hypot(P[:, 0], P[:, 1])
    lim = CANVAS / 2 - PAD - 10
    far = r > lim
    P[far] *= (lim / r[far])[:, None]                        # the few outliers sit on the rim instead of stretching it
    R = np.array([R_MIN + (R_MAX - R_MIN) * math.sqrt(areas[n]['lines'] / big) for n in names])
    P = relax(P, R)
    P += CANVAS / 2
    idx = {n: k for k, n in enumerate(names)}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
             f'viewBox="0 0 {CANVAS:.0f} {CANVAS:.0f}" role="img" aria-label="Map of the areas of PaperLib">',
             '<style>circle{stroke:' + SURFACE + ';stroke-width:2px}a:hover circle,a:focus circle{stroke:#ffffff;'
             'stroke-width:3px}line{stroke-linecap:round}</style>',
             f'<rect width="100%" height="100%" fill="{SURFACE}"/>', '<g>']
    kept = [(u, v, ed['weight']) for u, v, ed in G.edges(data=True) if ed['weight'] >= min_w]
    for u, v, w in sorted(kept, key=lambda t: t[2]):
        col = fam(areas[u]['field'])[1] if areas[u]['lines'] >= areas[v]['lines'] else fam(areas[v]['field'])[1]
        op = min(0.45, 0.06 + 0.02 * math.log2(w))
        wd = min(2.4, 0.5 + 0.25 * math.log2(w))
        a, b = P[idx[u]], P[idx[v]]
        parts.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{col}" '
                     f'stroke-opacity="{op:.3f}" stroke-width="{wd:.2f}"/>')
    parts.append('</g><g>')
    for k in sorted(range(len(names)), key=lambda k: -R[k]):  # big circles first; small ones stay on top
        n = names[k]
        a = areas[n]
        fn, col = fam(a['field'])
        top = cites.get('per_area', {}).get(n, [])
        tip = (f"{n} ({fn})\n{a['modules']:,} modules, {a['theorems']:,} theorems and lemmas, {a['lines']:,} lines of Lean"
               + ('\nMost cited here: ' + '; '.join(cite_line(w) for w in top[:2]) if top else ''))
        url = f'https://github.com/google-deepmind/formal-papers/tree/{commit}/PaperLib/{n}'
        parts.append(f'<a xlink:href="{html.escape(url)}" href="{html.escape(url)}" target="_blank">'
                     f'<circle cx="{P[k][0]:.1f}" cy="{P[k][1]:.1f}" r="{R[k]:.2f}" fill="{col}">'
                     f'<title>{html.escape(tip)}</title></circle></a>')
    parts.append('</g></svg>')
    open(out, 'w').write('\n'.join(parts))
    json.dump({n: [round(float(P[k][0]), 1), round(float(P[k][1]), 1), round(float(R[k]), 2)] for k, n in enumerate(names)},
              open(os.path.join(os.path.dirname(os.path.abspath(out)), '..', 'data', 'map-positions.json'), 'w'))
    print(f'map: {len(names)} areas, {len(kept)} links drawn (weight >= {min_w}) of {G.number_of_edges()}, '
          f'{len("".join(parts)) / 1e6:.1f} MB')


if __name__ == '__main__':
    main(*sys.argv[1:5])
