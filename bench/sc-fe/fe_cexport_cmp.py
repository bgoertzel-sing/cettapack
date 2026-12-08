#!/usr/bin/env python3
"""sc-fe-v3 Do 4: the C export (bench/sc1/cpx/t_exp.c, as accept_p2d) against export_kb3.py on every edit in VERDICTS
(all rows, covered or not) and every base program: dag and map must be byte-equal. Times both exporters.
usage: FE_CEXPORT=<t_exp> fe_cexport_cmp.py VERDICTS.tsv   -> one line per program + TOTAL"""
import sys, os, json, time, subprocess
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'sc-inc'))
import edits
ROOT = os.path.abspath(os.path.join(H, '..', '..')); PYX = [sys.executable, os.path.join(ROOT, 'bench/s1/kernel/export_kb3.py')]; CX = os.environ['FE_CEXPORT']
def run(cmd, src, pre):
    t0 = time.time(); r = subprocess.run(cmd + [src, pre + '.map'], stdout=open(pre + '.dag', 'w'), stderr=subprocess.DEVNULL)
    return r.returncode, (time.time() - t0) * 1000, open(pre + '.dag', 'rb').read(), open(pre + '.map', 'rb').read()
rows = [l.rstrip('\n').split('\t') for l in open(sys.argv[1])]; progs = []
for w in sorted({r[0] for r in rows}): progs.append((w, 'base', edits.X + w + '.metta'))
for r in rows: progs.append((r[0], 'e' + r[1], None))
tot = dict(n=0, eq=0, diff=0, err=0, c_ms=0.0, py_ms=0.0)
for w, tag, src in progs:
    pre = os.path.join(edits.X, 'sci_cx_%s_%s' % (w, tag))
    if src is None: src = pre + '.src.metta'; edits.apply(w, int(tag[1:]), src)
    rc1, ms1, d1, m1 = run([CX], src, pre + '.c'); rc2, ms2, d2, m2 = run(PYX, src, pre + '.py')
    k = 'err' if rc1 or rc2 else ('eq' if d1 == d2 and m1 == m2 else 'diff')
    tot['n'] += 1; tot[k] += 1; tot['c_ms'] += ms1; tot['py_ms'] += ms2
    print('%s %s %s c_ms=%.1f py_ms=%.1f rc=%d/%d%s' % (w, tag, k.upper(), ms1, ms2, rc1, rc2, '' if k != 'diff' else ' dag=%s map=%s' % (d1 == d2, m1 == m2)), flush=True)
    for f in os.listdir(edits.X):
        if f.startswith('sci_cx_%s_%s.' % (w, tag)): os.remove(os.path.join(edits.X, f))
tot['c_ms'] = round(tot['c_ms']); tot['py_ms'] = round(tot['py_ms']); print('TOTAL', json.dumps(tot))
