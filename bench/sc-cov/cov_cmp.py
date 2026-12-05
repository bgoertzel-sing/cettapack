#!/usr/bin/env python3
"""cov_cmp.py REFDIR KDIR OUT.tsv STEM... : per query, chainer-printed STVs (REFDIR/<stem>.ref.json) vs kernel TVs
(KDIR/<stem>.k3 'Q i node s c' lines, i = the exporter's test index = covlib order).
exact     = chainer gave >= 1 STV and the kernel gives the same multiset of (s, c) IEEE doubles (bit-exact)
diff      = both non-empty, not equal          kempty = kernel no answer, chainer has one
cempty    = chainer no answer (never counted exact)    noref = query missing in the chainer output (crash/timeout)
xfail     = exporter/kernel failed or its query count differs from covlib's (whole file out)
Prints per-status totals and 'EXACT n/m'."""
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R, K, OUT = sys.argv[1:4]; stems = sys.argv[4:]
rows = []
for s in stems:
    rp = os.path.join(R, s + '.ref.json'); ref = json.load(open(rp)) if os.path.exists(rp) else {}
    ids = [l.split('\t')[0] for l in open(os.path.join(R, s + '.ids'))] if os.path.exists(os.path.join(R, s + '.ids')) else None
    kp = os.path.join(K, s + '.k3'); mp = os.path.join(K, s + '.map'); got = {}; nq = None
    if os.path.exists(kp) and os.path.getsize(kp) > 0:
        for l in open(kp):
            p = l.split()
            if p and p[0] == 'Q':
                got.setdefault(int(p[1]), [])
                if len(p) >= 5 and p[2] != 'none': got[int(p[1])].append((float(p[3]), float(p[4])))
        nq = len(got)
    for qi, qid in enumerate(ids or []):
        r = ref.get(qid); rs = None if r is None else sorted(tuple(v) for a in r for v in a[1:] if isinstance(v, list))
        if nq is None or nq != len(ids): st = 'xfail'
        elif r is None: st = 'noref'
        elif not rs: st = 'cempty'
        elif not got.get(qi): st = 'kempty'
        elif sorted(got[qi]) == rs: st = 'exact'
        else: st = 'diff'
        rows.append((qid, st, len(rs or []), len(got.get(qi, [])) if got else 0))
with open(OUT, 'w') as f:
    for r in rows: f.write('%s\t%s\t%d\t%d\n' % r)
c = collections.Counter(r[1] for r in rows)
print(' '.join('%s=%d' % kv for kv in sorted(c.items())), 'EXACT %d/%d' % (c['exact'], len(rows)))
