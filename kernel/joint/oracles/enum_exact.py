"""Exact E[N]/E[Z] oracle: depth-first sum over worlds in exact integers.

Each factor table is scaled to integers by its own common denominator, so a
world's weight is an integer times a constant that cancels in every ratio.
Owner entries t_k / 1-t_k are tracked as exponents; worlds are grouped by
exponent vector and integrated with exact Beta moments
  E[t^a (1-t)^b] = prod_{i<a}(alpha+i) prod_{j<b}(beta+j) / prod_{l<a+b}(alpha+beta+l)
(integer alpha, beta).  The answer S = E[N]/E[Z] is a Fraction.  With no
owners this is the exact posterior.  Returns Fractions; log P(E) as float.
"""
import math
from fractions import Fraction


def _parse(x):
    if isinstance(x, str):
        s = x.strip()
        if s.startswith("1-t"):
            return Fraction(1), int(s[3:]), 1
        if s.startswith("t"):
            return Fraction(1), int(s[1:]), 0
        return Fraction(s), None, None
    return Fraction(x), None, None


def beta_moment(alpha, beta, a, b):
    num = 1
    for i in range(a):
        num *= alpha + i
    for j in range(b):
        num *= beta + j
    den = 1
    for l in range(a + b):
        den *= alpha + beta + l
    return Fraction(num, den)


def solve(model):
    card = model["card"]
    ev = dict((v, x) for v, x in model.get("evidence", []))
    hidden = [v for v in range(len(card)) if v not in ev]
    pos = dict((v, i) for i, v in enumerate(hidden))
    owners = model.get("owners", [])
    no = len(owners)
    logden = 0.0
    # factors -> integer tables; each factor is applied at the depth where its
    # last hidden variable is assigned (depth 0 = before any assignment)
    at_depth = [[] for _ in range(len(hidden) + 1)]
    for f in model["factors"]:
        vs = f["vars"]
        ent = [_parse(x) for x in f["table"]]
        D = 1
        for c, _, _ in ent:
            D = D * c.denominator // math.gcd(D, c.denominator)
        logden += math.log(D)
        ient = [(int(c * D), o, w) for c, o, w in ent]
        strides, s = [0] * len(vs), 1
        for i in range(len(vs) - 1, -1, -1):
            strides[i] = s; s *= card[vs[i]]
        d = max([pos[v] + 1 for v in vs if v in pos] or [0])
        at_depth[d].append((vs, strides, ient))
    queries = list(model.get("queries", []))
    pairs = [tuple(p) for p in model.get("pairs", [])]
    groups = {}
    val = dict(ev)
    n = len(hidden)

    def apply(d, wt, ex):
        for vs, st, ient in at_depth[d]:
            idx = 0
            for v, s in zip(vs, st):
                idx += val[v] * s
            c, o, w = ient[idx]
            if c == 0:
                return 0, ex
            wt *= c
            if o is not None:
                ex = ex[:2 * o + w] + (ex[2 * o + w] + 1,) + ex[2 * o + w + 1:]
        return wt, ex

    def rec(d, wt, ex):
        if d == n:
            g = groups.get(ex)
            if g is None:
                g = groups[ex] = [0, dict((q, [0] * card[q]) for q in queries), [0] * len(pairs)]
            g[0] += wt
            for q in queries:
                g[1][q][val[q]] += wt
            for i, (a, va, b, vb) in enumerate(pairs):
                if val[a] == va and val[b] == vb:
                    g[2][i] += wt
            return
        v = hidden[d]
        for x in range(card[v]):
            val[v] = x
            w2, e2 = apply(d + 1, wt, ex)
            if w2:
                rec(d + 1, w2, e2)

    w0, e0 = apply(0, 1, (0,) * (2 * no))
    if w0:
        rec(0, w0, e0)
    Z = Fraction(0)
    M = dict((q, [Fraction(0)] * card[q]) for q in queries)
    PP = [Fraction(0)] * len(pairs)
    for ex, (z, mq, pp) in groups.items():
        mom = Fraction(1)
        for k in range(no):
            mom *= beta_moment(owners[k][0], owners[k][1], ex[2 * k], ex[2 * k + 1])
        Z += mom * z
        for q in queries:
            for j in range(card[q]):
                M[q][j] += mom * mq[q][j]
        for i in range(len(pairs)):
            PP[i] += mom * pp[i]
    if Z == 0:
        return {"impossible": True}
    lz = math.log(Z.numerator) - math.log(Z.denominator) - logden
    return {"marg": dict((q, [m / Z for m in M[q]]) for q in queries),
            "pairs": [x / Z for x in PP], "logz": lz}
