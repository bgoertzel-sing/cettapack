#!/usr/bin/env python3
"""sc-inc Do 3: seeded single-atom edit scripts per workload.
usage: edits.py gen WORKLOAD [N]        -> edits/WORKLOAD.json (fixed seed = sha256(WORKLOAD) -> int)
       edits.py apply WORKLOAD ID OUT   -> OUT = workload text with edit ID applied (byte-exact elsewhere)
Edit classes: tv (fact TV change, in place), fact_add (new fact, one leaf swapped, appended after the
KB's last static form), fact_rm (in place), rule_add (copy of a rule, new name + TV, appended),
rule_rm (in place), query_add (copy of a query with one constant swapped, appended at the end).
Spans are raw-text top-level forms, so an unedited form keeps its exact bytes."""
import sys, os, re, json, random, hashlib
from forms import sc, X, kind
H = os.path.dirname(os.path.abspath(__file__))
def spans(t):
    """top-level forms as (start, end) byte spans of the raw text, '!' included; comments/strings skipped"""
    out = []; i = 0; n = len(t); d = 0; st = None
    while i < n:
        c = t[i]
        if c == ';' and d == 0 or (c == ';' and d > 0):
            while i < n and t[i] != '\n': i += 1
            continue
        if c == '"':
            i += 1
            while i < n and t[i] != '"': i += 2 if t[i] == '\\' else 1
        elif c == '(':
            if d == 0: st = i - 1 if i > 0 and t[i - 1] == '!' else i
            d += 1
        elif c == ')':
            d -= 1
            if d == 0: out.append((st, i + 1))
        i += 1
    return out
def load(w):
    t = open(X + w + '.metta').read(); sp = spans(t)
    fs = [sc.parse(sc.tok(t[a:b].lstrip('!')))[0] for a, b in sp]
    return t, sp, fs
def leaves(x): return [x] if not isinstance(x, list) else [l for y in x for l in leaves(y)]
def args(x):
    """argument leaves (not functors): the leaves that are not the first element of a list"""
    return [] if not isinstance(x, list) else [y for y in x[1:] if not isinstance(y, list)] + [l for y in x for l in args(y)]
def isconst(l): return not l.startswith('$')
def slots(x, acc=None):
    """(functor, arg index) -> constant leaves seen there"""
    acc = {} if acc is None else acc
    if isinstance(x, list):
        for j, y in enumerate(x[1:], 1):
            if isinstance(y, list): slots(y, acc)
            elif isconst(y) and not isinstance(x[0], list): acc.setdefault((x[0], j), set()).add(y)
    return acc
def swap_leaf(rng, body, pool):
    """replace one argument constant of body by another constant seen in the same (functor, arg) slot of
    some fact (pool = slots of all facts); deterministic by rng. Returns None if no swappable slot."""
    cand = []
    def walk(x, path):
        if isinstance(x, list):
            for j, y in enumerate(x[1:], 1):
                if isinstance(y, list): walk(y, path + [j])
                elif isconst(y) and not isinstance(x[0], list):
                    alt = sorted(pool.get((x[0], j), set()) - {y})
                    if alt: cand.append((path + [j], y, alt))
    walk(body, [])
    if not cand: return None
    p, old, alt = rng.choice(cand); new = rng.choice(alt)
    def put(x, p):
        if not p: return new
        return [put(y, p[1:]) if i == p[0] else y for i, y in enumerate(x)]
    return put(body, p), old, new
