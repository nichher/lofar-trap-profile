#!/usr/bin/env python3
"""Inclusive share of active (non-idle) py-spy samples per function, for trap/, sourcefinder/, pandas and SQL frames."""
import collections, re, sys
tot = 0; inc = collections.Counter()
for line in open(sys.argv[1]):
    line = line.rstrip('\n')
    if not line:
        continue
    stack, _, n = line.rpartition(' '); n = int(n); fr = stack.split(';')
    leaf = fr[-1].split(' (')[0]
    if leaf in ('wait', 'select', 'poll', '_wait_for_tstate_lock', 'acquire') or 'idle' in leaf:
        continue
    tot += n; seen = set()
    for f in fr:
        m = re.search(r'\((.*?):', f)
        key = f.split(' (')[0] + ' ' + (m.group(1).split('site-packages/')[-1] if m else '')
        if key not in seen:
            seen.add(key); inc[key] += n
print('active samples', tot)
for k, v in inc.most_common(80):
    if any(s in k for s in ('trap/', 'sourcefinder', 'sqlalchemy', 'pandas/io/sql')):
        print(f'{100 * v / tot:5.1f}%  {k}')
