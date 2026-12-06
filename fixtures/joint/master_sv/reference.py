#!/usr/bin/env python3
"""Independent exact-rational reference of master's event-graph (S, V).

Written from the definition (joint-subgraph design section 1/2, PeTTaChainer 33cca343
docs/metta/event_node_contract.md), not from master's code paths: it parses the
graph's MeTTa text itself, builds every world by plain enumeration (no folding,
no component split), and integrates the owners' Beta laws with exact Fractions.

Definition used
  law of a stored (s,c): c=1 point(s); c=0 Beta(1,1); else Beta(ns+1, n(1-s)+1), n = k c/(1-c), k=800.
  root with its own fact: local owner with that fact's law.
  root without a fact: population owner of the matching set-base-rate pattern (law of that STV), else
      population owner from the tally of the predicate's certain stored instances, Beta(pos+1, neg+1),
      else a local uniform Beta(1,1).
  conclusion of a CTV rule: a conditional bit; branch b's parameter is
      refined rule (refinement on, branch c<1): the rule's shared owner rule(name,b), law of the stated
          branch counts revised with the rule's certain labelled instances (n0 s0 + pos + 1, n0 (1-s0) + neg + 1);
      otherwise a local owner per application with the stated branch law.
  a fact on a conclusion: a Pearl factor m (holds) / 1-m, m = (ns+1)/(n+2), m = s at c=1; c=0 omitted.
  S = E[N]/E[Z]; V = min(S(1-S), (Q + max(S,1-S) sqrt(Var Z * Q))/E[Z]^2), Q = E[(N - S Z)^2]
  (contract "Posterior moments"); confidence as node_stv: n = s'(1-s')/V - 1, c = n/(n+k), s' clipped to [1e-6, 1-1e-6].
"""
import itertools, json, os, re, sys
from decimal import Decimal, getcontext
from fractions import Fraction as F

getcontext().prec = 80
K = F(800)


# ---------- s-expressions ----------
def parse(text):
    toks = re.findall(r'\(|\)|[^\s()]+', text)
    pos = 0

    def rec():
        nonlocal pos
        t = toks[pos]; pos += 1
        if t == '(':
            out = []
            while toks[pos] != ')':
                out.append(rec())
            pos += 1
            return out
        return t
    v = rec()
    assert pos == len(toks), text
    return v


def show(x):
    return x if isinstance(x, str) else '(' + ' '.join(show(y) for y in x) + ')'


def key(x):
    return show(x)


def is_var(t):
    return isinstance(t, str) and t.startswith('$')


def unify(p, t, b):
    if is_var(p):
        if p in b:
            return b if b[p] == t else None
        b = dict(b); b[p] = t
        return b
    if isinstance(p, str) or isinstance(t, str):
        return b if p == t else None
    if len(p) != len(t):
        return None
    for x, y in zip(p, t):
        b = unify(x, y, b)
        if b is None:
            return None
    return b


def subst(p, b):
    if is_var(p):
        return b[p]
    if isinstance(p, str):
        return p
    return [subst(x, b) for x in p]


CONN = ('And', 'Or', 'Not')


def atoms_of(f):
    if isinstance(f, list) and f and f[0] in CONN:
        out = []
        for c in f[1:]:
            out += atoms_of(c)
        return out
    return [f]


def holds(f, w):
    if isinstance(f, list) and f and f[0] in CONN:
        if f[0] == 'Not':
            return not holds(f[1], w)
        if f[0] == 'And':
            return all(holds(c, w) for c in f[1:])
        return any(holds(c, w) for c in f[1:])
    return w[key(f)]


# ---------- laws ----------
def stored_law(s, c):
    if c >= 1:
        return ('point', s)
    if c <= 0:
        return ('beta', F(1), F(1))
    n = K * c / (1 - c)
    return ('beta', n * s + 1, n * (1 - s) + 1)


def pearl(s, c):
    if c >= 1:
        return s
    n = K * c / (1 - c)
    return (n * s + 1) / (n + 2)


def stv(x):
    assert x[0] == 'STV', x
    return F(x[1]), F(x[2])


