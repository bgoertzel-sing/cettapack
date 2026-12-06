"""Exact re-check of jb_lp's optimal bases, with an exact fallback.

jb_lp (C, doubles) returns, per query and end, the basis it stopped at and the
row layout it used. Here the same standard-form LP is rebuilt from the exact
(Fraction) data, the basis is solved exactly, and it is accepted only if it
is primal feasible (x_B >= 0, redundant rows satisfied) and dual feasible
(every reduced cost >= 0). The answer is then the exact optimum c_B x_B. If
either check fails, the end is solved by an exact simplex here instead (a
"fallback"). Answers are returned as Fractions and as outward-rounded floats.
Independent of oracles/ (which states the LP differently and certifies its
own answers by duality).
"""
import math
from fractions import Fraction as F


def standard_form(W, constraints, evidence, layout):
    """A, b exactly as jb_lp builds them (rows per layout, y columns then
    surplus columns), or None if the layout does not fit the exact data."""
    rows, b, ns = [], [], layout["ncols"]
    need = {}
    for i, (_, _, lo, hi) in enumerate(constraints):
        need[i] = {1} if lo == hi else ({2} if lo > 0 else set()) | ({3} if hi < 1 else set())
    have = {}
    s = W
    for r, (ci, kind) in enumerate(zip(layout["row_con"], layout["row_kind"])):
        row = [F(0)] * ns
        if kind == 0:
            for w in range(W):
                row[w] = F((evidence >> w) & 1)
            b.append(F(1))
        else:
            have.setdefault(ci, set()).add(kind)
            event, cond, lo, hi = constraints[ci]
            for w in range(W):
                cw = (cond >> w) & 1
                e = (event >> w) & 1 & cw
                row[w] = hi * cw - e if kind == 3 else e - lo * cw
            if kind != 1:
                row[s] = F(-1)
                s += 1
            b.append(F(0))
        rows.append(row)
    if s != ns or any(need[i] != have.get(i, set()) for i in need):
        return None
    return rows, b


def _solve(M, rhs):
    """Exact Gauss-Jordan; None if singular."""
    n = len(M)
    A = [list(r) + [x] for r, x in zip(M, rhs)]
    for col in range(n):
        p = next((i for i in range(col, n) if A[i][col] != 0), None)
        if p is None:
            return None
        A[col], A[p] = A[p], A[col]
        pv = A[col][col]
        A[col] = [x / pv for x in A[col]]
        for i in range(n):
            if i != col and A[i][col] != 0:
                f = A[i][col]
                A[i] = [x - f * y for x, y in zip(A[i], A[col])]
    return [A[i][n] for i in range(n)]


def check_basis(A, b, c, basis):
    """Exact optimum c_B x_B if `basis` (column per row, -1 = redundant row)
    is primal and dual feasible for min c.x, Ax = b, x >= 0; else None."""
    kept = [i for i, j in enumerate(basis) if j >= 0]
    cols = [basis[i] for i in kept]
    if len(set(cols)) != len(cols) or any(j >= len(c) for j in cols):
        return None
    B = [[A[i][j] for j in cols] for i in kept]
    xB = _solve(B, [b[i] for i in kept])
    if xB is None or any(x < 0 for x in xB):
        return None
    x = [F(0)] * len(c)
    for j, v in zip(cols, xB):
        x[j] = v
    for i in range(len(A)):  # redundant rows must hold too
        if i not in kept and sum(a * v for a, v in zip(A[i], x)) != b[i]:
            return None
    Bt = [[B[r][k] for r in range(len(kept))] for k in range(len(kept))]
    u = _solve(Bt, [c[j] for j in cols])
    if u is None:
        return None
    for j in range(len(c)):
        if c[j] - sum(ui * A[i][j] for ui, i in zip(u, kept)) < 0:
            return None
    return sum(c[j] * v for j, v in zip(cols, xB))


def exact_min(A, b, c):
    """Exact two-phase simplex (Bland). Optimum of min c.x, or None if infeasible."""
    m, n = len(A), len(c)
    T = [list(A[i]) + [F(int(k == i)) for k in range(m)] + [b[i]] for i in range(m)]
    basis = list(range(n, n + m))

    def pivot(i, j):
        p = T[i][j]
        T[i] = [t / p for t in T[i]]
        for k in range(m):
            if k != i and T[k][j] != 0:
                f = T[k][j]
                T[k] = [x - f * y for x, y in zip(T[k], T[i])]
        basis[i] = j

    def run(obj, ncol):
        while True:
            z = list(obj) + [F(0)] * (n + m + 1 - len(obj))
            for i, bi in enumerate(basis):
                if bi >= 0 and z[bi] != 0:
                    f = z[bi]
                    z = [x - f * y for x, y in zip(z, T[i])]
            j = next((k for k in range(ncol) if z[k] < 0), None)
            if j is None:
                return -z[-1]
            cand = [(T[i][-1] / T[i][j], basis[i], i) for i in range(m) if basis[i] >= 0 and T[i][j] > 0]
            pivot(min(cand)[2], j)

    if run([F(0)] * n + [F(1)] * m, n + m) != 0:
        return None
    for i in range(m):
        if basis[i] >= n:
            j = next((k for k in range(n) if T[i][k] != 0), None)
            if j is None:
                basis[i] = -1
            else:
                pivot(i, j)
    return run(list(c), n)


def down(q):
    x = float(q)
    return math.nextafter(x, -math.inf) if F(x) > q else x


def up(q):
    x = float(q)
    return math.nextafter(x, math.inf) if F(x) < q else x


def exact_layout(W, constraints):
    """jb_lp's row layout, decided on the exact data."""
    con, kind, ns = [-1], [0], W
    for i, (_, _, lo, hi) in enumerate(constraints):
        ks = [1] if lo == hi else ([2] if lo > 0 else []) + ([3] if hi < 1 else [])
        for k in ks:
            con.append(i); kind.append(k); ns += k != 1
    return {"nrows": len(con), "ncols": ns, "row_con": con, "row_kind": kind}


def certify(W, constraints, evidence, query, layout, result):
    """Exact (L, U) for one jb_lp query result, plus how each end was got:
    'basis' (C basis verified) or 'fallback'. None if the exact LP is infeasible."""
    sf = standard_form(W, constraints, evidence, layout)
    qe = query & evidence
    usable = sf is not None
    if not usable:  # the float layout does not fit the exact data: own layout, no basis
        layout = exact_layout(W, constraints)
        sf = standard_form(W, constraints, evidence, layout)
    A, b = sf
    c = [F((qe >> k) & 1) if k < W else F(0) for k in range(layout["ncols"])]
    how = []
    ends = []
    for sense, key in ((1, "basis_lo"), (-1, "basis_hi")):
        cs = [sense * x for x in c]
        v = check_basis(A, b, cs, result[key]) if usable and result["status"] == 0 else None
        if v is None:
            v = exact_min(A, b, cs)
            how.append("fallback")
            if v is None:
                return None
        else:
            how.append("basis")
        ends.append(sense * v)
    return ends[0], ends[1], how
