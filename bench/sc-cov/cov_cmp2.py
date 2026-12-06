#!/usr/bin/env python3
"""cov_cmp2.py REFDIR KDIR OUT.tsv STEM... : p2b. Like cov_cmp.py (same statuses, same TV-exact rule), plus the bound
atom: for each query the kernel's answer statements (the exporter's map: node id -> '... = <statement>') are compared
with the chainer's printed statements. Column 5 'atom' is
  atom-eq   the (statement, s, c) multiset equals the chainer's, bit for bit
  atom-ne   TV-exact but some statement differs (counts as NOT exact under --strict)
  -         not TV-exact
A query whose pattern has no variable binds nothing; its kernel statement can still differ in form (e.g. the shape
query's HYP), so --strict only demotes TV-exact queries whose pattern has a variable.
Prints 'EXACT n/m' (TV-exact, = cov_cmp.py) and 'EXACT-ATOM n/m' (TV-exact, and atom-eq wherever the pattern binds)."""
import sys, os, json, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R, K, OUT = sys.argv[1:4]; stems = sys.argv[4:]
rows = []
for s in stems:
    rp = os.path.join(R, s + '.ref.json'); ref = json.load(open(rp)) if os.path.exists(rp) else {}
    idp = os.path.join(R, s + '.ids')
    ids = [l.rstrip('\n').split('\t') for l in open(idp)] if os.path.exists(idp) else []
    kp = os.path.join(K, s + '.k3'); mpth = os.path.join(K, s + '.map'); got = {}; nq = None; stm = {}
    if os.path.exists(mpth):
        for l in open(mpth):
            p = l.split(' ', 1)
            if p[0].isdigit() and ' = ' in l: stm[int(p[0])] = l.rstrip('\n').rsplit(' = ', 1)[1]
    if os.path.exists(kp) and os.path.getsize(kp) > 0:
        for l in open(kp):
            p = l.split()
            if p and p[0] == 'Q':
                got.setdefault(int(p[1]), [])
                if len(p) >= 5 and p[2] != 'none' and p[3] != 'empty': got[int(p[1])].append((stm.get(int(p[2]), '?'), float(p[3]), float(p[4])))
        nq = len(got)
    for qi, row in enumerate(ids):
        qid = row[0]; pat = row[3] if len(row) > 3 else ''
        r = ref.get(qid); rs = None if r is None else sorted(tuple(v) for a in r for v in a[1:] if isinstance(v, list))
        rst = None if r is None else sorted((a[0],) + tuple(v) for a in r for v in a[1:] if isinstance(v, list))
        if nq is None or nq != len(ids): st = 'xfail'
        elif r is None: st = 'noref'
        elif not rs: st = 'cempty'
        elif not got.get(qi): st = 'kempty'
        elif sorted(g[1:] for g in got[qi]) == rs: st = 'exact'
        else: st = 'diff'
        at = '-'
        if st == 'exact': at = 'atom-eq' if sorted(got[qi]) == rst else 'atom-ne'
        rows.append((qid, st, len(rs or []), len(got.get(qi, [])), at, '$' in pat))
with open(OUT, 'w') as f:
    for r in rows: f.write('%s\t%s\t%d\t%d\t%s\t%s\n' % (r[0], r[1], r[2], r[3], r[4], 'binds' if r[5] else 'ground'))
c = collections.Counter(r[1] for r in rows)
strict = sum(1 for r in rows if r[1] == 'exact' and (r[4] == 'atom-eq' or not r[5]))
print(' '.join('%s=%d' % kv for kv in sorted(c.items())), 'EXACT %d/%d' % (c['exact'], len(rows)), 'EXACT-ATOM %d/%d' % (strict, len(rows)))
