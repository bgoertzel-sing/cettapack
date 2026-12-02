#!/usr/bin/env python3
# w3_fold_consumers2.py STDOUT: adjacency attribution of base-rate fold outputs to consuming formulas.
# A fold-fire line is attributed to the cpu-fire lines immediately following it (until the next fold-fire or a
# non-trace line) whose argument list contains the fold's value text ('(STV s c)' or 'no-evidence'); slot = index of
# that value among the cpu-fire's top-level args.
import re, sys, collections
F = sys.argv[1]
def args(l):
    s = l[l.index('(', 1):].strip()            # '(FORMULA (a b c)))' -> take the arg list
    s = s[s.index('(', 1):] if s.startswith('(cpu-fire') else s
    i = l.index(' ', 10); body = l[i+1:].rstrip().rstrip(')')
    body = body[1:] if body.startswith('(') else body
    out, d, cur = [], 0, ''
    for ch in body:
        if ch == '(' : d += 1
        if ch == ')' : d -= 1
        if ch == ' ' and d == 0:
            if cur: out.append(cur); cur = ''
            continue
        cur += ch
    if cur: out.append(cur)
    return out
lines = open(F, errors='replace').read().split('\n')
att = collections.Counter(); kindv = collections.Counter(); orphan = []; nf = 0
for i, l in enumerate(lines):
    if not l.startswith('(fold-fire'): continue
    nf += 1
    m = re.search(r'\(STV [-0-9.e]+ [-0-9.e]+\)', l); v = m.group(0) if m else 'no-evidence'
    kindv['stv' if m else 'no-evidence'] += 1
    hit = False; j = i + 1
    while j < len(lines) and lines[j].startswith('(cpu-fire'):
        fn = lines[j].split()[1]; a = args(lines[j])
        for k, x in enumerate(a):
            if x == v: att[(fn, k, 'stv' if m else 'no-ev')] += 1; hit = True
        j += 1
    if not hit: orphan.append((i + 1, v, lines[j][:60] if j < len(lines) else 'EOF'))
print('fold-fire', nf, dict(kindv))
for (fn, k, t), n in sorted(att.items()): print('  %-24s arg#%d %-6s %d' % (fn, k, t, n))
print('folds with no adjacent consumer:', len(orphan))
for o in orphan[:6]: print('  L%d %s next: %s' % o)
