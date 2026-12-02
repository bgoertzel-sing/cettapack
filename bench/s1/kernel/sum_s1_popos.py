#!/usr/bin/env python3
"""sum_s1_popos.py OUTDIR RUNS: S1 pop-os summary, recomputed from the committed time files only.

Inputs (written by run_s1_popos.sh): OUTDIR/w1 (run_w1_k3.sh), OUTDIR/w3 and OUTDIR/w4 (run_pair_k2.sh).
All times are GNU time %e wall seconds (resolution 0.01 s), one cold process each.
Per round r:
  chainer_r = cetta wall (w1: summed over the 8 in-scope examples)
  kernel_r  = build_r + export_r + query_r  (w1: one build per round + export and kernel eval summed over the
              8 examples; w3/w4: build + export_kb2 + pln_kernel2 of that round)
  paired speedup_r = chainer_r / kernel_r
Reported: median [min..max] over the RUNS rounds of each quantity and of the paired speedup.
The in-process query time (pln_bench, BENCH_REPS, ns per batch) is reported separately for w3/w4; it is not
part of the end-to-end kernel time."""
import sys, os, re, statistics as st
O = sys.argv[1]; R = int(sys.argv[2])
W1_IN = ['deductionrevision', 'raveninduction', 'direct', 'existential_residual', 'machine_failure_inversion',
         'raveninduction_implication_pettachainer', 'smokes', 'toothbrush']
W1_OUT = {'flyingraven': 'DIFF: chainer refines Bird/flies fold base rates mid-search (Sam); kernel has no Not op (Pingu); doc 2.6',
          'base_rate_acceptance_game_pettachainer': 'EMPTY ARM: boolean accepted? tests not parsed by export_kb3; doc 2.6',
          'stationops_fold_inverse': 'EMPTY ARM: Compute-atom tests, out of kernel scope; doc 2.6'}
def wall(p):
    ls = [l for l in open(p).read().split('\n') if l.strip()]
    return float(ls[-1].split()[-4] if ls[-1].startswith('build') else ls[-1].split()[0])
def mr(xs, f='%.2f'):
    return (f + ' [' + f + '..' + f + ']') % (st.median(xs), min(xs), max(xs))
def row(label, xs, f='%.2f'): print('  %-34s %s' % (label, mr(xs, f)))
print('# S1 pop-os paired timing, RUNS=%d, cold processes, arm order alternating per round (odd: chainer first)' % R)
print('# values: median [min..max] over rounds, wall seconds (GNU time, 0.01 s resolution)')
for f in ('w1/env.txt', 'w3/env.txt', 'w4/env.txt'):
    if os.path.exists(os.path.join(O, f)): print('# %s: %s' % (f, open(os.path.join(O, f)).read().strip().replace('\n', ' | ')))
# w1
print('\n## w1 (8 in-scope examples; export_kb3 + pln_kernel3)')
C, B, E, Q = [], [], [], []
per = {n: ([], [], []) for n in W1_IN}
for r in range(1, R + 1):
    c = e = q = 0.0
    for n in W1_IN:
        cn = wall('%s/w1/chainer/r%d/%s.time' % (O, r, n)); en = wall('%s/w1/kernel/r%d/%s.export.time' % (O, r, n))
        qn = wall('%s/w1/kernel/r%d/%s.kernel.time' % (O, r, n))
        per[n][0].append(cn); per[n][1].append(en); per[n][2].append(qn); c += cn; e += en; q += qn
    C.append(c); E.append(e); Q.append(q); B.append(wall('%s/w1/kernel/r%d/build.time' % (O, r)))
K = [b + e + q for b, e, q in zip(B, E, Q)]; S = [c / k for c, k in zip(C, K)]
row('chainer (sum of 8)', C); row('kernel build (1 per round)', B); row('kernel export (sum of 8)', E)
row('kernel query (sum of 8)', Q); row('kernel total = build+export+query', K); row('paired speedup chainer/kernel', S, '%.1f')
print('  per round: ' + '; '.join('r%d chainer %.2f kernel %.2f -> %.1fx' % (r + 1, C[r], K[r], S[r]) for r in range(R)))
print('  per example (median over rounds; chainer | export | query):')
for n in W1_IN:
    print('    %-40s %7.2f | %5.2f | %5.2f' % (n, st.median(per[n][0]), st.median(per[n][1]), st.median(per[n][2])))
print('  out of scope (timed by the harness, not in the headline):')
for n, why in W1_OUT.items():
    cs = [wall('%s/w1/chainer/r%d/%s.time' % (O, r, n)) for r in range(1, R + 1)]
    print('    %-40s chainer %s  -- %s' % (n, mr(cs), why))
# w3, w4
names = {'w3': 's0_w3_benchgen', 'w4': 's1_w4'}
for w in ('w3', 'w4'):
    print('\n## %s (%s; export_kb2 + pln_kernel2)' % (w, names[w]))
    C = [wall('%s/%s/chainer/r%d/%s.time' % (O, w, r, names[w])) for r in range(1, R + 1)]
    B = [wall('%s/%s/kernel/r%d/build.time' % (O, w, r)) for r in range(1, R + 1)]
    E = [wall('%s/%s/kernel/r%d/export.time' % (O, w, r)) for r in range(1, R + 1)]
    Q = [wall('%s/%s/kernel/r%d/kernel.time' % (O, w, r)) for r in range(1, R + 1)]
    NS = []
    for r in range(1, R + 1):
        m = re.search(r'ns_per_batch=([0-9.]+)', open('%s/%s/kernel/r%d/bench.err' % (O, w, r)).read())
        NS.append(float(m.group(1)) / 1000 if m else float('nan'))
    K = [b + e + q for b, e, q in zip(B, E, Q)]; S = [c / k for c, k in zip(C, K)]
    row('chainer', C); row('kernel build', B); row('kernel export', E); row('kernel query (process wall)', Q)
    row('kernel total = build+export+query', K); row('paired speedup chainer/kernel', S, '%.1f')
    row('in-process query, us per batch', NS, '%.2f')
    print('  per round: ' + '; '.join('r%d chainer %.2f kernel %.2f -> %.1fx' % (r + 1, C[r], K[r], S[r]) for r in range(R)))
print('\n## equivalence per round')
for f in ('w1/CHECK.txt', 'w3/answers.txt', 'w4/answers.txt'):
    p = os.path.join(O, f)
    if not os.path.exists(p): print('MISSING', f); continue
    for l in open(p):
        if re.match(r'(== r\d|TOTAL|r\d+ |all_rounds|SOME_ROUND|w1_check)', l): print('  %s: %s' % (f.split('/')[0], l.rstrip()))
