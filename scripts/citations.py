"""Count the works PaperLib's annotations cite, per area and overall.

Usage: python3 citations.py <formal-papers checkout> <paperlib.json> <citations.json>
"""
import collections
import json
import os
import sys


def key_of(s):
    c = s.get('citation') or {}
    return (c.get('DOI') or s.get('uri') or c.get('title') or '').strip().lower()


def main(root, summary, out):
    base = os.path.join(root, 'annotations', 'PaperLib')
    works = {}
    by_area = collections.defaultdict(collections.Counter)
    overall = collections.Counter()
    fields = collections.defaultdict(set)
    for d, _, files in os.walk(base):
        for f in files:
            if not f.endswith('.jsonl'):
                continue
            rel = os.path.relpath(os.path.join(d, f), base)[:-6].split(os.sep)
            area = '/'.join(rel[:2]) if len(rel) > 1 else rel[0]
            seen = set()
            for line in open(os.path.join(d, f), encoding='utf-8', errors='replace'):
                try:
                    a = json.loads(line)
                except ValueError:
                    continue
                for s in a.get('subject') or []:
                    k = key_of(s)
                    if not k or k in seen:
                        continue
                    seen.add(k)
                    c = s.get('citation') or {}
                    if k not in works:
                        au = c.get('author') or []
                        names = [x.get('family') or x.get('literal') or '' for x in au][:3]
                        year = ((c.get('issued') or {}).get('date-parts') or [[None]])[0][0]
                        works[k] = {'title': (c.get('title') or '').strip(), 'authors': names,
                                    'more_authors': len(au) > 3, 'year': year, 'type': c.get('type'),
                                    'url': ('https://doi.org/' + c['DOI']) if c.get('DOI') else s.get('uri')}
                    by_area[area][k] += 1
                    overall[k] += 1
                    fields[k].add(rel[0])
    top = [dict(works[k], modules=n, fields=sorted(fields[k])) for k, n in overall.most_common(40)]
    per_area = {a: [dict(works[k], modules=n) for k, n in c.most_common(8)] for a, c in by_area.items()}
    json.dump({'distinct_works': len(works), 'top': top, 'per_area': per_area}, open(out, 'w'), indent=1)
    print(f'{len(works):,} distinct cited works; top: {top[0]["title"][:60]} ({top[0]["modules"]} modules)')


if __name__ == '__main__':
    main(*sys.argv[1:4])
