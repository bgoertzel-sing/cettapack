#!/usr/bin/env python3
"""sc-fe-v3 Do 2: P2C/P2D lines for the fast path. The fast replay is built from cap lines only; main's P2C/P2D
(capq, capqc, capw, capw-end) come from a whole-file capture, which the fast path never runs. A query with no
such lines goes to the chainer (mk_replay FALLBACK: correct, only slower). This module decides which base capture
lines may be carried over to the edited program:
  carry ALL base P2C/P2D lines iff the edit reaches no query (no changed form's head functor is in any R(q) from
  the base fesig Q lines; fe_pq_check's rule), adds or removes no query form, and the edited program's
  openq/closedq/writeq tables (qx, rq, kind, statement) equal the base's. Otherwise carry none.
Per-query carry for edits that reach some queries is left out: a routed query's writer effects (capw) change the
state later queries see, and on the v2 table no covered edit reaches only some queries (17 none, 76 all).
The background gate (fe_verify) filters the full capture to the same carried set before its byte compare."""
import os, re, json
from collections import Counter
import fe_rebuild as rb
# head(): copied from fe_pq_check.py (that file is a script that runs on import)
def toks(s): return re.findall(r'\(|\)|"(?:\\.|[^"])*"|[^\s()]+', s)
def parse(ts, i=0):
    if ts[i] != '(': return ts[i], i + 1
    out = []; i += 1
    while ts[i] != ')': x, i = parse(ts, i); out.append(x)
    return out, i + 1
def head(f):
    try: x, _ = parse(toks(f.lstrip('!')))
    except (IndexError, RecursionError): return None
    if not (isinstance(x, list) and x and x[0] == 'compileadd' and len(x) > 2 and isinstance(x[2], list) and len(x[2]) > 2): return None
    b = x[2][2]; out = set()
    if isinstance(b, list) and b and b[0] == 'Implication' and len(b) > 2: b = b[2]
    def walk(a):   # as fe_check.c prem_heads: And/Or/Not recurse, Exists-family conclusions unwrap to their body
        if isinstance(a, list) and a and a[0] in ('And', 'Or', 'Not'): [walk(k) for k in a[1:]]
        elif isinstance(a, list) and a and a[0] in ('Exists', 'KnownExistential', 'ExistentialResidual', 'ExistentialClaim') and len(a) > 1: walk(a[-1])
        elif isinstance(a, list) and a and isinstance(a[0], str): out.add(a[0])
        elif isinstance(a, str): out.add(a)
    walk(b); return out
P2C_TAGS = ('(capq ', '(capqc ', '(capw ', '(capw-end ')
def p2c_lines(capout): return [l.rstrip('\n') for l in open(capout) if l.startswith(P2C_TAGS)]
def tables(pref):
    out = {}
    for s in ('openq', 'closedq', 'writeq'):
        p = pref + '.%s.json' % s
        out[s] = [(q.get('qx', q.get('wx')), q.get('rq'), q.get('nk'), q.get('stmt')) for q in json.load(open(p))] if os.path.exists(p) else []
    return out
def decide(base_prog, prog, fesig, base_pref, pref):
    """-> (carry: bool, why: str)"""
    bf, ef = Counter(rb.forms(base_prog)), Counter(rb.forms(prog))
    ch = list((bf - ef).elements()) + list((ef - bf).elements())
    if not ch: return True, 'program unchanged'
    if any('(query ' in f for f in ch): return False, 'edit adds or removes a query form'
    hs = [head(f) for f in ch]
    if any(h is None or not h for h in hs): return False, 'changed form without a compileadd head'
    hs = set().union(*hs)
    Q = [set(x.split()[6:]) for x in open(fesig) if x.startswith('Q ')]
    hit = [k for k, R in enumerate(Q) if hs & R]
    if hit: return False, 'edit reaches %d/%d queries (heads %s)' % (len(hit), len(Q), ','.join(sorted(hs)))
    if tables(base_pref) != tables(pref): return False, 'query tables differ from the base'
    return True, 'edit reaches 0/%d queries (heads %s)' % (len(Q), ','.join(sorted(hs)))
