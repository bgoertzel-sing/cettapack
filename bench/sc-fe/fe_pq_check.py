#!/usr/bin/env python3
"""sc-fe-followups Do 3: the per-query gate's precondition, checked on data. For each covered edit: which queries can
it reach in the base's functor-level relevance map (fesig.txt Q lines: R(q))? An edit reaches q if the head functor
of a removed or added form (conclusion of an Implication, else the atom) is in R(q). A per-query gate would re-run
only reached queries and keep the base answers for the others. Precondition: on every edit, the whole-file gate's
answers for the unreached queries equal the base answers. Checked where the output maps to queries:
  edits that reach NO query -> the gate run's whole printed output (non-cap lines) must equal the base capture's;
  w4 (one collapse line per query) -> line j of the output must equal the base line j for every unreached query j.
usage: fe_pq_check.py VERDICTS.tsv RECDIR BASECAP_DIR [GATE.jsonl KEEPDIR ...]   -> one line per covered edit + totals"""
import sys, os, re, json
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'sc-inc'))
from edits import spans
import edits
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
def outlines(p): return [l for l in open(p, errors='replace') if not l.startswith('(cap')]
vd, rec, bcd = sys.argv[1:4]; gates = {}
for gp, kd in zip(sys.argv[4::2], sys.argv[5::2]):
    for j in map(json.loads, open(gp)): gates[(j['workload'], j['id'])] = (j, kd)
tot = dict(edits=0, none=0, some=0, all=0, checked=0, held=0, broke=0)
for l in open(vd):
    r = l.rstrip('\n').split('\t'); w, i = r[0], int(r[1])
    if r[4] != 'covered': continue
    Q = [(int(q[1]), set(q[6:])) for q in (x.split() for x in open(os.path.join(rec, w, 'fesig.txt')) if x.startswith('Q '))]
    b = open(os.path.join(rec, w, 'base.metta')).read(); bs = spans(b); a0, a1 = map(int, r[7][1:-1].split(','))
    src = '/tmp/_pq.metta' if False else os.path.join(edits.X, 'sci_fpq_%s_e%d.src.metta' % (w, i)); edits.apply(w, i, src)
    e = open(src).read(); os.remove(src); es = spans(e); n = int(r[8]); pre = sum(1 for _ in bs[:a0])
    fs = [b[x:y] for x, y in bs[a0:a1]] + [e[x:y] for x, y in es[pre:pre + n]]
    hs = set().union(*[h for h in map(head, fs) if h]); qs = [k for k, (_, R) in enumerate(Q) if hs & R or not hs]
    newq = any('(query ' in f for f in fs)
    kind = 'none' if not qs and not newq else ('all' if len(qs) == len(Q) else 'some'); tot['edits'] += 1; tot[kind] += 1
    msg = ''
    if (w, i) in gates:
        g, kd = gates[(w, i)]; cp = os.path.join(kd, '%s_e%d.capout' % (w, i)); bc = os.path.join(bcd, w + '.capture.out')
        if os.path.exists(cp) and os.path.exists(bc):
            go, bo = outlines(cp), outlines(bc)
            if kind == 'none': ok = go == bo
            elif w == 's1_w4' and not newq: ok = all(go[k] == bo[k] for k in range(len(Q)) if k not in qs) if len(go) == len(bo) == len(Q) else None
            else: ok = None
            if ok is not None: tot['checked'] += 1; tot['held' if ok else 'broke'] += 1; msg = 'precondition %s' % ('held' if ok else 'BROKEN')
    print('%s e%d heads=%s reaches %d/%d queries%s %s' % (w, i, ','.join(sorted(hs)) or '-', len(qs), len(Q), ' +new query' if newq else '', msg), flush=True)
print('TOTAL', json.dumps(tot))
