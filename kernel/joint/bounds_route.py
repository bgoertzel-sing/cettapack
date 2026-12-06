"""S5/S6 adapter route to the S4 no-completion tier (kernel/joint_bounds).

Two cases have no completion to apply, so the joint tier answers them with
an interval (Bounded) from the S4 primitives instead of a point:

  unknown dependence  two or more root atoms whose only information is a stated
                      marginal (a fact (STV m 1), 0 < m < 1, and no labelled
                      population counts), joined by deterministic structure
                      only (certain links, And/Or/Not).  The joint of the roots
                      is unknown, so P(q | E) ranges over every joint with those
                      marginals: a linear-fractional program over the 2^k root
                      worlds (jb_lp), re-checked in exact rationals
                      (recheck.certify: the C basis, else an exact simplex).
  unknown branch      a rule branch stated with confidence 0 in a CTV
                      ((STV s 0)): its rate is free in [0, 1].  P(q | E) is
                      multilinear-fractional in the free rates, so its extremes
                      are at the box vertices (jb_vertex, <= 10 free branches,
                      each used once per world; exact complements passed, per
                      the S4 review).

The point of the Bounded answer is the joint tier's own C1-C5 answer (the
independence point, or the branch's uniform-law mean); it lies inside the
interval, and is clamped against float rounding.  A non-OK status from either
primitive is a DECLINE (route-tagged), per the S4 review.  Components outside
both cases are not touched.  Limits: at most MAX_VARS component variables are
enumerated; a bigger component, a free branch used twice in one component, a
shared owner, or a stated marginal mixed with stochastic structure keeps the
point answer (counted in Kernel.n["bounds_skipped"]).
"""
import os
import sys
from fractions import Fraction as F

MAX_VARS = 16
MAX_FREE = 10
MAX_VERTEX_VARS = 14     # 2^14 worlds enumerated in Python
_jb = None


def _prims():
    global _jb
    if _jb is None:
        d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "joint_bounds")
        if d not in sys.path:
            sys.path.insert(0, d)
        import jb  # noqa: E402
        import recheck  # noqa: E402
        _jb = (jb, recheck)
    return _jb


def trigger(kernel, factors):
    """Structural test at compile time: could this component need S4?"""
    roots_with_fact = set()
    soft_vars = {f[0][0] for f in factors if f[2] == "soft"}
    for f in factors:
        if f[2] == "root" and f[0][0] in soft_vars:
            roots_with_fact.add(f[0][0])
        if f[2] == "cpt" and kernel.rule_by_name[f[3]].free:
            return True
    return len(roots_with_fact) >= 2


def answer(kernel, comp, qv, point, byvar, softvals, case):
    """comp: {"vars": [orig var ids], "factors": [factor tuples]}.  byvar: orig
    var -> observed value; softvals: soft desc -> (m, exact marginal or None).
    Returns None (keep the point), ("bounded", point, lo, hi, route) or
    ("decline", tag, detail)."""
    vs, fs = comp["vars"], comp["factors"]
    if len(vs) > MAX_VARS:
        kernel.n["bounds_skipped"] += 1
        return None
    loc = {v: i for i, v in enumerate(vs)}
    owners = {}
    for f in fs:
        if f[4] is not None and kernel._shareable(f[4]):
            owners[f[4]] = owners.get(f[4], 0) + 1
    if any(n > 1 for n in owners.values()):
        kernel.n["bounds_skipped"] += 1
        return None
    # stated marginals on roots with no labelled counts
    soft_on = {}
    for f in fs:
        if f[2] == "soft":
            soft_on.setdefault(f[0][0], []).append(f)
    prem = []
    for f in fs:
        if f[2] == "root" and f[0][0] in soft_on and len(soft_on[f[0][0]]) == 1:
            m, exact = softvals.get(soft_on[f[0][0]][0][3], (None, None))
            n1, n0 = kernel.root_law(f[3], case)
            if exact is not None and n1 + n0 == 2.0:
                prem.append((f[0][0], exact, f, soft_on[f[0][0]][0]))
    free = []
    for f in fs:
        if f[2] == "cpt":
            for b in sorted(kernel.rule_by_name[f[3]].free):
                free.append((f, b))
    if len(prem) >= 2 and not free:
        return _credal(kernel, vs, fs, loc, qv, prem, point, byvar)
    if free and len(prem) < 2:
        return _vertex(kernel, vs, fs, loc, qv, free, point, byvar, softvals, case)
    if free or len(prem) >= 2:
        kernel.n["bounds_skipped"] += 1
    return None


def _val(f, x, softvals, kernel, case):
    """Known factor value at local assignment bits x (list of 0/1 by scope)."""
    kind = f[2]
    if kind == "root":
        r = kernel.root_rate(f[3], case)
        return r if x[0] else 1.0 - r
    if kind == "soft":
        m = softvals[f[3]][0]
        return m if x[0] else 1.0 - m
    tab = f[1]
    i = 0
    for b in x:
        i = 2 * i + b
    return tab[i]


