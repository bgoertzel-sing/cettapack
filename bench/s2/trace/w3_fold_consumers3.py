#!/usr/bin/env python3
# w3_fold_consumers3.py STDOUT: attribute each cpu-fire arg equal to an earlier fold-fire value text ('(STV s c)' or
# 'no-evidence') to the MOST RECENT such fold-fire. Reports (formula, arg slot) counts and folds never consumed.
import re, sys, collections
F = sys.argv[1]
def args(l):
    body = l[l.index(' ', 10) + 1:].rstrip().rstrip(')')
    body = body[1:] if body.startswith('(') else body
    out, d, cur = [], 0, ''
    for ch in body:
        if ch == '(': d += 1
        if ch == ')': d -= 1
        if ch == ' ' and d == 0:
            if cur: out.append(cur); cur = ''
            continue
        cur += ch
    if cur: out.append(cur)
    return out
recent = {}; folds = []; used = collections.Counter(); att = collections.Counter()
for i, l in enumerate(open(F, errors='replace'), 1):
    if l.startswith('(fold-fire'):
        m = re.search(r'\(STV [-0-9.e]+ [-0-9.e]+\)', l); v = m.group(0) if m else 'no-evidence'
        folds.append((i, v)); recent[v] = len(folds) - 1
    elif l.startswith('(cpu-fire'):
        fn = l.split()[1]
        for k, x in enumerate(args(l)):
            if x in recent:
                fi = recent[x]; used[fi] += 1
                att[(fn, k, 'no-ev' if x == 'no-evidence' else 'stv')] += 1
print('fold-fire', len(folds), 'consumed', len(used), 'never consumed', len(folds) - len(used))
for (fn, k, t), n in sorted(att.items()): print('  %-24s arg#%d %-6s %d' % (fn, k, t, n))
un = [folds[n] for n in range(len(folds)) if n not in used]
for u in un[:10]: print('  unconsumed L%d %s' % u)
