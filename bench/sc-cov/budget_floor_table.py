#!/usr/bin/env python3
"""budget_floor_table.py REF SWEEP REF_OOS SWEEP_OOS FBDIR EXPORTER IMG : p2b budget-floor evidence. Per P5/P7-served query: literal
budget, work w (exporter trace K3_P57_TRACE), floor 6+2w, and the smallest swept budget from which the chainer's answer
equals its answer at the literal budget and stays equal up to the largest swept budget ('min-full'); 'x' budgets = a
different (partial) answer. Pass = min-full <= floor <= literal."""
import sys, json, os, subprocess, re
R, SW, RO, SWO, FB, X, IMG = sys.argv[1:8]
BS = [1,2,3,4,5,6,8,10,12,16,20,24,32,48,64,100,200,400]
def load(p):
    try: return json.load(open(p))
    except Exception: return {}
def trace(f):
    e = subprocess.run(['python3', X, f, '/tmp/p2bbft.map'], capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED='0', K3_P57_TRACE='1')).stderr
    return {int(m.group(1)): (int(m.group(2)), m.group(3)) for m in re.finditer(r'P57W (\d+) w=(\d+) budget=(\S+)', e)}
rows = []
def one(qid, ref, sweep_file, sweep_id, w, lit, bs):
    st = []
    for B in bs:
        d = load(sweep_file(B)); a = d.get(sweep_id(B))
        st.append((B, '=' if a == ref else ('0' if not a else 'x')))
    mf = None
    for i, (B, c) in enumerate(st):
        if all(cc == '=' for _, cc in st[i:]): mf = B; break
    fl = 6 + 2 * w; xs = [B for B, c in st if c == 'x']
    rows.append('%-30s literal=%-4s w=%-3d floor=%-4d min-full=%-4s partial-at=%-14s %s' % (qid, lit, w, fl, mf, ','.join(map(str, xs)) or '-',
                'PASS' if (mf is not None and mf <= fl <= int(lit)) else ('REFUSED-by-floor' if fl > int(lit) else 'FAIL')))
for f in ['tests/test_frontier_pooling.metta', 'tests/test_logic_config.metta', 'tests/test_query_adds.metta', 'tests/test.metta',
          'tests/test_numeric_pattern_dist.metta', 'tests/test_query_compute_in_compound.metta']:
    stem = os.path.basename(f)[:-6]; stem = stem[5:] if stem.startswith('test_') else stem
    ids = [l.split('\t')[0] for l in open(os.path.join(R, stem + '.ids'))]; ref = load(os.path.join(R, stem + '.ref.json'))
    for qi, (w, lit) in sorted(trace(os.path.join(IMG, f)).items()):
        qid = ids[qi]; k = qid.split('#')[1]
        def sp(B, ff=f):
            b = os.path.basename(ff)[:-6]; s2 = 'bsw%d_%s' % (B, b); s2 = s2[5:] if s2.startswith('test_') else s2
            return os.path.join(SW, 'b%d' % B, s2 + '.ref.json')
        def sid(B, ff=f, k=k):
            b = os.path.basename(ff)[:-6]; return 'bsw%d_%s#%s' % (B, b, k)
        one(qid, ref.get(qid), sp, sid, w, lit, BS)
for c in ('p5_pos_subset', 'p7_pos_compute', 'p7_pos_fold'):
    ref = load(os.path.join(RO, 'oos_%s.ref.json' % c)); full = list(ref.values())[0] if ref else None
    w, lit = trace(os.path.join(FB, 'test_p2bfb_%s.metta' % c))[0]
    one('forced:' + c, full, lambda B, c=c: os.path.join(SWO, 'b%d' % B, 'bsw%d_test_oos_%s.ref.json' % (B, c)),
        lambda B, c=c: (list(load(os.path.join(SWO, 'b%d' % B, 'bsw%d_test_oos_%s.ref.json' % (B, c))).keys()) or ['-'])[0], w, lit, BS[:16])
print('\n'.join(rows))
