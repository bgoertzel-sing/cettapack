#!/usr/bin/env python3
"""check_w1_k3.py DIR [CHAINER_DIR]: w1 answer check for export_kb3 + pln_kernel3 output.
For each <ex>.map in DIR, compare its 'Q i <kb> <goal> exp [(s,c),...]' lines (expected STVs taken from the
PeTTaChainer example's own tests) with the matching 'Q i <node> s c' lines of <ex>.k3. Exact = identical IEEE doubles.
Known non-exact/empty examples are reported but do not fail the run (see docs/PLN_KERNEL_S1.md 2.6).
Entries tagged 'from-r1-stdout' (existential_residual) take the i-th '(: (by ...' answer STV after the first banner
in CHAINER_DIR/<ex>.stdout. Exit 1 if any in-scope example is not fully exact."""
import sys, os, ast, re
KNOWN = {'flyingraven': 'DIFF (base-rate refinement mid-search; Not rule dropped)',
         'base_rate_acceptance_game_pettachainer': 'EMPTY ARM (boolean accepted? forms not parsed)',
         'stationops_fold_inverse': 'EMPTY ARM (out of kernel scope, Compute atoms)'}
D = sys.argv[1]; tot = ok = 0; bad = []
CD = sys.argv[2] if len(sys.argv) > 2 else None
def chainer_answers(ex):
    if not CD or not os.path.exists(os.path.join(CD, ex + '.stdout')): return None
    out = []; seen = False
    for l in open(os.path.join(CD, ex + '.stdout'), errors='replace'):
        if l.startswith('(====='): seen = True; continue
        if seen and l.startswith('(: (by'):
            m = re.findall(r'\(STV ([-0-9.eE]+) ([-0-9.eE]+)\)', l)
            if m: out.append((float(m[-1][0]), float(m[-1][1])))
    return out
for f in sorted(x for x in os.listdir(D) if x.endswith('.map')):
    ex = f[:-4]; exp = {}; got = {}
    for l in open(os.path.join(D, f)):
        if l.startswith('Q ') and ' exp ' in l:
            q = int(l.split()[1]); v = ast.literal_eval(l.split(' exp ', 1)[1].strip())
            if v == ['from-r1-stdout']:
                ca = chainer_answers(ex)
                exp[q] = [ca[q]] if ca is not None and q < len(ca) else [('MISSING-CHAINER-REF',)]
            else:
                exp[q] = [tuple(map(float, t)) for t in v]
    k3 = os.path.join(D, ex + '.k3')
    if os.path.exists(k3):
        for l in open(k3):
            p = l.split()
            if p and p[0] == 'Q' and len(p) >= 5: got.setdefault(int(p[1]), []).append((float(p[3]), float(p[4])))
    n = sum(len(v) for v in exp.values())
    m = sum(1 for q, v in exp.items() for e in v if e in got.get(q, []))
    extra = sorted(set(got) - set(exp))
    tag = KNOWN.get(ex)
    print('%-42s %d/%d exact%s%s' % (ex, m, n, '  extra-q %s' % extra if extra else '', '  [%s]' % tag if tag else ''))
    if tag: continue
    tot += n; ok += m
    if m != n or extra or n == 0: bad.append(ex)
print('TOTAL in-scope exact %d/%d over %d examples%s' % (ok, tot, len([1 for f in os.listdir(D) if f.endswith('.map') and f[:-4] not in KNOWN]), '; FAIL: ' + ','.join(bad) if bad else ''))
sys.exit(1 if bad else 0)
