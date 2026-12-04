#!/usr/bin/env python3
"""sc-p1 v3: build PREFIX.replay.metta from PREFIX.replay.tmpl and the stdout of a capture run.
The capture run (PREFIX.capture.metta) prints each static compileadd's results as one line (cap J (r1 r2 ...)).
Replay definition J returns the same results: (= (pln-replay J) (superpose (r1 r2 ...))).
usage: mk_replay.py PREFIX CAPTURE_STDOUT [EXPANDED_OUT]   -> PREFIX.replay.metta, prints 'replay N defs'
EXPANDED_OUT: the capture stdout with every tagged line replaced by its elements, one per line (what the
plain program prints); run_gate.sh compares it with the real plain stdout."""
import sys, os
pref, capout = sys.argv[1:3]
def elems(lst):
    assert lst[0] == '(' and lst[-1] == ')', lst[:40]
    out = []; d = 0; st = None; i = 1; n = len(lst) - 1
    while i < n:
        c = lst[i]
        if c == '"':
            if d == 0 and st is None: st = i
            i += 1
            while lst[i] != '"': i += 2 if lst[i] == '\\' else 1
        elif c == '(':
            if d == 0 and st is None: st = i
            d += 1
        elif c == ')':
            d -= 1
            if d == 0: out.append(lst[st:i + 1]); st = None
        elif c == ' ':
            if d == 0 and st is not None: out.append(lst[st:i]); st = None
        elif d == 0 and st is None: st = i
        i += 1
    if st is not None: out.append(lst[st:n])
    return out
import re
def canon(e):
    # the printer numbers variables per printed atom, in order of first appearance; inside the collapsed list
    # the numbering runs on across elements, so renumber each element from $V0
    m = {}
    return re.sub(r'\$V\d+', lambda v: m.setdefault(v.group(0), '$V%d' % len(m)), e)
exp = []
defs = {}
for l in open(capout):
    l = l.rstrip('\n')
    if not l.startswith('(cap '): exp.append(l); continue
    rest = l[len('(cap '):-1]
    j, lst = rest.split(' ', 1)
    defs[int(j)] = lst; exp.extend(canon(e) for e in elems(lst))
t = open(pref + '.replay.tmpl').read()
need = t.count('!(pln-replay ')
assert sorted(defs) == list(range(need)), ('capture lines', len(defs), 'directives', need)
# replay data are plain atoms (pln-rep J (r1 r2 ...)), not one function definition per directive:
# 3957 definitions made the w3 replay file take 15.5 s to load, against 0.12 s without replay
mode = os.environ.get('REPLAY_MODE', 'atoms')
if mode == 'defs':
    body = '\n'.join('(= (pln-replay %d) (superpose %s))' % (j, defs[j]) for j in range(need))
else:
    body = '\n'.join(['(= (pln-replay $j) (let $l (collapse (match &self (pln-rep $j $x) $x)) (let $m (car-atom $l) (superpose $m))))']
                      + ['(pln-rep %d %s)' % (j, defs[j]) for j in range(need)])
open(pref + '.replay.metta', 'w').write(t.replace(';;REPLAY_DEFS', body, 1))
print('replay', need, 'defs')
if len(sys.argv) > 3: open(sys.argv[3], 'w').write(''.join(x + '\n' for x in exp))
