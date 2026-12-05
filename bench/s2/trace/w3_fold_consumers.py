#!/usr/bin/env python3
# w3_fold_consumers.py STDOUT: which formulas consume the base-rate fold outputs (S1 trace v4/v5 stdout:
# '(fold-fire (KIND KB) (STV s c))' and '(cpu-fire FORMULA (args...))'). Match = exact text of 'STV s c' in a LATER cpu-fire.
import re, sys, collections
F = sys.argv[1]
stv = re.compile(r'STV ([-0-9.e]+) ([-0-9.e]+)')
folds = []            # (line, kind, value)
last = {}             # value -> list of fold indices
cons = collections.Counter(); slot = collections.Counter(); used = set(); nfire = 0
for i, l in enumerate(open(F, errors='replace'), 1):
    if l.startswith('(fold-fire'):
        k = l.split()[1].lstrip('(')
        v = stv.findall(l)
        if v:
            folds.append((i, k, v[-1])); last.setdefault(v[-1], []).append(len(folds) - 1)
        else:
            folds.append((i, k, None))
    elif l.startswith('(cpu-fire'):
        nfire += 1; fn = l.split()[1]
        for j, v in enumerate(stv.findall(l)):
            if v in last:
                cons[fn] += 1; slot[(fn, j)] += 1
                for fi in last[v]: used.add(fi)
kinds = collections.Counter(k for _, k, _ in folds)
print('fold-fire lines', len(folds), dict(kinds), 'no-value', sum(1 for f in folds if f[2] is None))
print('distinct fold values', len(last), 'cpu-fire lines', nfire)
print('consuming arg occurrences by formula:', dict(cons))
for (fn, j), n in sorted(slot.items()): print('  %-24s STV-arg#%d %d' % (fn, j, n))
un = [f for n, f in enumerate(folds) if n not in used and f[2] is not None]
print('folds whose value never appears in a cpu-fire:', len(un))
for f in un[:8]: print('  L%d %s %s' % f)
