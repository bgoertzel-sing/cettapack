#!/usr/bin/env python3
"""P2H seeded merge test: list the first answer node of query QI twice in the DAG's Q line (a counting-domain pack with
duplicate answers). usage: p2h_seed_dup.py KB.DAG QI  (rewrites the file in place; prints SEEDED old -> new)"""
import sys
p, qi = sys.argv[1], sys.argv[2]; L = open(p).read().split('\n'); out = []; done = False
for l in L:
    t = l.split()
    if not done and len(t) >= 4 and t[0] == 'Q' and t[1] == qi:
        n = int(t[2]); new = 'Q %s %d %s' % (qi, n + 1, ' '.join(t[3:3 + n] + [t[3]])); print('SEEDED', l, '->', new); l = new; done = True
    out.append(l)
if not done: sys.exit('no Q line for query ' + qi)
open(p, 'w').write('\n'.join(out))
