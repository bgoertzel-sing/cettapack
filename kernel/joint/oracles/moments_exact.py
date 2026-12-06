"""S3 oracle: master's moments E[N], E[Z], E[N^2], E[NZ], E[Z^2] of an owner
model, in exact rationals, by enumerating the worlds of one copy.

Each world's weight is a polynomial in the owners' rates (a coefficient and an
exponent vector (a_k, b_k): t_k^a_k (1 - t_k)^b_k).  Z(t) and N(t) = Z(t, q = 1)
are summed as polynomials; their products are integrated term by term with the
exact Beta moments E[t^a (1-t)^b] = (alpha)_a (beta)_b / (alpha+beta)_{a+b}.
No quadrature, no plan, no doubled model.  Owner laws: [alpha, beta] (numbers
or "p/q"), or ["point", s].  Imports nothing from the evaluator.
"""
import itertools
from fractions import Fraction


def _num(x):
    return Fraction(x) if isinstance(x, str) else Fraction(x).limit_denominator(10 ** 12) if isinstance(x, float) else Fraction(x)


def _rising(x, n):
    v = Fraction(1)
    for i in range(n):
        v *= x + i
    return v


def moment(law, a, b):
    if law[0] == "point":
        s = _num(law[1])
        return s ** a * (1 - s) ** b
    al, be = _num(law[0]), _num(law[1])
    return _rising(al, a) * _rising(be, b) / _rising(al + be, a + b)


def _entry(e, no):
    """(coefficient, owner or None, 'pos'|'neg')"""
    if isinstance(e, str) and e.startswith("1-t"):
        return Fraction(1), int(e[3:]), 1
    if isinstance(e, str) and e.startswith("t"):
        return Fraction(1), int(e[1:]), 0
    return _num(e), None, None


def polys(model, query):
    card = model["card"]
    owners = model.get("owners", [])
    no = len(owners)
    ev = dict((v, x) for v, x in model.get("evidence", []))
    hidden = [v for v in range(len(card)) if v not in ev]
    facs = []
    for f in model["factors"]:
        facs.append((f["vars"], [_entry(e, no) for e in f["table"]]))
    Z, N = {}, {}
    for vals in itertools.product(*[range(card[v]) for v in hidden]):
        x = dict(ev)
        x.update(zip(hidden, vals))
        c = Fraction(1)
        ex = [0] * (2 * no)
        for vs, ent in facs:
            i = 0
            for v in vs:
                i = i * card[v] + x[v]
            coef, k, side = ent[i]
            if k is None:
                c *= coef
                if c == 0:
                    break
            else:
                ex[2 * k + side] += 1
        if c == 0:
            continue
        ex = tuple(ex)
        Z[ex] = Z.get(ex, 0) + c
        if x[query] == 1:
            N[ex] = N.get(ex, 0) + c
    return Z, N, owners


def _E(p, owners):
    tot = Fraction(0)
    for ex, c in p.items():
        m = Fraction(1)
        for k, law in enumerate(owners):
            m *= moment(law, ex[2 * k], ex[2 * k + 1])
        tot += c * m
    return tot


def _mul(p, q):
    r = {}
    for e1, c1 in p.items():
        for e2, c2 in q.items():
            e = tuple(a + b for a, b in zip(e1, e2))
            r[e] = r.get(e, 0) + c1 * c2
    return r


def solve(model, query):
    Z, N, owners = polys(model, query)
    EZ = _E(Z, owners)
    if EZ == 0:
        return {"impossible": True}
    EN = _E(N, owners)
    return {"S": EN / EZ, "EN": EN, "EZ": EZ,
            "ENN": _E(_mul(N, N), owners), "ENZ": _E(_mul(N, Z), owners), "EZZ": _E(_mul(Z, Z), owners)}
