#!/usr/bin/env python3
"""p2c_e2e_table.py SUMM_OUT SERVED_TSV : end-to-end wall-time table for the suite files the live 1a router routes.
Reads summ.py's first table (median chainer ms B, router ms, gate, routed-exact) and p2c_served.py's per-id rows.
Prints a markdown table of routed files (routed-exact = yes) with the ids served natively per file, then totals
over routed files and over all files (sum of medians)."""
import sys, collections
summ, served = sys.argv[1:3]
rows = []
for l in open(summ):
    if not l.startswith('| e2e_'): continue
    c = [x.strip() for x in l.strip().strip('|').split('|')]
    if len(c) < 9: continue
    rows.append(dict(w=c[0], B=float(c[1]), E=c[2], gate=c[4], routed=c[5], R=float(c[6]), x=c[7]))
    if len(rows) and rows[-1]['w'] in [r['w'] for r in rows[:-1]]: rows.pop()   # second table repeats names
sv = collections.defaultdict(lambda: [0, 0])
for l in open(served):
    t = l.rstrip('\n').split('\t')
    stem = t[0].split('#')[0]
    sv[stem][0] += t[3] == 'yes'; sv[stem][1] += t[2] == 'exact'
print('| suite file | chainer ms (median) | router ms (median) | speedup | gate rounds | ids served natively / kernel-exact ids |')
print('|---|---|---|---|---|---|')
tb = tr = 0
for r in rows:
    if not r['routed'].startswith('yes'): continue
    s = r['w'][4:]; tb += r['B']; tr += r['R']
    print('| %s | %.0f | %.0f | %.2fx | %s | %d / %d |' % (s, r['B'], r['R'], r['B'] / r['R'] if r['R'] else float('nan'), r['gate'], sv[s][0], sv[s][1]))
print()
print('Routed files: %d; sum of median chainer ms %.0f, router ms %.0f -> %.2fx' % (sum(1 for r in rows if r['routed'].startswith('yes')), tb, tr, tb / tr if tr else float('nan')))
ab = sum(r['B'] for r in rows); ar = sum(r['R'] for r in rows)
print('All %d files (kept files run the chainer): chainer %.0f ms, router %.0f ms -> %.2fx' % (len(rows), ab, ar, ab / ar if ar else float('nan')))
