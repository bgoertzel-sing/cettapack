#!/usr/bin/env python3
"""p4a_ratio.py ORACLE.json CERT CHAINER_B100.json OUT.tsv -- per query: the exact full-closure value, the certified
interval, its widths, the pruned mass and budget, and the certified/measured error ratio.
Definitions (per component x in {s, c}): the point an interval answer stands for is its midpoint m = (lo + hi) / 2;
certified error = (hi - lo) / 2, the largest distance the certificate allows between m and the true value; measured
error = |m - exact|. ratio = certified / measured (>= 1 when the interval is sound). An exact answer (width 0) has
certified error 0; its measured error is 0 when it equals the oracle bit for bit, and the ratio is reported as 'exact'.
A positive certified error with measured error 0 (midpoint on the oracle) is reported as 'inf'. Exact rationals.
The chainer's budget-100 value is listed as information only."""
import sys, json
from fractions import Fraction as F
o = {int(k): v for k, v in json.load(open(sys.argv[1])).items()}
c = json.load(open(sys.argv[2])); ch = {int(k): v for k, v in json.load(open(sys.argv[3])).items()}
es, ec = [float.fromhex(c['pack']['eps'][k]) for k in ('s', 'c')] if isinstance(c['pack']['eps'], dict) else (0.0, 0.0)
rows = []
for a in c['answers']:
    q = a['qi']; v = o[q]; p = a.get('p4a') or {}
    b = ch.get(q, {}); bs = 'empty' if b.get('empty') else ('%.17g %.17g' % tuple(b['tv']) if b else '-')
    if v.get('empty'):
        rows.append([q, a['stmt'], 'no proof', '', 'no proof (certified empty)', '', '', '', '', '', '', '', bs]); continue
    s, cc = v['tv']
    iv = [float.fromhex(x) for x in a['iv']] if a.get('iv') else [float.fromhex(a['tv'][0])] * 2 + [float.fromhex(a['tv'][1])] * 2
    out = []
    for lo, hi, x in ((iv[0], iv[1], s), (iv[2], iv[3], cc)):
        m = (F(lo) + F(hi)) / 2; cert = (F(hi) - F(lo)) / 2; meas = abs(m - F(x))
        out.append((float(hi - lo), float(cert), float(meas), 'exact' if cert == 0 and meas == 0 else ('inf' if meas == 0 else '%.3g' % float(cert / meas))))
    rows.append([q, a['stmt'], '%.17g' % s, '%.17g' % cc, '[%.17g, %.17g] x [%.17g, %.17g]' % tuple(iv), '%.3g' % out[0][0], '%.3g' % out[1][0],
                 '%s/%s' % (p.get('mass', '0x0p+0'), (es.hex() if es else '-')), p.get('k', 0), out[0][3], out[1][3], '%d' % p.get('nprune', 0), bs])
with open(sys.argv[4], 'w') as f:
    f.write('qi\tstatement\texact_s\texact_c\tcertified_interval\twidth_s\twidth_c\tpruned_mass/budget\tk\tratio_s\tratio_c\tpruned\tchainer_b100_info\n')
    for r in rows: f.write('\t'.join(map(str, r)) + '\n')
print('P4A_RATIO answers=%d intervals=%d' % (len(rows), sum(1 for a in c['answers'] if (a.get('p4a') or {}).get('kind') == 'I')))
