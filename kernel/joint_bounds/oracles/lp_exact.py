"""Rational oracle for unknown dependence. Independent of jb.c and recheck.py:
its own LP statement (inequality form, no shared row layout), its own exact
two-phase simplex, and every answer carries a primal and a dual certificate
that check_certificate() verifies in exact arithmetic (weak duality makes
the pair a proof of optimality, whatever produced it).

Case: worlds W; constraints [(event, cond, lo, hi)] with Fraction lo/hi and
int masks; evidence mask; query mask. Answer: the sharp [L, U] of P(q | e)
over all distributions p on the W worlds with P(e) > 0 meeting every
constraint, or None when there is none.

LP (Charnes-Cooper, y = p / P(e)):  min c.y  s.t.  E.y = 1 (evidence),
G.y >= 0 (each constraint as two homogeneous inequalities, lo and hi), y >= 0.
Dual:  max u  s.t.  u*E + v.G <= c (componentwise), v >= 0.
"""
from fractions import Fraction as F


def _bits(mask, W):
    return [(mask >> w) & 1 for w in range(W)]


def statement(W, constraints, evidence, query):
    """(c, E, G): objective, evidence row, inequality rows (each >= 0)."""
    e = _bits(evidence, W)
    c = [F(a * b) for a, b in zip(_bits(query, W), e)]
    G = []
    for event, cond, lo, hi in constraints:
        cb = _bits(cond, W)
        eb = [a * b for a, b in zip(_bits(event, W), cb)]
        G.append([F(x) - lo * y for x, y in zip(eb, cb)])   # P(ev & cond) - lo P(cond) >= 0
        G.append([hi * y - F(x) for x, y in zip(eb, cb)])   # hi P(cond) - P(ev & cond) >= 0
    return c, [F(x) for x in e], G


def check_certificate(W, constraints, evidence, query, sense, cert):
    """True iff cert = (value, y, u, v) proves value = min (sense=+1) or
    max (sense=-1) of P(q|e). Exact."""
    value, y, u, v = cert
    c, E, G = statement(W, constraints, evidence, query)
    c = [sense * x for x in c]
    if any(x < 0 for x in y) or any(x < 0 for x in v):
        return False
    if sum(a * b for a, b in zip(E, y)) != 1:
        return False
    if any(sum(a * b for a, b in zip(g, y)) < 0 for g in G):
        return False
    for w in range(W):  # dual feasibility
        if u * E[w] + sum(vi * g[w] for vi, g in zip(v, G)) > c[w]:
            return False
    primal = sum(a * b for a, b in zip(c, y))
    return primal == u and sense * primal == value


def _simplex(A, b, c):
    """min c.x, A x = b, x >= 0, b >= 0, exact. Bland's rule throughout.
    Returns (x, basis, dual) or None if infeasible."""
    m, n = len(A), len(A[0])
    T = [list(A[i]) + [F(1) if k == i else F(0) for k in range(m)] + [b[i]] for i in range(m)]
    basis = [n + i for i in range(m)]

    def run(obj, ncol):
        z = list(obj) + [F(0)] * (n + m + 1 - len(obj))
        for i, bi in enumerate(basis):
            if z[bi] != 0:
                f = z[bi]
                z = [zk - f * tk for zk, tk in zip(z, T[i])]
        while True:
            j = next((k for k in range(ncol) if z[k] < 0), None)
            if j is None:
                return z
            best = None
            for i in range(m):
                if T[i][j] > 0:
                    r = T[i][-1] / T[i][j]
                    if best is None or r < best[0] or (r == best[0] and basis[i] < basis[best[1]]):
                        best = (r, i)
            if best is None:
                raise ArithmeticError("unbounded")
            i = best[1]
            p = T[i][j]
            T[i] = [t / p for t in T[i]]
            for k in range(m):
                if k != i and T[k][j] != 0:
                    f = T[k][j]
                    T[k] = [a - f * bb for a, bb in zip(T[k], T[i])]
            f = z[j]
            z = [a - f * bb for a, bb in zip(z, T[i])]
            basis[i] = j

    z = run([F(0)] * n + [F(1)] * m, n + m)
    if z[-1] != 0:  # -(sum of artificials)
        return None
    for i in range(m):  # drive out zero artificials
        if basis[i] >= n:
            j = next((k for k in range(n) if T[i][k] != 0), None)
            if j is not None:
                p = T[i][j]
                T[i] = [t / p for t in T[i]]
                for k in range(m):
                    if k != i and T[k][j] != 0:
                        f = T[k][j]
                        T[k] = [a - f * bb for a, bb in zip(T[k], T[i])]
                basis[i] = j
    keep = [i for i in range(m) if basis[i] < n]
    T[:] = [T[i] for i in keep]
    basis[:] = [basis[i] for i in keep]
    m = len(T)
    z = run(list(c), n)
    x = [F(0)] * n
    for i, bi in enumerate(basis):
        x[bi] = T[i][-1]
    # duals: reduced costs of the artificial columns give -dual; kept rows only
    dual_kept = [-z[n + i] for i in keep]
    return x, dual_kept, keep


def solve(W, constraints, evidence, query, sense):
    """Optimum of sense*P(q|e) (sense +1: min, -1: max) with its certificate,
    or None if infeasible."""
    c, E, G = statement(W, constraints, evidence, query)
    c = [sense * x for x in c]
    k = len(G)
    A = [E + [F(0)] * k] + [g + [F(-1) if j == i else F(0) for j in range(k)] for i, g in enumerate(G)]
    b = [F(1)] + [F(0)] * k
    out = _simplex(A, b, c + [F(0)] * k)
    if out is None:
        return None
    x, dual_kept, keep = out
    dual = [F(0)] * (k + 1)
    for d, i in zip(dual_kept, keep):
        dual[i] = d
    y = x[:W]
    value = sense * sum(a * b for a, b in zip(c, y))
    cert = (value, y, dual[0], dual[1:])
    return cert


def sharp(W, constraints, evidence, query):
    """(L, U, certificates) exact, or None if infeasible. Raises if a
    certificate fails to verify."""
    lo = solve(W, constraints, evidence, query, +1)
    if lo is None:
        return None
    hi = solve(W, constraints, evidence, query, -1)
    for sense, cert in ((+1, lo), (-1, hi)):
        if not check_certificate(W, constraints, evidence, query, sense, cert):
            raise AssertionError("oracle certificate failed")
    return lo[0], hi[0], (lo, hi)
