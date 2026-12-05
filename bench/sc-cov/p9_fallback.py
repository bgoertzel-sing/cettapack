#!/usr/bin/env python3
"""p9_fallback.py EXPORTER KERNEL WORKDIR : forced-fallback tests for P9 (p2-coverage-design.md section 3).
Each case is test_implication_inversion.metta plus one change. The positive case must give the chainer's TV
bit-exact; each negative case must be REFUSED with its reason and give no kernel answer (the query falls back).
(d) = gate (f) is the routing-time per-file byte gate, tested by the 1a acceptance tooling, not here."""
import sys, os, subprocess
EXP, KER, WD = sys.argv[1:4]
BASE = ['!(compileadd invKb (: r (Implication (P $x) (Q $x)) (CTV (STV 0.8 0.9) (STV 0.1 0.9))))',
        '!(compileadd invKb (: qa (Q alice) (STV 0.9 0.8)))']
PB = ['!(compileadd invKb (: pb (P bob) (STV 0.7 0.8)))']
Q = '!(test (query 200 invKb (: $prf (P alice) $tv)) ())'
CASES = [  # name, lines, env, expected: ('tv', s, c) or ('refused', reason prefix)
 ('pos', BASE+PB, {}, ('tv', '0.73616224026328703', '0.00036043071385364689')),
 ('a_store_computed', BASE+PB+['!(store-computed-base-rate! invKb (P $x) (STV 0.4 0.2) base-rate)'], {}, ('refused', 'p9-a ')),
 ('b_fact_order', BASE+['!(compileadd invKb (: p%d (P b%d) (STV %s 1.0)))' % (i, i, s) for i, s in enumerate(('0.1', '0.2', '0.3'))], {}, ('refused', 'p9-b fact order')),
 ('b_tie', BASE+PB+['!(compileadd invKb (: pc (P carl) (STV 0.7 0.5)))'], {}, ('refused', 'p9-b tie')),
 ('c_size', BASE+PB, {'K3_P9_MAX': '1'}, ('refused', 'p9-c size')),
 # review 1 finding 1: these 4 terms agree under the old 4 orders (KB, reverse, sorted, reverse-sorted) but two other
 # permutations give different float sums; the proof-based order check must refuse.
 ('b_permutation', BASE+['!(compileadd invKb (: p%d (P b%d) (STV %s 1.0)))' % (i, i, s) for i, s in enumerate(('0.1', '0.7', '0.7', '0.9'))], {}, ('refused', 'p9-b fact order')),
 # review 1 finding 2: at budget 32 the chainer can stop inside the fold (partial TV); below the floor the side falls back.
 ('c_budget', BASE+PB, {}, ('refused', 'p9-c budget'), Q.replace('query 200', 'query 32')),
 ('e_unmodelled', BASE+PB+['!(compileadd invKb (: bi (BiImplication (R alice) (P alice)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'], {}, ('refused', 'p9-e ')),
]
bad = 0
for case in CASES:
    nm, lines, env, exp = case[:4]; q = case[4] if len(case) > 4 else Q
    f = os.path.join(WD, 'test_p9fb_%s.metta' % nm); open(f, 'w').write('\n'.join(['!(import! &self ../petta_chainer)']+lines+[q])+'\n')
    e = dict(os.environ, PYTHONHASHSEED='0', **env)
    d = subprocess.run(['python3', EXP, f, f[:-6]+'.map'], capture_output=True, text=True, env=e, timeout=60)
    k = ''
    if d.returncode == 0:
        open(f[:-6]+'.dag', 'w').write(d.stdout); k = subprocess.run([KER, f[:-6]+'.dag'], capture_output=True, text=True, timeout=60).stdout
    # kernel answers on stdout; the exporter's refusals ('REFUSED <query> <reason>') on stderr
    ql = [l for l in k.splitlines() if l.startswith('Q 0 ')]; rl = [l for l in d.stderr.splitlines() if l.startswith('REFUSED 0 ')]
    if exp[0] == 'tv': ok = len(ql) == 1 and ql[0].split()[3:5] == list(exp[1:]) and not rl
    else: ok = ql == ['Q 0 none'] and len(rl) >= 1 and rl[0][len('REFUSED 0 '):].startswith(exp[1])
    bad += not ok
    print('%-18s %s  %s | %s' % (nm, 'PASS' if ok else 'FAIL', ' '.join(ql), ' '.join(rl)[:90]))
print('P9 forced fallback: %d/%d pass' % (len(CASES)-bad, len(CASES))); sys.exit(1 if bad else 0)