# ---------- model ----------
def load(path):
    g = dict(query=None, refine=False, base=[], facts={}, rules=[])
    for line in open(path):
        line = line.strip()
        if not line:
            continue
        if line.startswith(';@query '):
            g['query'] = parse(line[8:])
        elif line == ';@refine true':
            g['refine'] = True
        elif line.startswith(';'):
            continue
        elif line.startswith('!(set-base-rate'):
            e = parse(line[1:])
            g['base'].append((e[2], stv(e[3])))
        else:
            e = parse(line)
            assert e[0] == ':', line
            name, stmt, tv = e[1], e[2], e[3]
            if isinstance(stmt, list) and stmt[0] == 'Implication':
                assert tv[0] == 'CTV'
                g['rules'].append(dict(name=name, ante=stmt[1], concl=stmt[2], b1=stv(tv[1]), b0=stv(tv[2])))
            else:
                g['facts'].setdefault(key(stmt), []).append((stmt, stv(tv)))
    return g


def producers(g, atom):
    out = []
    for r in g['rules']:
        b = unify(r['concl'], atom, {})
        if b is not None:
            out.append((r, subst(r['ante'], b)))
    return out


def children(g, atom):
    """Conclusions of rules whose antecedent mentions atom, kept when they carry a fact."""
    out = []
    for r in g['rules']:
        for a in atoms_of(r['ante']):
            b = unify(a, atom, {})
            if b is None:
                continue
            try:
                c = subst(r['concl'], b)
            except KeyError:
                continue
            if key(c) in g['facts']:
                out.append(c)
    return out


def rule_tally(g, r):
    """Certain labelled instances of a rule: (pos1, neg1, pos0, neg0)."""
    cnt = [0, 0, 0, 0]
    names = {}
    for k_, lst in g['facts'].items():
        for stmt, (s, c) in lst:
            names[k_] = (stmt, s, c)
    for k_, (stmt, s, c) in names.items():
        b = unify(r['concl'], stmt, {})
        if b is None or c < 1:
            continue
        try:
            ante = subst(r['ante'], b)
        except KeyError:
            continue
        vals = {}
        ok = True
        for a in atoms_of(ante):
            f = names.get(key(a))
            if f is None or f[2] < 1:
                ok = False; break
            vals[key(a)] = f[1] == 1
        if not ok:
            continue
        branch = holds(ante, vals)
        y = s == 1
        cnt[(0 if branch else 2) + (0 if y else 1)] += 1
    return cnt


def population_law(g, atom):
    for pat, (s, c) in g['base']:
        if unify(pat, atom, {}) is not None:
            return ('population', key(pat)), stored_law(s, c)
    head, arity = atom[0], len(atom)
    pos = neg = 0
    for k_, lst in g['facts'].items():
        for stmt, (s, c) in lst:
            if isinstance(stmt, list) and stmt[0] == head and len(stmt) == arity and c >= 1 and stmt != atom:
                if s == 1:
                    pos += 1
                elif s == 0:
                    neg += 1
    if pos + neg:
        return ('population', f'({head} $x)'), ('beta', F(pos + 1), F(neg + 1))
    return ('local', key(atom)), ('beta', F(1), F(1))


def build(g):
    seen, order, todo = {}, [], list(atoms_of(g['query']))
    while todo:
        a = todo.pop(0)
        if key(a) in seen:
            continue
        seen[key(a)] = a; order.append(a)
        for r, ante in producers(g, a):
            todo += atoms_of(ante)
        todo += children(g, a)
    bits, owners, factors = [], {}, []
    for a in order:
        prods = producers(g, a)
        facts = g['facts'].get(key(a), [])
        if prods:
            assert len(prods) == 1, ('several producers', key(a))
            r, ante = prods[0]
            br = {}
            for b, (s, c) in ((1, r['b1']), (0, r['b0'])):
                refined = g['refine'] and c < 1 and any(is_var(t) for t in atoms_of(r['concl'])[0][1:])
                if refined:
                    p1, n1, p0, n0 = rule_tally(g, r)
                    pos, neg = (p1, n1) if b == 1 else (p0, n0)
                    nn = K * c / (1 - c)
                    law = ('beta', nn * s + pos + 1, nn * (1 - s) + neg + 1)
                    own = ('rule', r['name'], b)
                else:
                    law = stored_law(s, c)
                    own = ('branch', key(a), b)
                owners[own] = law
                br[b] = own
            bits.append(dict(atom=a, kind='cond', parent=ante, branch=br))
            for stmt, (s, c) in facts:
                if c > 0:
                    factors.append((a, pearl(s, c)))
        else:
            if facts:
                assert len(facts) == 1, ('several facts on a root', key(a))
                s, c = facts[0][1]
                own, law = ('local', key(a)), stored_law(s, c)
            else:
                own, law = population_law(g, a)
            owners[own] = law
            bits.append(dict(atom=a, kind='root', owner=own))
    return bits, owners, factors


# ---------- polynomial moments ----------
def rising(x, n):
    v = F(1)
    for i in range(n):
        v *= x + i
    return v


