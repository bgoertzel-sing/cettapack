#!/usr/bin/env python3
"""p4a_timing_summary.py TIMINGDIR -- medians of p4a_timing.sh: arms, speedups vs the chainer at b100, the cost ledger
(Cs, Vs, Di, Tij) and break-even K = (Cs + Vs) / (B - E), the steps of the warm path; markdown to stdout."""
import sys, os, statistics as st
D = sys.argv[1]
def rows(f): 
    L = [l.rstrip('\n').split('\t') for l in open(os.path.join(D, f))]
    return L[0], L[1:]
h, t = rows('times.tsv'); t = [r for r in t if len(r) == 4]
arm = {}
for r in t: arm.setdefault(r[1], []).append(int(r[2]))
bad = [r for r in t if r[3] != 'OK']
B = st.median(arm['chainer'])
print('| arm | runs (ms) | median ms | speedup vs chainer b100 |\n|---|---|---|---|')
for a in ('chainer', 'native_iv', 'native_tv'):
    m = st.median(arm[a]); print('| %s | %s | %.0f | %s |' % (a, ' '.join(map(str, arm[a])), m, '1.00x' if a == 'chainer' else '%.0fx' % (B / m)))
print('\nstructural check: %d runs, %d BAD' % (len(t), len(bad)))
h, L = rows('ledger.tsv')
print('\n| variant | Cs export ms | Vs oracle+emit+replay ms | Di lookup ms | Tij kernel ms (all 14 queries) | warm E ms | break-even K |\n|---|---|---|---|---|---|---|')
for v, a in (('s0_w2_wmtm', 'native_iv'), ('p4a_w2_exact', 'native_tv')):
    rr = [r for r in L if r[0] == v]
    med = lambda i: st.median(int(r[i]) for r in rr)
    cs, vs, di, tij = med(2), med(4) + med(5) + med(6), med(7), med(3); E = st.median(arm[a])
    print('| %s | %.0f | %.0f (%.0f + %.0f + %.0f) | %.0f | %.0f | %.0f | %.3f |' % (v, cs, vs, med(4), med(5), med(6), di, tij, E, (cs + vs) / (B - E)))
    print('|  verdicts | %s |' % ', '.join(sorted(set(r[8] for r in rr))))
h, S = rows('steps.tsv')
print('\n| warm-path step (fresh process, 20 reps) | median ms | min | max |\n|---|---|---|---|')
steps = {}
for r in S: steps.setdefault(r[0], []).append(int(r[2]))
for k, v in steps.items(): print('| %s | %.1f | %d | %d |' % (k, st.median(v), min(v), max(v)))
p = os.path.join(D, 'kernel_profile.txt')
if os.path.exists(p): print('\nkernel profile (one run, cumulative us): ' + ' '.join(l.split()[1] for l in open(p) if l.startswith('P4A_PROFILE')))
