#!/usr/bin/env python3
"""check_w1_k3.py DIR CHAINER_DIR: w1 answer check for export_kb3 + pln_kernel3 output, against the chainer's
actual printed values.

Reference (review 3, finding 2): for each <ex>.map in DIR, query i is compared with the chainer's ACTUAL answer
in CHAINER_DIR/<ex>.stdout, i.e. the part before ", should" on the i-th 'is ' line (the PeTTaChainer test
line prints 'is <actual>, should <expected>'). Every STV in that actual part is taken in order (one STV for
an STV answer, two for a CTV answer); the kernel's 'Q i <node> s c' lines of <ex>.k3 must give exactly those
doubles (identical IEEE doubles), the same count, and no extra queries. The example's own expected values
('exp [...]' in the .map) are no longer the reference; they are only reported as a side note
(chainer_vs_example) so a chainer that disagrees with its own test is visible.
Entries tagged 'from-r1-stdout' (existential_residual, whose example has no 'is' tests) take the i-th
'(: (by ...' answer STV after the first banner in CHAINER_DIR/<ex>.stdout (unchanged).
Known non-exact/empty examples are reported but do not fail the run (see docs/PLN_KERNEL_S1.md 2.6).
Exit 1 if any in-scope example is not fully exact, or if the chainer reference is missing."""
import sys, os, ast, re
KNOWN = {'flyingraven': 'DIFF (base-rate refinement mid-search; Not rule dropped)',
         'base_rate_acceptance_game_pettachainer': 'EMPTY ARM (boolean accepted? forms not parsed)',
         'stationops_fold_inverse': 'EMPTY ARM (out of kernel scope, Compute atoms)'}
STV = r'\(STV ([-0-9.eE]+) ([-0-9.eE]+)\)'
if len(sys.argv) < 3:
    sys.exit('usage: check_w1_k3.py KERNEL_DIR CHAINER_DIR')
D, CD = sys.argv[1], sys.argv[2]
tot = ok = 0; bad = []

def stdout_lines(ex):
    p = os.path.join(CD, ex + '.stdout')
    return list(open(p, errors='replace')) if os.path.exists(p) else None

def chainer_is_actual(ex):
    """[[(s,c),...] per 'is' line], the STVs of the actual part (before ', should')."""
    ls = stdout_lines(ex)
    if ls is None: return None
    out = []
    for l in ls:
        if not l.startswith('is '): continue
        if ', should ' not in l: out.append(None); continue
        actual = l[3:l.index(', should ')]
        out.append([(float(s), float(c)) for s, c in re.findall(STV, actual)])
    return out

def chainer_banner_answers(ex):
    ls = stdout_lines(ex)
    if ls is None: return None
    out = []; seen = False
    for l in ls:
        if l.startswith('(====='): seen = True; continue
        if seen and l.startswith('(: (by'):
            m = re.findall(STV, l)
            if m: out.append((float(m[-1][0]), float(m[-1][1])))
    return out

for f in sorted(x for x in os.listdir(D) if x.endswith('.map')):
    ex = f[:-4]; ref = {}; example_exp = {}; got = {}; notes = []
    acts = None
    for l in open(os.path.join(D, f)):
        if not (l.startswith('Q ') and ' exp ' in l): continue
        q = int(l.split()[1]); v = ast.literal_eval(l.split(' exp ', 1)[1].strip())
        if v == ['from-r1-stdout']:
            ca = chainer_banner_answers(ex)
            ref[q] = [ca[q]] if ca is not None and q < len(ca) else [('MISSING-CHAINER-REF',)]
        else:
            example_exp[q] = [tuple(map(float, t)) for t in v]
            if acts is None: acts = chainer_is_actual(ex)
            if acts is None or q >= len(acts) or acts[q] is None:
                ref[q] = [('MISSING-CHAINER-REF',)]
            else:
                ref[q] = acts[q]
                if acts[q] != example_exp[q]: notes.append('q%d chainer!=example' % q)
    k3 = os.path.join(D, ex + '.k3')
    if os.path.exists(k3):
        for l in open(k3):
            p = l.split()
            if p and p[0] == 'Q' and len(p) >= 5: got.setdefault(int(p[1]), []).append((float(p[3]), float(p[4])))
    n = sum(len(v) for v in ref.values())
    # exact per query: same multiset of doubles, same count
    m = 0
    for q, v in ref.items():
        g = list(got.get(q, []))
        for e in v:
            if e in g: g.remove(e); m += 1
        if v and v[0] == ('MISSING-CHAINER-REF',): notes.append('q%d MISSING chainer reference' % q)
        elif len(got.get(q, [])) != len(v): notes.append('q%d count kernel=%d chainer=%d' % (q, len(got.get(q, [])), len(v)))
    extra = sorted(set(got) - set(ref))
    tag = KNOWN.get(ex)
    print('%-42s %d/%d exact vs chainer actual%s%s%s' % (ex, m, n, '  extra-q %s' % extra if extra else '',
          '  [' + '; '.join(notes) + ']' if notes else '', '  [%s]' % tag if tag else ''))
    if tag: continue
    tot += n; ok += m
    if m != n or extra or n == 0 or any('count' in x for x in notes): bad.append(ex)
nin = len([1 for f in os.listdir(D) if f.endswith('.map') and f[:-4] not in KNOWN])
print('TOTAL in-scope exact vs chainer actual %d/%d over %d examples%s' % (ok, tot, nin, '; FAIL: ' + ','.join(bad) if bad else ''))
sys.exit(1 if bad else 0)