def _credal(kernel, vs, fs, loc, qv, prem, point, byvar):
    jb, recheck = _prims()
    k = len(prem)
    pvars = [p[0] for p in prem]
    pset = set(pvars)
    skip = {id(p[2]) for p in prem} | {id(p[3]) for p in prem}
    rest = [f for f in fs if id(f) not in skip]
    if any(f[2] in ("root", "soft") for f in rest):          # other stochastic inputs: not this case
        kernel.n["bounds_skipped"] += 1
        return None
    # every other variable is the output (last in scope) of a deterministic
    # factor: propagate each premise world forward
    out = {}
    for f in rest:
        o = f[0][-1]
        if o in pset or o in out:
            kernel.n["bounds_skipped"] += 1
            return None
        out[o] = f
    if set(out) | pset != set(vs):
        kernel.n["bounds_skipped"] += 1
        return None
    W = 1 << k
    qmask = emask = 0
    for w in range(W):
        val = {pvars[i]: (w >> i) & 1 for i in range(k)}
        todo = list(rest)
        while todo:
            nxt = []
            for f in todo:
                ins = f[0][:-1]
                if any(v not in val for v in ins):
                    nxt.append(f); continue
                i = 0
                for v in ins:
                    i = 2 * i + val[v]
                t0, t1 = f[1][2 * i], f[1][2 * i + 1]
                if (t0, t1) == (0.0, 1.0):
                    val[f[0][-1]] = 1
                elif (t0, t1) == (1.0, 0.0):
                    val[f[0][-1]] = 0
                else:
                    kernel.n["bounds_skipped"] += 1
                    return None                               # stochastic (or zero) entry: not this case
            if len(nxt) == len(todo):
                kernel.n["bounds_skipped"] += 1
                return None                                   # not a forward structure
            todo = nxt
        if all(val[v] == x for v, x in byvar.items() if v in loc):
            emask |= 1 << w
            if val[qv]:
                qmask |= 1 << w
    full = (1 << W) - 1
    cons = [(sum(1 << w for w in range(W) if (w >> i) & 1), full, prem[i][1], prem[i][1]) for i in range(k)]
    st, lay, res = jb.lp(W, cons, emask, [qmask])
    if st != 0 or res[0]["status"] != 0:
        return ("decline", "bounds-lp", "jb_lp status %d/%d" % (st, res[0]["status"]))
    got = recheck.certify(W, cons, emask, qmask, lay, res[0])
    if got is None:
        return ("decline", "bounds-lp", "infeasible (exact)")
    L, U, how = got
    lo, hi = recheck.down(L), recheck.up(U)
    kernel.n["bounds_lp"] += 1
    if "fallback" in how:
        kernel.n["bounds_lp_fallback"] += 1
    return ("bounded", min(max(point, lo), hi), lo, hi, "S4-lp")


def _vertex(kernel, vs, fs, loc, qv, free, point, byvar, softvals, case):
    jb, _ = _prims()
    if len(vs) > MAX_VERTEX_VARS:
        kernel.n["bounds_skipped"] += 1
        return None
    keys = [(f[3], b) for f, b in free]
    if len(set(keys)) != len(keys) or len({id(f) for f, _ in free}) != len({f[3] for f, _ in free}):
        kernel.n["bounds_skipped"] += 1                     # a free branch used twice: not multilinear
        return None
    if len(keys) > MAX_FREE:
        return ("decline", "bounds-vertex", "%d free branches > %d" % (len(keys), MAX_FREE))
    K = len(keys)
    kidx = {(id(f), b): i for i, (f, b) in enumerate(free)}
    freef = {id(f) for f, _ in free}
    n = len(vs)
    c, code, em, qm = [], [], [], []
    for w in range(1 << n):
        val = {v: (w >> i) & 1 for i, v in enumerate(vs)}
        p = 1.0
        row = [0] * K                                   # jb_vertex code: 0 absent, 1 t_k, 2 1 - t_k
        for f in fs:
            x = [val[v] for v in f[0]]
            if id(f) in freef:
                a, y = x
                i = kidx.get((id(f), a))
                if i is not None:
                    row[i] = 1 if y else 2
                    continue
            p *= _val(f, x, softvals, kernel, case)
            if p == 0.0:
                break
        c.append(p); code.append(row)
        em.append(1 if all(val[v] == x for v, x in byvar.items() if v in loc) else 0)
        qm.append(val[qv])
    st, res = jb.vertex(K, [0.0] * K, [1.0] * K, c, code, em, [qm], qlo=[1.0] * K, qhi=[0.0] * K)
    r = res[0]
    if st != 0 or r["status"] != 0:
        return ("decline", "bounds-vertex", "jb_vertex status %d/%d" % (st, r["status"]))
    kernel.n["bounds_vertex"] += 1
    lo, hi = r["lo"], r["hi"]
    return ("bounded", min(max(point, lo), hi), lo, hi, "S4-vertex")