def gen(w, N=21):
    t, sp, fs = load(w); ks = [kind(f) for f in fs]
    seed = int(hashlib.sha256(w.encode()).hexdigest()[:8], 16); rng = random.Random(seed)
    facts = [i for i, k in enumerate(ks) if k == 'fact']; rules = [i for i, k in enumerate(ks) if k == 'rule']
    qs = [i for i, k in enumerate(ks) if k == 'query']
    pool = {}
    for i in facts: slots(fs[i][2][2], pool)
    qpool = {k: set(v) for k, v in pool.items()}
    for i in qs:
        q = fs[i]
        while q[0] != 'query': q = q[1]
        slots(q[3], qpool)
    plain = [i for i in facts if '(: ' not in sc.S(fs[i][2][2])] or facts   # not reified (BenchPLNAtom) facts
    pool = {}
    for i in plain: slots(fs[i][2][2], pool)
    used = set(); allc = set().union(*pool.values()) if pool else set()
    gpool = {k: allc for k in pool}
    plan = ['tv'] * 5 + ['fact_add'] * 4 + ['fact_rm'] * 4 + ['rule_add'] * 3 + ['rule_rm'] * 3 + ['query_add'] * 2
    plan = (plan * ((N + len(plan) - 1) // len(plan)))[:N]
    last = {}
    for i, f in enumerate(fs):
        if f[0] == 'compileadd': last[f[1]] = i
    E = []
    for j, c in enumerate(plan):
        e = {'id': j, 'class': c}
        if c in ('tv', 'fact_rm') and facts or c == 'fact_add' and facts:
            i = rng.choice(facts); f = fs[i]; nm, body, tv = f[2][1], f[2][2], f[2][3]
            if c == 'tv':
                s, cf = round(rng.uniform(0.05, 0.95), 4), round(rng.uniform(0.1, 0.95), 4)
                e.update(op='replace', pos=i, new='!(compileadd %s (: %s %s (STV %r %r)))' % (f[1], sc.S(nm), sc.S(body), s, cf))
            elif c == 'fact_rm': e.update(op='delete', pos=i)
            else:
                r = None
                for t_ in range(100):   # first 50 tries: same (functor, arg) slot; then any constant of the KB
                    i = rng.choice(plain); f = fs[i]; nm, body, tv = f[2][1], f[2][2], f[2][3]
                    r = swap_leaf(rng, body, pool if t_ < 50 else gpool)
                    if r and sc.S(r[0]) not in used and not any(g[0] == 'compileadd' and g[2][2] == r[0] for g in fs if len(g) > 2 and isinstance(g[2], list) and len(g[2]) > 2): used.add(sc.S(r[0])); break
                    r = None
                if r is None: e.update(op='none', why='no novel swap'); E.append(e); continue
                nb, o, n2 = r
                e.update(op='insert_after', pos=last[f[1]], swapped=[o, n2],
                         new='!(compileadd %s (: inc_fact_%d %s %s))' % (f[1], j, sc.S(nb), sc.S(tv)))
        elif c in ('rule_add', 'rule_rm') and rules:
            i = rng.choice(rules); f = fs[i]
            if c == 'rule_rm': e.update(op='delete', pos=i)
            else:
                tv = f[2][3]; tv2 = sc.S(tv)
                m = re.search(r'STV ([0-9.e-]+) ([0-9.e-]+)', tv2)
                if m: tv2 = tv2[:m.start()] + 'STV %r %r' % (round(rng.uniform(0.3, 0.95), 4), round(rng.uniform(0.3, 0.9), 4)) + tv2[m.end():]
                e.update(op='insert_after', pos=last[f[1]], new='!(compileadd %s (: inc_rule_%d %s %s))' % (f[1], j, sc.S(f[2][2]), tv2))
        elif c == 'query_add' and qs:
            r = None
            for _ in range(50):
                i = rng.choice(qs); q = fs[i]
                while q[0] != 'query': q = q[1]
                r = swap_leaf(rng, q[3], qpool)
                if r: break
            if r is None: e.update(op='none', why='no swappable query constant'); E.append(e); continue
            nb, o, n2 = r
            e.update(op='insert_after', pos=len(fs) - 1, swapped=[o, n2], new='!(collapse (query %s %s %s))' % (q[1], q[2], sc.S(nb)))
        else: e.update(op='none', why='no form of that kind')
        E.append(e)
    os.makedirs(os.path.join(H, 'edits'), exist_ok=True)
    json.dump({'workload': w, 'seed': seed, 'n_forms': len(fs), 'sha256': hashlib.sha256(t.encode()).hexdigest(), 'edits': E},
              open(os.path.join(H, 'edits', w + '.json'), 'w'), indent=1)
    return E
def apply(w, eid, out=None):
    t, sp, fs = load(w); ed = json.load(open(os.path.join(H, 'edits', w + '.json')))
    assert ed['sha256'] == hashlib.sha256(t.encode()).hexdigest(), 'workload changed since edit list'
    e = ed['edits'][eid]; a, b = sp[e['pos']] if e['op'] != 'none' else (0, 0)
    if e['op'] == 'replace': r = t[:a] + e['new'] + t[b:]
    elif e['op'] == 'delete': r = t[:a] + ';; sc-inc deleted form\n' + t[b:]
    elif e['op'] == 'insert_after': r = t[:b] + '\n' + e['new'] + t[b:]
    else: r = t
    if out: open(out, 'w').write(r)
    return r, e
if __name__ == '__main__':
    if sys.argv[1] == 'gen':
        E = gen(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 21)
        print(sys.argv[2], len(E), 'edits', sum(e['op'] != 'none' for e in E), 'applicable')
    else: apply(sys.argv[2], int(sys.argv[3]), sys.argv[4])
