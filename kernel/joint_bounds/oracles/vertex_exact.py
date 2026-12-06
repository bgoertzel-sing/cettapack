"""Rational oracle for unknown branches. Reads the network spec directly (not
the world table jb_vertex receives) and enumerates, in Fractions, every
vertex of the branch box and every joint assignment.

Spec: {"n": vars, "nodes": [{"parents": [i, ...], "cpt": [entry per parent
configuration, configuration index = sum parent_bit << position]}], with an
entry ["f", num, den] (P(node = 1 | config), fixed) or ["b", k] (free branch
k), "branches": [[[lo_num, lo_den], [hi_num, hi_den]], ...],
"evidence": {var: 0/1}, "queries": [{var: 0/1, ...}, ...]}.
"""
import random
from fractions import Fraction as F
from itertools import product


def _point(spec, theta):
    """(N_q for each query, D) at branch values theta, exactly."""
    n, nodes = spec["n"], spec["nodes"]
    ev = {int(k): v for k, v in spec["evidence"].items()}
    qs = [{int(k): v for k, v in q.items()} for q in spec["queries"]]
    N, D = [F(0)] * len(qs), F(0)
    for x in product((0, 1), repeat=n):
        if any(x[i] != v for i, v in ev.items()):
            continue
        p = F(1)
        for i, node in enumerate(nodes):
            cfg = sum(x[pa] << j for j, pa in enumerate(node["parents"]))
            e = node["cpt"][cfg]
            t = F(e[1], e[2]) if e[0] == "f" else theta[e[1]]
            p *= t if x[i] else 1 - t
            if p == 0:
                break
        if p == 0:
            continue
        D += p
        for k, q in enumerate(qs):
            if all(x[i] == v for i, v in q.items()):
                N[k] += p
    return N, D


def bounds(spec, interior=3, seed=0):
    """{"status", "exact": [[L, U] per query], "arg": vertices, "interior_ok"}.
    Vertices where D = 0 are left out (no distribution there gives the
    evidence mass); status 'evidence-zero' if that is every vertex."""
    br = [(F(*lo), F(*hi)) for lo, hi in spec["branches"]]
    K = len(br)
    nq = len(spec["queries"])
    lo, hi = [None] * nq, [None] * nq
    alo, ahi = [None] * nq, [None] * nq
    zero = False
    for v in range(1 << K):
        theta = [br[k][(v >> k) & 1] for k in range(K)]
        N, D = _point(spec, theta)
        if D == 0:  # no distribution here gives the evidence mass: not part of the answer
            zero = True
            continue
        for q in range(nq):
            r = N[q] / D
            if lo[q] is None or r < lo[q]:
                lo[q], alo[q] = r, v
            if hi[q] is None or r > hi[q]:
                hi[q], ahi[q] = r, v
    if lo[0] is None:  # D = 0 at every vertex
        return {"status": "evidence-zero"}
    rng = random.Random(seed)
    ok = True
    for _ in range(interior):  # vertices suffice: interior points lie inside
        theta = [a + (b - a) * F(rng.randint(1, 99), 100) for a, b in br]
        N, D = _point(spec, theta)
        if D == 0:
            continue
        ok &= all(lo[q] <= N[q] / D <= hi[q] for q in range(nq))
    return {"status": "ok", "exact": [[lo[q], hi[q]] for q in range(nq)], "arg": [[alo[q], ahi[q]] for q in range(nq)],
            "interior_ok": ok, "zero_vertices": zero}
