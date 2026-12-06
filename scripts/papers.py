"""Index every formalized paper from the formalization.yaml files of the formal-papers-* repositories.

Usage: python3 papers.py <dir with formal-papers-* clones> <papers.json>
"""
import json
import os
import sys

import yaml


def main(root, out):
    rows = []
    for repo in sorted(os.listdir(root)):
        base = os.path.join(root, repo)
        if not repo.startswith('formal-papers-') or not os.path.isdir(base):
            continue
        for d, _, files in os.walk(base):
            if 'formalization.yaml' not in files or '/.git' in d:
                continue
            try:
                y = yaml.safe_load(open(os.path.join(d, 'formalization.yaml'), encoding='utf-8')) or {}
            except yaml.YAMLError:
                continue
            srcs = y.get('sources') or []
            s = next((x for x in srcs if (x or {}).get('relationship') == 'formalizes'), srcs[0] if srcs else {}) or {}
            rel = os.path.relpath(d, base)
            models = sorted({m for meth in ((y.get('automation') or {}).get('methods') or [])
                             for m in (meth.get('models') or [])})
            st = y.get('status') or {}
            rows.append({
                'title': ' '.join(str(s.get('title') or (y.get('project') or {}).get('name') or rel).split()),
                'authors': [str(a) for a in (s.get('authors') or [])],
                'year': s.get('year'),
                'url': s.get('url') or s.get('id'),
                'arxiv': s.get('arxiv'),
                'venue': s.get('venue'),
                'categories': ((y.get('classification') or {}).get('arxiv') or [])[:4],
                'models': models,
                'sorry': st.get('sorry_count'),
                'lean': f'https://github.com/google-deepmind/{repo}/tree/main/{rel}',
                'repo': repo,
            })
    rows.sort(key=lambda r: (-(r['year'] or 0), r['title'].lower()))
    json.dump({'count': len(rows), 'papers': rows}, open(out, 'w'), separators=(',', ':'))
    years = [r['year'] for r in rows if r['year']]
    print(f'{len(rows):,} papers, years {min(years)} to {max(years)}, '
          f'{sum(1 for r in rows if r["arxiv"]):,} on arXiv, sorry-free: {sum(1 for r in rows if r["sorry"] == 0):,}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
