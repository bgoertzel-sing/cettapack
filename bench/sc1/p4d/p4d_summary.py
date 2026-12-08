#!/usr/bin/env python3
"""p4d_summary.py (P4D): distributions from p4c_table.py tables and pln_td I lines.
usage: p4d_summary.py TABLE.tsv [INFO_FILE] [--label L]"""
import sys, statistics
def q(xs, p):
    xs = sorted(xs); 
    if not xs: return float('nan')
    i = min(len(xs) - 1, max(0, int(round(p * (len(xs) - 1))))); return xs[i]
def fmt(name, xs, f='%.4g'):
    if not xs: return '%s: none' % name
    return ('%s: n=%d min ' + f + ' p10 ' + f + ' median ' + f + ' p90 ' + f + ' max ' + f) % (name, len(xs), min(xs), q(xs, .1), statistics.median(xs), q(xs, .9), max(xs))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
lab = ([a[8:] for a in sys.argv[1:] if a.startswith('--label=')] or ['?'])[0]
rows = [l.rstrip('\n').split('\t') for l in open(args[0])]; h = rows[0]; rows = [dict(zip(h, r)) for r in rows[1:]]
fh = float.fromhex
ex = [float(r['exact_ns_med']) / 1e6 for r in rows]; pr = [float(r['pruned_ns_med']) / 1e6 for r in rows]; sp = [float(r['speed_exact_over_pruned']) for r in rows]
k = [int(r['k']) for r in rows]; npr = [int(r['np']) for r in rows]; Es = [fh(r['E_s']) for r in rows]; es = [fh(r['err_s']) for r in rows]; cw = [fh(r['cwidth']) for r in rows]
rat = [float(r['ratio_s_cert_over_meas']) for r in rows if r['ratio_s_cert_over_meas'] not in ('inf', 'n/a (0/0)')]
print('== %s' % lab)
print('answers %d, pruned (k > 0) %d (%.1f%%), contained %d, measured error <= E_s %d, exact bits equal %d' % (len(rows), sum(1 for x in k if x > 0), 100.0 * sum(1 for x in k if x > 0) / len(rows), sum(int(r['contained']) for r in rows), sum(1 for a, b in zip(es, Es) if a <= b), sum(int(r['exact_bits_equal']) for r in rows)))
print(fmt('exact ms per query', ex)); print(fmt('pruned ms per query', pr)); print(fmt('speed exact/pruned per query', sp))
print('speed of totals: %.2f (exact %.1f ms / pruned %.1f ms over %d queries)' % (sum(ex) / sum(pr), sum(ex), sum(pr), len(rows)))
print(fmt('k (tau = 2^-k), pruned answers', [x for x in k if x > 0], '%d')); print(fmt('pruned nodes per pruned answer', [x for i, x in enumerate(npr) if k[i] > 0], '%d'))
print(fmt('certified E_s', [x for i, x in enumerate(Es) if k[i] > 0])); print(fmt('measured strength error', [x for i, x in enumerate(es) if k[i] > 0])); print(fmt('confidence width', [x for i, x in enumerate(cw) if k[i] > 0]))
print(fmt('certified/measured (strength)', rat))
if len(args) > 1:
    I = [l.split() for l in open(args[1]) if l.startswith('I ')]
    print(fmt('live+frontier nodes', [int(t[3]) for t in I], '%d')); print(fmt('ladder steps', [int(t[4]) for t in I], '%d')); print(fmt('box steps', [int(t[5]) for t in I], '%d'))
    fb = [int(t[6]) for t in I]; print('exact fallbacks: whole closure live %d, ladder exhausted %d, box-step cap %d' % (sum(1 for x, kk in zip(fb, k) if x == 0 and kk == 0), fb.count(1), fb.count(2)))
