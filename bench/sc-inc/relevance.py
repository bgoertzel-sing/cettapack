#!/usr/bin/env python3
"""sc-inc option (b), dag level: predicted invalidation by functor-level backward relevance, checked against the
measured segment changes (depmap.py). For query q on KB k at file position p:
  R(q) = closure of {head functor of q's pattern} under: a rule of k (any version, base or edited) with its
         conclusion head or a premise head in R adds all its heads (both directions: inversion runs rules backwards).
  An edit of a form at position e invalidates q iff the form is in KB k, e < p for a bare (query ...) form (export_kb3
  snapshots kb@qN there; test/collapse queries read the whole file's KB) and: fact/TV: head(body) in R(q) or head == 'Inheritance'
  and R(q) uses base rates (any set-base-rate/prior form or Inheritance in R: fold_br reads all Inheritance facts);
  rule: any of its heads in R(q). Non-compileadd directives (set-base-rate, priors) invalidate every query of k.
  query add: only the new query's segment (new).
Sound iff every measured changed segment is predicted (stale = changed but not predicted).
usage: relevance.py [--naive] WORKLOAD..   -> out/relevance[_naive].jsonl + table
--naive = the rule as first written (conclusion direction only, query connectives not flattened): it misses
changed segments (stale) on machine_failure_inversion, which is the failure this check exists to catch."""
import sys, os, json
from edits import load, H
from forms import sc, kind
def head(x): return x[0] if isinstance(x, list) and x and not isinstance(x[0], list) else (x if isinstance(x, str) else None)
def prem_heads(a):
    if isinstance(a, list) and a and a[0] in ('And', 'Or', 'Not'): return set().union(*[prem_heads(y) for y in a[1:]]) if len(a) > 1 else set()
    if isinstance(a, list) and a and a[0] in ('Exists', 'KnownExistential', 'ExistentialResidual', 'ExistentialClaim'): return prem_heads(a[-1])   # binders: the body's heads
    return {head(a)}
def rules_of(fs, kb): return [f[2] for f in fs if f[0] == 'compileadd' and f[1] == kb and kind(f) == 'rule']
def closure(start, rules):
    R = set(start); ch = True
    while ch:
        ch = False
        for r in rules:
            imp = r[2]; con = imp[2]; con = con[2] if isinstance(con, list) and con[0] == 'Exists' else con
            hs = prem_heads(imp[1]) | (prem_heads(con) if not NAIVE else {head(con)})   # an Exists conclusion's body is flattened too
            if (hs & R) if not NAIVE else (head(con) in R):    # both directions: inversion (V/W nodes) runs a rule from its conclusion back to a premise
                n = hs - R
                if n: R |= n; ch = True
    return R
def queries(fs):
    Q = []
    for p, f in enumerate(fs):
        if sc.is_query(f):
            q = f
            while q[0] != 'query': q = q[1]
            pat = q[3][2]
            # export_kb3 snapshots the KB only for a bare top-level (query ...) form (key kb@qN); (test ...) and
            # (collapse (query ...)) read the whole KB of the file, whatever the position
            Q.append((p if f[0] == 'query' else 10 ** 9, q[2], pat))
    return Q
def predict(w, e, fs, efs):
    Q = queries(fs); pred = []
    for qi, (p, kb, pat) in enumerate(Q):
        hs = ({head(pat)} if NAIVE else prem_heads(pat)) if head(pat) != 'Implication' else prem_heads(pat[1]) | prem_heads(pat[2])   # connectives flattened
        rules = rules_of(fs, kb) + rules_of(efs, kb)
        R = closure(hs, rules)
        if e['op'] == 'none': continue
        if e['class'] == 'query_add': continue
        pos = e['pos']; f = fs[pos]
        if f[0] != 'compileadd' and e['op'] != 'insert_after': pred.append(qi); continue
        if e['op'] == 'insert_after' and pos >= p: continue     # inserted after the query's snapshot point
        if e['op'] != 'insert_after' and pos > p: continue
        g = sc.parse(sc.tok(e['new'].lstrip('!')))[0] if e['op'] == 'insert_after' else f
        if g[1] != kb: continue
        br = any(x[0] in ('set-base-rate', 'set-concept-prior-confidence') and x[1] == kb for x in fs) or 'Inheritance' in R
        if kind(g) == 'rule':
            imp = g[2][2]; con = imp[2]; con = con[2] if isinstance(con, list) and con[0] == 'Exists' else con
            if ((prem_heads(imp[1]) | prem_heads(con)) & R) if not NAIVE else (head(con) in R): pred.append(qi)
        else:
            h = head(g[2][2])
            if h in R or (h == 'Inheritance' and br): pred.append(qi)
    if e['class'] == 'query_add': pred.append(len(Q))
    return pred
NAIVE = '--naive' in sys.argv   # the first, wrong rule: conclusion direction only, query connectives not flattened
if __name__ == '__main__':
    out = open(os.path.join(H, 'out', 'relevance%s.jsonl' % ('_naive' if NAIVE else '')), 'w')
    for w in [a for a in sys.argv[1:] if a != '--naive']:
        t, sp, fs = load(w)
        ed = json.load(open(os.path.join(H, 'edits', w + '.json')))['edits']
        dm = {r['id']: r for r in map(json.loads, open(os.path.join(H, 'out', 'depmap_%s.jsonl' % w)))}
        tot = dict(edits=0, stale=0, actual=0, predicted=0, nq=len(queries(fs)))
        for e in ed:
            if e['op'] == 'none' or e['id'] not in dm: continue
            pr = set(predict(w, e, fs, fs)); ac = set(dm[e['id']]['changed'])
            st = sorted(ac - pr); tot['edits'] += 1; tot['stale'] += bool(st); tot['actual'] += len(ac); tot['predicted'] += len(pr)
            out.write(json.dumps(dict(workload=w, id=e['id'], cls=e['class'], actual=sorted(ac), predicted=sorted(pr), stale=st)) + '\n')
        print(w, json.dumps(tot))
