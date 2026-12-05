#!/usr/bin/env python3
# fr_sam6.py STDOUT [LASTLINE]: find which cpu-out values merge (PLN revision, k=800) to flyingraven Sam's answer.
import re, sys
F = sys.argv[1]; LAST = int(sys.argv[2]) if len(sys.argv) > 2 else 285
T = (0.9636833710184354, 0.902011854694304)
def c2n(c): return (c*800)/(1-min(c, 0.9999))
def mg(a, b):
    n1 = c2n(a[1]); n2 = c2n(b[1]); c = n1+n2
    return (((a[0]*n1)+(b[0]*n2))/c, c/(c+800))
V = {}
for i, l in enumerate(open(F, errors='replace'), 1):
    if i > LAST: break
    if l.startswith('(cpu-out'):
        for s, c in re.findall(r'STV ([-0-9.e]+) ([-0-9.e]+)', l)[-1:]:
            V.setdefault((float(s), float(c)), []).append('L%d:%s' % (i, l.split()[1]))
W = list(V.items())
hits = 0
for a, la in W:
    for b, lb in W:
        if a[1] < b[1]: continue
        r = mg(a, b)
        if r == T: print('EXACT', a, la[:3], '+', b, lb[:3]); hits += 1
        elif abs(r[0]-T[0]) < 1e-9 and abs(r[1]-T[1]) < 1e-9: print('NEAR', a, la[:2], '+', b, lb[:2], r)
print('values', len(V), 'exact pairs', hits)
