#!/usr/bin/env python3
"""p5p7_fallback.py EXPORTER KERNEL WORKDIR [CETTA_IMG] : p2b forced-fallback and positive tests for P5 and P7a/b
(p2-coverage-design.md section 3). Each case is one small program with one query (index 0). A positive case must give
the expected TV bit-exact AND the expected bound atom (the exporter's map statement). A negative case must be REFUSED
with its reason prefix and give no kernel answer (the query falls back to the chainer).
With CETTA_IMG (a PeTTaChainer b0e24f9b image with ./cetta), every case is also run through the chainer once and its
printed answers are shown, so a refusal is visibly a case the chainer does answer (the refusal is not trivial)."""
import sys, os, subprocess, re
EXP, KER, WD = sys.argv[1:4]; IMG = sys.argv[4] if len(sys.argv) > 4 else None
I = '!(import! &self ../petta_chainer)'
def q(kb, pat, n=100): return '!(test (query %d %s (: $prf %s $tv)) ())' % (n, kb, pat)
CASES = [  # name, lines, query, expected ('tv', s, c, atom) | ('refused', prefix)
 # P5 positive: a strict subset of a stored bundle gets the marginal projection TV (frontier_pooling#3 shape)
 ('p5_pos_subset', ['!(compileadd k (: bc (And (M e1 cook) (A e1 bob) (P e1 dinner)) (STV 0.9 0.99)))'],
  q('k', '(And (A $e bob) (M $e cook))'), ('tv', '0.9', '0.9889012208657048', '(And (A e1 bob) (M e1 cook))')),
 # budget floor (P5/P7 analogue of P9 (c)): the same query at budget 4: the chainer's answer there is partial or none
 # (budget sweep), the floor 6 + 2*w refuses it
 ('p57_c_budget', ['!(compileadd k (: bc (And (M e1 cook) (A e1 bob) (P e1 dinner)) (STV 0.9 0.99)))'],
  q('k', '(And (A $e bob) (M $e cook))', 4), ('refused', 'p57-c budget')),
 # P5 (a): a conjunct of a stored And whose other conjunct has its own fact: the strong projection ((proj 0 s) a) exists
 # and gives (0, 0.99), not the marginal (0, 0)
 ('p5_a_strong', ['!(compileadd k (: s (And (P x) (Q x)) (STV 0.0 0.99)))', '!(compileadd k (: a (Q x) (STV 1.0 0.99)))'],
  q('k', '(P x)'), ('refused', 'p5-a strong projection')),
 # P5 (b): (C e) is derived from (A e), whose only proof is a marginal of s; the frontier meets s's evidence twice, once
 # in a pool (B e) and once outside it (C e): the chainer rejects that overlap, the exporter falls back
 # (s = (1, 0.9) and b1 = (1, 0.9) so that the strong projection of (A e) has the marginal's TV and (a) does not apply.)
 # The combination (b1, C) is valid and the chainer answers with it; (marginal of s, C) overlaps outside a pool.
 ('p5_b_overlap', ['!(compileadd k (: s (And (A e) (B e)) (STV 1.0 0.9)))', '!(compileadd k (: b1 (B e) (STV 1.0 0.9)))',
                   '!(compileadd k (: t (T e) (STV 1.0 0.9)))',
                   '!(compileadd k (: r (Implication (And (A $x) (T $x)) (C $x)) (CTV (STV 0.8 0.9) (STV 0.1 0.9))))'],
  q('k', '(And (B $e) (C $e))'), ('refused', 'p5-b evidence overlap')),
 # Same overlap with no valid combination: the chainer answers nothing; without (b) the kernel would answer the
 # overlapping conjunction.
 ('p5_b_overlap_none', ['!(compileadd k (: s (And (A e) (B e)) (STV 0.9 0.99)))', '!(compileadd k (: t (T e) (STV 1.0 0.9)))',
                   '!(compileadd k (: r (Implication (And (A $x) (T $x)) (C $x)) (CTV (STV 0.8 0.9) (STV 0.1 0.9))))'],
  q('k', '(And (B $e) (C $e))'), ('refused', 'p5-b evidence overlap')),
 # P5 (c): a rule-derived And source (frontier_pooling#10 shape)
 ('p5_c_derived', ['!(compileadd k (: r (Implication (PartOf $x g) (And (M (sk $x) bark) (A (sk $x) $x) (Past (sk $x)))) (STV 1.0 0.9)))',
                   '!(compileadd k (: fp (PartOf fido g) (STV 1.0 0.99)))'],
  q('k', '(And (Past $e) (M $e bark) (A $e fido))'), ('refused', 'p5-c rule-derived And source')),
 # P7 positive: scalar Compute in a rule body and in the bound atom (numeric_pattern_dist shape)
 ('p7_pos_compute', ['!(compileadd k (: f1 (At (X 10.0) 1) (STV 1.0 0.9)))', '!(compileadd k (: f2 (At (Z 20.0) 2) (STV 1.0 0.9)))',
                     '!(compileadd k (: r (Implication (And (At (X $x) $t) (Compute + ($t 1) -> $t1) (At (Z $z) $t1)) (S $x $z $t1)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'],
  q('k', '(S $x $z $t)'), ('tv', '1.0', '0.8180272246449015', '(S 10.0 20.0 2)')),
 # P7 positive: numeric FoldAll with a + lambda (test.metta#23 shape)
 ('p7_pos_fold', ['!(compileadd k (: p1 (Sc a 1) (STV 1.0 1.0)))', '!(compileadd k (: p2 (Sc b 2) (STV 0.5 0.3)))', '!(compileadd k (: p3 (Sc c 4) (STV 1.0 1.0)))',
                  '!(compileadd k (: fr (Implication (FoldAll (Sc $n $v) $v 0 (|-> ($acc $e) (+ $acc $e)) -> $t) (Tot $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'],
  q('k', '(Tot $x)'), ('tv', '1.0', '0.9998000399670116', '(Tot 7)')),
 # P7 (a): a builtin outside the whitelist (division)
 ('p7_a_builtin', ['!(compileadd k (: f1 (N a 4) (STV 1.0 1.0)))',
                   '!(compileadd k (: r (Implication (And (N $x $v) (Compute / ($v 2) -> $h)) (H $x $h)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'],
  q('k', '(H $x $h)'), ('refused', 'p7-a builtin / not whitelisted')),
 # P7 (c): fold-on-fold cycle: the fold's own result matches its pattern
 ('p7_c_cycle', ['!(compileadd k (: t1 (Total a 1) (STV 1.0 1.0)))', '!(compileadd k (: t2 (Total b 2) (STV 1.0 1.0)))',
                 '!(compileadd k (: fr (Implication (FoldAll (Total $k $n) $n 0 (|-> ($acc $e) (+ $acc $e)) -> $t) (Total all $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'],
  q('k', '(Total all $x)'), ('refused', 'p7-c fold')),
 # P7 (c): fold function outside the whitelist (product)
 ('p7_c_fn', ['!(compileadd k (: p1 (Sc a 2) (STV 1.0 1.0)))', '!(compileadd k (: p2 (Sc b 3) (STV 1.0 1.0)))',
              '!(compileadd k (: fr (Implication (FoldAll (Sc $n $v) $v 1 (|-> ($acc $e) (* $acc $e)) -> $t) (Prod $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'],
  q('k', '(Prod $x)'), ('refused', 'p7-c fold function')),
 # P7 (c) with P9 (b): a float sum whose value depends on the order the chainer meets the elements
 ('p7_c_float_order', ['!(compileadd k (: p1 (Sc a 0.1) (STV 1.0 1.0)))', '!(compileadd k (: p2 (Sc b 0.2) (STV 1.0 1.0)))', '!(compileadd k (: p3 (Sc c 0.3) (STV 1.0 1.0)))',
                       '!(compileadd k (: fr (Implication (FoldAll (Sc $n $v) $v 0 (|-> ($acc $e) (+ $acc $e)) -> $t) (Tot $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'],
  q('k', '(Tot $x)'), ('refused', 'p7-c float fold order')),
 # P7 (c): an element with two proofs (a fact and a rule): whether the chainer counts it once or twice is not modelled
 ('p7_c_multiproof', ['!(compileadd k (: p1 (Sc a 1) (STV 1.0 1.0)))', '!(compileadd k (: b1 (Base a) (STV 1.0 1.0)))',
                      '!(compileadd k (: r (Implication (Base $n) (Sc $n 1)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))',
                      '!(compileadd k (: fr (Implication (FoldAll (Sc $n $v) $v 0 (|-> ($acc $e) (+ $acc $e)) -> $t) (Tot $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'],
  q('k', '(Tot $x)'), ('refused', 'p7-c fold element with 2 proofs')),
 # P7 (c), review 1 finding 1: a self-cycle whose fixpoint is reached at once: the result (Total all 0) matches the
 # fold's own pattern and adds 0, so the value does not change; the check must use the final round's elements
 ('p7_c_cycle_fix', ['!(compileadd k (: t1 (Total a 0) (STV 1.0 1.0)))', '!(compileadd k (: t2 (Total b 0) (STV 1.0 1.0)))',
                     '!(compileadd k (: fr (Implication (FoldAll (Total $k $n) $n 0 (|-> ($acc $e) (+ $acc $e)) -> $t) (Total all $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'],
  q('k', '(Total all $x)'), ('refused', 'p7-c fold-on-fold cycle')),
 # P7 (c), review 1 finding 1: a cycle through a second fold: f1 folds (P $n $v) into (T1 t), f2 folds (T1 $v) into (T2 t),
 # and a rule derives (P z 5) from (T2 $t). Both values reach a fixpoint (8), but f1 counts an element derived from its own result
 ('p7_c_cycle2', ['!(compileadd k (: p1 (P a 1) (STV 1.0 1.0)))', '!(compileadd k (: p2 (P b 2) (STV 1.0 1.0)))',
                  '!(compileadd k (: f1 (Implication (FoldAll (P $n $v) $v 0 (|-> ($acc $e) (+ $acc $e)) -> $t) (T1 $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))',
                  '!(compileadd k (: f2 (Implication (FoldAll (T1 $v) $v 0 (|-> ($acc $e) (+ $acc $e)) -> $t) (T2 $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))',
                  '!(compileadd k (: r (Implication (T2 $t) (P z 5)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'],
  q('k', '(T2 $x)'), ('refused', 'p7-c fold-on-fold cycle')),
 # the same query on (T1 $x) of that program: also refused (the whole KB's P7 is off after the refusal)
 ('p7_c_cycle2_t1', ['!(compileadd k (: p1 (P a 1) (STV 1.0 1.0)))', '!(compileadd k (: p2 (P b 2) (STV 1.0 1.0)))',
                  '!(compileadd k (: f1 (Implication (FoldAll (P $n $v) $v 0 (|-> ($acc $e) (+ $acc $e)) -> $t) (T1 $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))',
                  '!(compileadd k (: f2 (Implication (FoldAll (T1 $v) $v 0 (|-> ($acc $e) (+ $acc $e)) -> $t) (T2 $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))',
                  '!(compileadd k (: r (Implication (T2 $t) (P z 5)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'],
  q('k', '(T1 $x)'), ('refused', 'p7-c fold-on-fold cycle')),
 # P7 positive (review 1 finding 5): acyclic fold-on-fold is stratified and served; the chainer prints (T2 13) with this STV
 ('p7_pos_strat', ['!(compileadd k (: p1 (P a 1) (STV 1.0 1.0)))', '!(compileadd k (: p2 (P b 2) (STV 1.0 1.0)))',
                   '!(compileadd k (: f1 (Implication (FoldAll (P $n $v) $v 0 (|-> ($acc $e) (+ $acc $e)) -> $t) (T1 $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))',
                   '!(compileadd k (: f2 (Implication (FoldAll (T1 $v) $v 10 (|-> ($acc $e) (+ $acc $e)) -> $t) (T2 $t)) (CTV (STV 1.0 1.0) (STV 0.0 1.0))))'],
  q('k', '(T2 $x)'), ('tv', '1.0', '0.9998000399670116', '(T2 13)')),
]
def chainer(f):
    if not IMG: return ''
    d = os.path.join(IMG, 'tests'); g = os.path.join(d, 'p2bfb_' + os.path.basename(f)); open(g, 'w').write(open(f).read())
    try:
        r = subprocess.run(['./cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', 'tests/' + os.path.basename(g)],
                           cwd=IMG, capture_output=True, text=True, timeout=300, env=dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1'))
        m = re.findall(r'^is (.*?), should', r.stdout, re.M); return ' | '.join(m)[:300] if m else 'no answer (rc=%d)' % r.returncode
    finally: os.remove(g)
bad = 0
for nm, lines, qq, exp in CASES:
    f = os.path.join(WD, 'test_p2bfb_%s.metta' % nm); open(f, 'w').write('\n'.join([I] + lines + [qq]) + '\n')
    d = subprocess.run(['python3', EXP, f, f[:-6] + '.map'], capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED='0'), timeout=60)
    k = ''
    if d.returncode == 0:
        open(f[:-6] + '.dag', 'w').write(d.stdout); k = subprocess.run([KER, f[:-6] + '.dag'], capture_output=True, text=True, timeout=60).stdout
    stm = {}
    if os.path.exists(f[:-6] + '.map'):
        for l in open(f[:-6] + '.map'):
            p = l.split(' ', 1)
            if p[0].isdigit() and ' = ' in l: stm[p[0]] = l.rstrip('\n').rsplit(' = ', 1)[1]
    ql = [l for l in k.splitlines() if l.startswith('Q 0 ')]; rl = [l for l in d.stderr.splitlines() if l.startswith('REFUSED 0 ')]
    if exp[0] == 'tv':
        # expected = the chainer's printed STV (shortest repr); the kernel prints %.17g: compare the doubles
        ok = len(ql) == 1 and ql[0] != 'Q 0 none' and [float(x) for x in ql[0].split()[3:5]] == [float(x) for x in exp[1:3]] and stm.get(ql[0].split()[2]) == exp[3] and not rl
        got = ' '.join(ql) + ' atom=' + (stm.get(ql[0].split()[2], '?') if ql and ql[0] != 'Q 0 none' else '-')
    else:
        ok = ql == ['Q 0 none'] and len(rl) >= 1 and rl[0][len('REFUSED 0 '):].startswith(exp[1]); got = (' '.join(rl) or ' '.join(ql))[:110]
    bad += not ok
    print('%-17s %s  %s' % (nm, 'PASS' if ok else 'FAIL', got))
    if IMG: print('%-17s      chainer: %s' % ('', chainer(f)))
print('P5/P7 forced fallback + positives: %d/%d pass' % (len(CASES) - bad, len(CASES))); sys.exit(1 if bad else 0)
