#!/usr/bin/env python3
"""p2g item 3 (t-2026-12-07-cettapack-sc-p2g-edit-fixes): rule-generated covered edits.

Rule. For program W, the candidates are the single deletions of a fact or rule form (a top-level !(compileadd KB (: ...))
form; kind by bench/sc-inc/forms.kind), in the order of a seeded shuffle, seed = int(sha256("p2g:" + W)[:8], 16). Version k
of the lineage is the original text with k forms deleted (each deleted form replaced by the line ';; sc-inc deleted form',
as bench/sc-inc/edits.py apply does; every other byte unchanged). p2g_chain.sh walks the candidates in order and takes the
next one that (a) fe_check (bench/sc-fe, used through its interface) calls covered against version k-1's lineage record, and
(b) keeps the program working: its plain run exits 0 (a failing !(test ..) exits 1). Rejected candidates are logged with the
reason; a candidate that is covered but breaks the program goes to the broken-program set (measured separately).
Only deletions: under P2F's default guard (P2F_GUARD=deletes) any other covered edit (TV change, added fact/rule/query)
takes P2E's cold path, so its P2G arm would be P2E's path itself.
usage: p2g_editgen.py list W ORIG          -> one line per candidate in rule order: "<form index> <kind>"
       p2g_editgen.py make ORIG OUT I,J,..  -> OUT = ORIG with those form indices deleted ('-' = none)"""
import sys, os, hashlib, random
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', '..', 'sc-inc'))
from edits import spans
from forms import sc, kind
def forms(t):
    sp = spans(t); return sp, [sc.parse(sc.tok(t[a:b].lstrip('!')))[0] for a, b in sp]
if sys.argv[1] == 'list':
    w, orig = sys.argv[2:4]; t = open(orig).read(); sp, fs = forms(t)
    C = [(i, kind(f)) for i, f in enumerate(fs) if isinstance(f, list) and kind(f) in ('fact', 'rule')]
    random.Random(int(hashlib.sha256(('p2g:' + w).encode()).hexdigest()[:8], 16)).shuffle(C)
    for i, k in C: print(i, k)
else:
    orig, out, ds = sys.argv[2:5]; t = open(orig).read(); sp = spans(t)
    D = set() if ds == '-' else {int(x) for x in ds.split(',')}
    r = []; last = 0
    for i, (a, b) in enumerate(sp):
        if i in D: r.append(t[last:a]); r.append(';; sc-inc deleted form\n'); last = b
    r.append(t[last:]); open(out, 'w').write(''.join(r))
