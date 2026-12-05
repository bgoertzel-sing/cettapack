#!/usr/bin/env python3
"""sc-p1 Do 4 fixture: partial-stream fallback on a multi-answer chainer query.
No query in the 13 S2 workloads has more than one answer, so the fixture uses the smokes KB with an
open query (Inheritance $x (IntSet smokes)), which has several. The native stream is a fixture input, taken literally from the plain run's
answer lines (PLAIN.ans). It must not be computed in-process by a first chainer call: the chainer is stateful
within a process (a second identical query returned different proofs/TVs for Edward and Frank), which would
make the fallback's stream differ from plain for reasons unrelated to the rule.
  plain   : chainer only, every answer emitted (reference)
  native  : native stream = the full chainer stream, no guard failure (route native)
  partial0: guard fails at answer 1 (nothing delivered) -> full chainer stream
  partialK: answers 1..K delivered natively, guard fails at answer K+1 -> chainer remainder only (K = 1, N-1)
  refuse  : a delivered answer the chainer does not produce first -> refused, nothing patched over
Usage: gen_stream.py SMOKES.metta OUTDIR [PLAIN.ans]   (without PLAIN.ans only the plain arm is written)"""
import sys, os
src, out = sys.argv[1:3]
ans = [l.strip()[len('(answer '):-1] for l in open(sys.argv[3])] if len(sys.argv) > 3 else None
HERE = os.path.dirname(os.path.abspath(__file__))
lines = open(src).read().split('\n')
q = next(i for i, l in enumerate(lines) if l.startswith('!(test (query') or l.startswith('!(query'))
head = '\n'.join(lines[:q])
defs = open(os.path.join(HERE, 'pln_stream.metta')).read()
extra = """(= (pln-chainer-answers $steps $kb $stmt) (collapse (query $steps $kb (: $prf $stmt $tv0))))
(= (pln-guard $a) (if (== $a guard-fail) False True))"""
S = '500 smokesKb (Inheritance $x (IntSet smokes))'
C = '(pln-chainer-answers %s)' % S
arms = {'plain': '!(pln-plain-query %s)' % S}
if ans:
    L = lambda xs: '(' + ' '.join(xs) + ')'
    n = len(ans)
    arms['native'] = '!(pln-stream-query %s %s)' % (S, L(ans))
    arms['partial0'] = '!(pln-stream-query %s (guard-fail))' % S
    for k in sorted({1, n - 1}):
        arms['partial%d' % k] = '!(pln-stream-query %s %s)' % (S, L(ans[:k] + ['guard-fail']))
    arms['refuse'] = '!(pln-stream-query %s ((: bogus (Inheritance Nobody (IntSet smokes)) (STV 1.0 0.9)) guard-fail))' % S
for a, call in arms.items():
    open(os.path.join(out, 'fx_stream_%s.metta' % a), 'w').write('\n'.join([head, defs, extra, call]) + '\n')
print(' '.join(arms))