def mono_mul(m1, m2):
    d = dict(m1)
    for o, (t, f) in m2:
        t0, f0 = d.get(o, (0, 0))
        d[o] = (t0 + t, f0 + f)
    return tuple(sorted(d.items()))


def evaluate(path, law_override=None):
    """law_override: {owner: law} replaces derived laws (used only for the laws-from-master cross-check)."""
    g = load(path)
    bits, owners, factors = build(g)
    for o, l in (law_override or {}).items():
        assert o in owners, o
        owners[o] = l
    assert len(bits) <= 12, 'over master cap'
    oid = {o: i for i, o in enumerate(sorted(owners, key=repr))}
    laws = {oid[o]: l for o, l in owners.items()}
    Z, N = {}, {}
    for vals in itertools.product((0, 1), repeat=len(bits)):
        w = {key(b['atom']): bool(v) for b, v in zip(bits, vals)}
        coef, mono = F(1), {}
        for b, v in zip(bits, vals):
            o = b['owner'] if b['kind'] == 'root' else b['branch'][1 if holds(b['parent'], w) else 0]
            law = laws[oid[o]]
            if law[0] == 'point':
                coef *= law[1] if v else 1 - law[1]
            else:
                t, f = mono.get(oid[o], (0, 0))
                mono[oid[o]] = (t + v, f + 1 - v)
        for a, m in factors:
            coef *= m if w[key(a)] else 1 - m
        if coef == 0:
            continue
        mk = tuple(sorted(mono.items()))
        Z[mk] = Z.get(mk, 0) + coef
        if holds(g['query'], w):
            N[mk] = N.get(mk, 0) + coef
    memo = {}

    def emono(m):
        if m not in memo:
            v = F(1)
            for o, (t, f) in m:
                _, a, b = laws[o]
                v *= rising(a, t) * rising(b, f) / rising(a + b, t + f)
            memo[m] = v
        return memo[m]

    def E(A, B=None):
        if B is None:
            return sum((c * emono(m) for m, c in A.items()), F(0))
        return sum((ca * cb * emono(mono_mul(ma, mb)) for ma, ca in A.items() for mb, cb in B.items()), F(0))
    EZ, EN = E(Z), E(N)
    EN2, ENZ, EZ2 = E(N, N), E(N, Z), E(Z, Z)
    S = EN / EZ
    zvar = EZ2 - EZ * EZ
    Q = EN2 - 2 * S * ENZ + S * S * EZ2
    root = (Decimal(zvar.numerator) * Decimal(Q.numerator) / (Decimal(zvar.denominator) * Decimal(Q.denominator))).sqrt() \
        if zvar * Q > 0 else Decimal(0)
    b = max(S, 1 - S)
    bound = (Decimal(Q.numerator) / Decimal(Q.denominator) + Decimal(b.numerator) / Decimal(b.denominator) * root) \
        / (Decimal(EZ.numerator) / Decimal(EZ.denominator)) ** 2
    bern = S * (1 - S)
    Vd = min(Decimal(bern.numerator) / Decimal(bern.denominator), bound)
    kind = 'exact' if (zvar == 0 or Q == 0) else 'conservative'
    Sf, Vf = float(S), float(Vd)
    if Vf <= 0:
        conf = 1.0
    elif Vd >= Decimal(bern.numerator) / Decimal(bern.denominator):
        conf = 0.0
    else:
        sc = min(1 - 1e-6, max(1e-6, Sf))
        n = sc * (1 - sc) / Vf - 1
        conf = n / (n + float(K))
    shared = {repr(o): sum(1 for b in bits for oo in ([b['owner']] if b['kind'] == 'root' else list(b['branch'].values())) if oo == o)
              for o in owners}
    return dict(graph=os.path.basename(path), query=show(g['query']), bits=[key(b['atom']) for b in bits],
                owners={repr(o): [str(x) for x in l] for o, l in owners.items()}, owner_uses=shared,
                factors=[[key(a), str(m)] for a, m in factors],
                S=Sf, V=Vf, kind=kind, confidence=conf,
                S_exact=str(S), EN=str(EN), EZ=str(EZ), EN2=str(EN2), ENZ=str(ENZ), EZ2=str(EZ2),
                normalized=dict(S=str(S), EN2_EZ2=str(EN2 / EZ / EZ), ENZ_EZ2=str(ENZ / EZ / EZ), EZ2_EZ2=str(EZ2 / EZ / EZ)))


if __name__ == '__main__':
    print(json.dumps([evaluate(p) for p in sys.argv[1:]], indent=1))
