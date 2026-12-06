"""Read a formal-papers checkout and summarize PaperLib's structure as JSON.

For every module under PaperLib/ it records its field (first directory), area (first two path components), lines,
theorems and lemmas, definitions, megatheorems, and its imports of other PaperLib modules. Areas are aggregated, and
imports between areas become weighted edges.

Usage: python3 analyze.py <formal-papers checkout> <output.json>
"""
import collections
import json
import os
import re
import subprocess
import sys

THM = re.compile(r'^\s*(?:@\[[^\]]*\]\s*)*(?:(?:private|protected|noncomputable|nonrec|partial)\s+)*(theorem|lemma)\s', re.M)
DEF = re.compile(r'^\s*(?:@\[[^\]]*\]\s*)*(?:(?:private|protected|noncomputable|nonrec|partial|unsafe)\s+)*'
                 r'(def|abbrev|structure|class|inductive|instance)\b', re.M)
MEGA = re.compile(r'@\[[^\]]*\bmegatheorem\b')
IMP = re.compile(r'^\s*(?:public\s+)?(?:meta\s+)?import\s+(?:all\s+)?(PaperLib(?:\.[\w«»\'.]+)?)', re.M)


def main(root, out):
    base = os.path.join(root, 'PaperLib')
    mods = {}
    for d, _, files in os.walk(base):
        for f in files:
            if not f.endswith('.lean'):
                continue
            p = os.path.join(d, f)
            rel = os.path.relpath(p, root)[:-5]
            parts = rel.split(os.sep)                      # PaperLib, Field, Sub, ...
            field = parts[1] if len(parts) > 1 else 'PaperLib'
            area = '/'.join(parts[1:3]) if len(parts) > 2 else field
            t = open(p, encoding='utf-8', errors='replace').read()
            mods['.'.join(parts)] = {
                'field': field, 'area': area, 'lines': t.count('\n') + 1,
                'theorems': len(THM.findall(t)), 'defs': len(DEF.findall(t)), 'mega': len(MEGA.findall(t)),
                'imports': sorted(set(IMP.findall(t)))}
    areas = collections.defaultdict(lambda: collections.Counter())
    fields = collections.defaultdict(lambda: collections.Counter())
    edges = collections.Counter()
    for name, m in mods.items():
        for k in ('lines', 'theorems', 'defs', 'mega'):
            areas[m['area']][k] += m[k]
            fields[m['field']][k] += m[k]
        areas[m['area']]['modules'] += 1
        fields[m['field']]['modules'] += 1
        for i in m['imports']:
            j = mods.get(i)
            if j and j['area'] != m['area']:
                edges[(m['area'], j['area'])] += 1
    head = subprocess.run(['git', '-C', root, 'log', '-1', '--format=%H %cI'], capture_output=True, text=True).stdout.split()
    data = {
        'source': {'repo': 'google-deepmind/formal-papers', 'commit': head[0] if head else '', 'date': head[1] if len(head) > 1 else ''},
        'totals': {k: sum(m[k] for m in mods.values()) for k in ('lines', 'theorems', 'defs', 'mega')} | {'modules': len(mods)},
        'fields': {f: dict(c) for f, c in sorted(fields.items())},
        'areas': {a: dict(c) | {'field': a.split('/')[0]} for a, c in sorted(areas.items())},
        'edges': [{'from': a, 'to': b, 'imports': w} for (a, b), w in sorted(edges.items(), key=lambda x: -x[1])],
    }
    json.dump(data, open(out, 'w'), indent=1)
    t = data['totals']
    print(f"{t['modules']} modules, {len(areas)} areas, {len(fields)} fields, {t['lines']:,} lines, "
          f"{t['theorems']:,} theorems and lemmas, {t['defs']:,} definitions, {t['mega']} megatheorem tags, "
          f"{len(edges)} cross-area import links")


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
