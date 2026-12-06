"""Enumeration oracle in floats: an independent sum over every world of the
unobserved variables.  Shared owners: each world's weight is c * prod_k
t_k^a_k (1-t_k)^b_k; worlds are grouped by exponent and integrated with Beta
moments (lgamma).  Returns marginals of the queries, pair probabilities and
log P(E)."""
import math
from fractions import Fraction


def _entry(x):
    """-> (coef, owner or None, which) ; which 0: t, 1: 1-t"""
    if isinstance(x, str):
        s = x.strip()
        if s.startswith("1-t"):
            return 1.0, int(s[3:]), 1
        if s.startswith("t"):
            return 1.0, int(s[1:]), 0
        return float(Fraction(s)), None, None
    return float(x), None, None


def _log_beta_moment(alpha, beta, a, b):
    lb = math.lgamma
    return (lb(alpha + a) + lb(beta + b) - lb(alpha + beta + a + b)) - (lb(alpha) + lb(beta) - lb(alpha + beta))


def solve(model):
    card = model["card"]
    ev = dict((v, x) for v, x in model.get("evidence", []))
    hidden = [v for v in range(len(card)) if v not in ev]
    owners = model.get("owners", [])
    no = len(owners)
    # per factor: entries, strides
    facs = []
    for f in model["factors"]:
        vs = f["vars"]
        strides, s = [0] * len(vs), 1
        for i in range(len(vs) - 1, -1, -1):
            strides[i] = s; s *= card[vs[i]]
        facs.append((vs, strides, [_entry(x) for x in f["table"]]))
    queries = list(model.get("queries", []))
    pairs = [tuple(p) for p in model.get("pairs", [])]
    # mixed-radix enumeration over hidden vars
    hc = [card[v] for v in hidden]
    total = 1
    for c in hc:
        total *= c
    groups = {}   # exponent key -> [Z, {q: [..]}, [pairs]]
    val = dict(ev)
    for w in range(total):
        x = w
        for i in range(len(hidden) - 1, -1, -1):
            val[hidden[i]] = x % hc[i]; x //= hc[i]
        wt = 1.0
        ex = [0] * (2 * no)
        for vs, st, ent in facs:
            idx = 0
            for v, s in zip(vs, st):
                idx += val[v] * s
            c, o, which = ent[idx]
            wt *= c
            if o is not None:
                ex[2 * o + which] += 1
            if wt == 0.0:
                break
        if wt == 0.0:
            continue
        key = tuple(ex)
        g = groups.get(key)
        if g is None:
            g = groups[key] = [0.0, dict((q, [0.0] * card[q]) for q in queries), [0.0] * len(pairs)]
        g[0] += wt
        for q in queries:
            g[1][q][val[q]] += wt
        for i, (a, va, b, vb) in enumerate(pairs):
            if val[a] == va and val[b] == vb:
                g[2][i] += wt
    Z = 0.0
    M = dict((q, [0.0] * card[q]) for q in queries)
    PP = [0.0] * len(pairs)
    for key, (z, mq, pp) in groups.items():
        lm = 0.0
        for k in range(no):
            al, be = owners[k]
            lm += _log_beta_moment(al, be, key[2 * k], key[2 * k + 1])
        mom = math.exp(lm)
        Z += mom * z
        for q in queries:
            for j in range(card[q]):
                M[q][j] += mom * mq[q][j]
        for i in range(len(pairs)):
            PP[i] += mom * pp[i]
    if not Z > 0.0:
        return {"impossible": True}
    return {"marg": dict((q, [m / Z for m in M[q]]) for q in queries),
            "pairs": [x / Z for x in PP], "logz": math.log(Z)}
