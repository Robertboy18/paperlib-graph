"""Write the data the interactive site loads.

docs/graph.json      families, areas (position, radius, numbers), links between areas
docs/areas/<k>.json  one area: numbers, GitHub folder, most cited works, the newest papers that import it
docs/papers.json     every formalized paper, newest first, with the areas it imports (for live search)

Usage: python3 export.py <paperlib.json> <citations.json> <map-positions.json> <papers checkout dir> <docs dir>
"""
import collections
import json
import os
import re
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style import FAMILIES, OTHER, fam  # noqa: E402

IMP = re.compile(r'^\s*(?:public\s+)?(?:meta\s+)?import\s+(?:all\s+)?PaperLib\.([\w«»\'.]+)', re.M)
PANEL_PAPERS = 60


def paper_rows(root, area_index):
    rows = []
    for repo in sorted(os.listdir(root)):
        base = os.path.join(root, repo)
        if not repo.startswith('formal-papers-') or not os.path.isdir(base):
            continue
        for d, dirs, files in os.walk(base):
            if '.git' in dirs:
                dirs.remove('.git')
            if 'formalization.yaml' not in files:
                continue
            dirs[:] = []                                    # the paper's own subfolders are read below
            try:
                y = yaml.safe_load(open(os.path.join(d, 'formalization.yaml'), encoding='utf-8')) or {}
            except yaml.YAMLError:
                continue
            srcs = y.get('sources') or []
            s = next((x for x in srcs if (x or {}).get('relationship') == 'formalizes'), srcs[0] if srcs else {}) or {}
            used = set()
            for dd, _, ff in os.walk(d):
                for f in ff:
                    if f.endswith('.lean'):
                        t = open(os.path.join(dd, f), encoding='utf-8', errors='replace').read(200000)
                        for m in IMP.findall(t):
                            parts = m.split('.')
                            a = '/'.join(parts[:2]) if len(parts) > 1 else parts[0]
                            if a in area_index:
                                used.add(area_index[a])
            rel = os.path.relpath(d, base)
            rows.append({
                't': ' '.join(str(s.get('title') or rel).split()),
                'a': ', '.join(str(x) for x in (s.get('authors') or [])[:6]) + (' et al.' if len(s.get('authors') or []) > 6 else ''),
                'y': s.get('year'),
                'd': str(s.get('updated_date') or s.get('submitted_date') or s.get('year') or ''),
                'u': s.get('url') or s.get('id') or '',
                'x': s.get('arxiv') or '',
                'c': ' '.join(((y.get('classification') or {}).get('arxiv') or [])[:4]),
                'v': s.get('venue') or '',
                'l': f'https://github.com/google-deepmind/{repo}/tree/main/{rel}',
                'r': sorted(used),
            })
    rows.sort(key=lambda r: (r['d'], r['x'], r['t']), reverse=True)
    return rows


def main(summary, citations, positions, papers_root, docs):
    d = json.load(open(summary))
    cites = json.load(open(citations))
    pos = json.load(open(positions))
    commit = d['source']['commit']
    names = sorted(d['areas'])
    index = {n: k for k, n in enumerate(names)}
    fams = [n for n, _, _ in FAMILIES] + [OTHER[0]]
    nodes = []
    for n in names:
        a = d['areas'][n]
        fn, _ = fam(a['field'])
        x, y, r = pos[n]
        nodes.append({'n': n, 'f': fams.index(fn), 'x': x, 'y': y, 'r': r, 'm': a['modules'], 't': a['theorems'],
                      'l': a['lines']})
    w = collections.Counter()
    for e in d['edges']:
        if e['from'] in index and e['to'] in index and e['from'] != e['to']:
            i, j = sorted((index[e['from']], index[e['to']]))
            w[(i, j)] += e['imports']
    links = [[i, j, c] for (i, j), c in w.items() if c >= 3]
    graph = {'families': [{'name': n, 'color': c} for n, c, _ in FAMILIES] + [{'name': OTHER[0], 'color': OTHER[1]}],
             'nodes': nodes, 'links': links, 'commit': commit}
    os.makedirs(os.path.join(docs, 'areas'), exist_ok=True)
    json.dump(graph, open(os.path.join(docs, 'graph.json'), 'w'), separators=(',', ':'))
    papers = paper_rows(papers_root, index)
    json.dump({'count': len(papers), 'papers': papers}, open(os.path.join(docs, 'papers.json'), 'w'), separators=(',', ':'))
    users = collections.defaultdict(list)
    for k, p in enumerate(papers):                          # papers are newest first already
        for a in p['r']:
            users[a].append(k)
    for k, n in enumerate(names):
        a = d['areas'][n]
        top = (cites.get('per_area') or {}).get(n, [])
        panel = {'n': n, 'f': nodes[k]['f'], 'm': a['modules'], 't': a['theorems'], 'l': a['lines'], 'defs': a['defs'],
                 'gh': f'https://github.com/google-deepmind/formal-papers/tree/{commit}/PaperLib/{n}',
                 'cites': top, 'np': len(users[k]),
                 'papers': [{key: papers[i][key] for key in ('t', 'a', 'y', 'u', 'l')} for i in users[k][:PANEL_PAPERS]]}
        json.dump(panel, open(os.path.join(docs, 'areas', f'{k}.json'), 'w'), separators=(',', ':'))
    used = sum(1 for p in papers if p['r'])
    print(f'graph: {len(nodes)} areas, {len(links)} links; papers: {len(papers):,} ({used:,} import PaperLib); '
          f'areas used by papers: {sum(1 for k in users if users[k])}; newest: {papers[0]["t"][:60]} ({papers[0]["d"]})')


if __name__ == '__main__':
    main(*sys.argv[1:6])
