#!/usr/bin/env python3
"""w4cmp2.py ROUTE_STDOUT KERNEL_REF: last STV of every answer line ('((:' or '(:') of the routed run, in order, compared as IEEE doubles (print formats differ: 0.0159...62 vs 0.0159...619), vs the
S1 kernel answers (evidence/s1-2026-12-01/kernel/w4.kernel.out 'Q ...' lines; 20/20 bit-exact vs the chainer
in 3 S1 rounds). Prints 'W4CMP n_route n_ref bit_exact'."""
import re, sys
P = r'\(STV ([-0-9.eE]+) ([-0-9.eE]+)\)'
L = open(sys.argv[1], errors='replace').read().split('\n')
a = [re.findall(P, l)[-1] for l in L if l.lstrip('(').startswith(':') and re.findall(P, l)]
k = [re.findall(P, l)[-1] for l in open(sys.argv[2]) if l.startswith('Q ') and 'STV' in l]
print('W4CMP route=%d ref=%d bit_exact=%d' % (len(a), len(k), sum(tuple(map(float, x)) == tuple(map(float, y)) for x, y in zip(a, k))))
