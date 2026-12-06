import random, sys
r = random.Random(7); M = 200000
def w(name, lines, q):
    open('.b/syn/%s.dag' % name, 'w').write('N %d\n%s\nQ 0 1 %d\n' % (len(lines), '\n'.join(lines), q))
S = [0.3, 0.6, 0.7, 1/3, 0.25]
for op in 'IJNR':
    L = ['L 0 0.6 1', 'L 1 0.7 1']
    for i in range(2, M):
        if op in 'IJ': L.append('%s %d 2 %d %d' % (op, i, i - 1, i % 2))
        elif op == 'N': L.append('N %d %d %r 1 %r 1' % (i, i - 1, r.choice(S), r.choice(S)))
        else: L.append('R %d 2 %d %d' % (i, i - 1, i % 2))
    w('chain_' + op, L, M - 1)
L = ['L 0 0.6 1', 'L 1 0.7 1']
for i in range(2, M):
    L.append(('I %d 2 %d %d' % (i, i - 1, i % 2)) if i % 2 == 0 else ('R %d 1 %d' % (i, i - 1)))
w('mixed_IR', L, M - 1)
