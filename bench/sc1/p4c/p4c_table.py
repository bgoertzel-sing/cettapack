#!/usr/bin/env python3
"""p4c_table.py (P4C): per-query table of the scale test from pln_prune and pln_kernel4 outputs (docs/p4c-scale-test.md).
usage: p4c_table.py ORACLE EXACT_R1[,R2,..] PRUNE_R1[,R2,..] [--label NAME] > table.tsv   (summary on stderr)
ORACLE = pln_kernel4 DAG MAP --exact | grep '^R' (the exact closure, independent binary);
EXACT  = pln_prune --exact R lines (T qi root ns s c); PRUNE = pln_prune --prune/--force lines (P ...).
Measured error of an answer = the largest distance from the exact value to a served interval end (0 for a point equal
to the exact value), per strength and confidence; containment is checked separately (exact value inside the interval).
Certified bound = E_s (strength; P4A composition) and the confidence interval width (no a-priori composition)."""
import sys, statistics
def fh(x): return float.fromhex(x)
args = [a for a in sys.argv[1:] if not a.startswith('--')]
oracle = {}
for l in open(args[0]):
    t = l.split()   # R qi j root empty s c
    oracle[(int(t[1]), int(t[3]))] = None if t[4] == '1' else (fh(t[5]), fh(t[6]))
def runs(spec, tag):
    out = []
    for p in spec.split(','):
        d = {}
        for l in open(p):
            t = l.split()
            if t[0] != tag: continue
            d[(int(t[1]), int(t[2]))] = t
        out.append(d)
    return out
ex = runs(args[1], 'T'); pr = runs(args[2], 'P')
keys = sorted(oracle)
print('\t'.join(['qi', 'root', 'exact_s', 'exact_c', 'exact_ns_med', 'pruned_ns_med', 'speed_exact_over_pruned', 'k', 'tau',
                 'np', 'nbox', 'min_iota', 'mass', 'E_s', 'cwidth', 'err_s', 'err_c', 'contained', 'exact_bits_equal',
                 'ratio_s_cert_over_meas']))
ncont = 0; bad = 0; ratios = []; sp = []; tot_e = []; tot_p = []; npr = 0; maxE = 0.0; maxcw = 0.0; nfail_bound = 0
for r in range(len(ex)):
    tot_e.append(sum(float(ex[r][k][3]) for k in keys)); tot_p.append(sum(float(pr[r][k][3]) for k in keys))
for k in keys:
    o = oracle[k]
    tns = statistics.median(float(e[k][3]) for e in ex); pns = statistics.median(float(p[k][3]) for p in pr)
    t = pr[0][k]; kk = int(t[4]); tau = fh(t[5]); mass = fh(t[6]); Es = fh(t[7]); np_ = int(t[8]); nb = int(t[9]); mio = fh(t[10])
    for p in pr[1:]:
        if p[k][4:] != t[4:]: bad += 1; sys.stderr.write('ROUND_DIFF %r\n' % (k,))
    e0 = ex[0][k]; ebits = (fh(e0[4]), fh(e0[5])) if e0[4] != 'empty' else None
    if o is None:
        cont = t[11] == 'empty'; es_ = ec_ = 0.0; cw = 0.0
    else:
        sl, sh, cl, ch = map(fh, t[11:15])
        cont = sl <= o[0] <= sh and cl <= o[1] <= ch
        es_ = max(o[0] - sl, sh - o[0]); ec_ = max(o[1] - cl, ch - o[1]); cw = ch - cl
    ncont += int(cont)
    if not cont: bad += 1; sys.stderr.write('NOT_CONTAINED %r\n' % (k,))
    if es_ > Es: nfail_bound += 1; sys.stderr.write('ERR_S_ABOVE_E_s %r\n' % (k,))
    if ec_ > cw: nfail_bound += 1; sys.stderr.write('ERR_C_ABOVE_CWIDTH %r\n' % (k,))
    eq = ebits == o
    if not eq: bad += 1; sys.stderr.write('EXACT_KERNEL_DIFF %r\n' % (k,))
    if np_: npr += 1
    ratio = (Es / es_) if es_ > 0 else ('inf' if Es > 0 else 'n/a (0/0)')
    if es_ > 0: ratios.append(Es / es_)
    maxE = max(maxE, Es); maxcw = max(maxcw, cw); sp.append(tns / pns)
    print('\t'.join(map(str, [k[0], k[1], o[0].hex() if o else 'empty', o[1].hex() if o else '', '%.0f' % tns, '%.0f' % pns,
                              '%.3f' % (tns / pns), kk, tau.hex(), np_, nb, mio.hex(), mass.hex(), Es.hex(), cw.hex(), es_.hex(),
                              ec_.hex(), int(cont), int(eq), ratio if isinstance(ratio, str) else '%.6g' % ratio])))
lab = ([a for a in sys.argv[1:] if a.startswith('--label=')] or ['--label=?'])[0][8:]
sys.stderr.write('SUMMARY %s answers=%d pruned_answers=%d contained=%d/%d err_s<=E_s=%d/%d bound_fail=%d exact_kernel_bits_equal_oracle=%s '
                 'max_E_s=%g max_cwidth=%g\n' % (lab, len(keys), npr, ncont, len(keys), len(keys) - nfail_bound, len(keys), nfail_bound,
                 'yes' if not bad else 'NO(%d)' % bad, maxE, maxcw))
sys.stderr.write('TIMING %s exact_total_ms per round %s pruned_total_ms per round %s speed(exact/pruned, totals, median round)=%.3f '
                 'per-query speed median %.3f min %.3f max %.3f\n' % (lab, ['%.3f' % (x / 1e6) for x in tot_e], ['%.3f' % (x / 1e6) for x in tot_p],
                 statistics.median(tot_e) / statistics.median(tot_p), statistics.median(sp), min(sp), max(sp)))
if ratios:
    q = statistics.quantiles(ratios, n=10) if len(ratios) > 1 else [ratios[0]]
    sys.stderr.write('RATIO %s certified/measured (strength, answers with measured error > 0: %d): min %.4g p10 %.4g median %.4g p90 %.4g max %.4g\n'
                     % (lab, len(ratios), min(ratios), q[0], statistics.median(ratios), q[-1], max(ratios)))
else:
    sys.stderr.write('RATIO %s certified/measured: no answer has a measured error > 0 (all exact points)\n' % lab)
sys.exit(1 if bad or nfail_bound else 0)
