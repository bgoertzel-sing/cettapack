"""Seeded random cases. Seeds 1-300: unknown dependence (LP); 301-500:
unknown branches (vertex). Deterministic in the seed."""
import random
from fractions import Fraction as F

DENS = (2, 3, 4, 5, 8, 10, 20)


def _frac(rng, edge=0.05):
    d = rng.choice(DENS)
    if rng.random() < edge:
        return F(rng.choice((0, d)), d)
    return F(rng.randint(1, d - 1), d)


def lp_case(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 6)
    W = 1 << n
    full = (1 << W) - 1
    atoms = [sum(1 << w for w in range(W) if (w >> i) & 1) for i in range(n)]
    names = [f"P{i}" for i in range(n)]
    for r in range(rng.randint(1, 4)):
        op = rng.choice(("and", "or", "and", "or", "not"))
        a, b = rng.randrange(len(atoms)), rng.randrange(len(atoms))
        m = {"and": atoms[a] & atoms[b], "or": atoms[a] | atoms[b], "not": full & ~atoms[a]}[op]
        atoms.append(m)
        names.append(f"({op} {names[a]} {names[b]})" if op != "not" else f"(not {names[a]})")
    sub = rng.choice(("marginal", "marginal", "interval", "conditional"))
    cons = []
    joint = None
    if sub == "conditional" and rng.random() < 0.8:  # constraints read off a random joint: feasible
        weights = [rng.randint(0, 9) for _ in range(W)]
        weights[rng.randrange(W)] += 1
        tot = sum(weights)
        joint = lambda m: F(sum(x for w, x in enumerate(weights) if (m >> w) & 1), tot)  # noqa: E731
    for i in range(n):
        if joint is not None:
            m = joint(atoms[i])
            cons.append((atoms[i], full, m, m))
            continue
        if sub == "interval" and rng.random() < 0.5:
            a, b = sorted((_frac(rng), _frac(rng)))
            cons.append((atoms[i], full, a, b))
        else:
            m = _frac(rng)
            cons.append((atoms[i], full, m, m))
    if sub == "conditional":
        for _ in range(rng.randint(1, 3)):
            e, c = rng.randrange(len(atoms)), rng.randrange(len(atoms))
            a, b = sorted((_frac(rng), _frac(rng)))
            if joint is not None and joint(atoms[c]) > 0:
                v = joint(atoms[e] & atoms[c]) / joint(atoms[c])
                d = rng.choice((5, 10, 20))
                a = F(max(0, int(v * d) - rng.randint(0, 2)), d)
                b = min(F(1), F(-int(-v * d) + rng.randint(0, 2), d))
                if rng.random() < 0.2:
                    a = b = v
            elif rng.random() < 0.3:
                b = a
            cons.append((atoms[e], atoms[c], a, b))
    q = rng.randrange(n, len(atoms)) if rng.random() < 0.7 else rng.randrange(len(atoms))
    ev = full if rng.random() < 0.5 else atoms[rng.randrange(len(atoms))]
    return {"id": f"lp-{seed}", "kind": "lp", "sub": sub, "worlds": W,
            "constraints": [[e, c, [a.numerator, a.denominator], [b.numerator, b.denominator]] for e, c, a, b in cons],
            "evidence": ev, "queries": [atoms[q]], "names": {"query": names[q]}}


def vertex_case(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 7)
    nodes = []
    slots = []
    for i in range(n):
        k = rng.randint(0, min(2, i))
        parents = rng.sample(range(i), k)
        cpt = []
        for cfg in range(1 << k):
            p = _frac(rng, edge=0.08)
            cpt.append(["f", p.numerator, p.denominator])
            slots.append((i, cfg))
        nodes.append({"parents": parents, "cpt": cpt})
    K = rng.randint(1, min(10, len(slots)))
    branches = []
    for k, (i, cfg) in enumerate(rng.sample(slots, K)):
        nodes[i]["cpt"][cfg] = ["b", k]
        if rng.random() < 0.4:
            lo, hi = F(0), F(1)
        else:
            lo, hi = sorted((_frac(rng, 0.1), _frac(rng, 0.1)))
        branches.append([[lo.numerator, lo.denominator], [hi.numerator, hi.denominator]])
    vs = list(range(n))
    rng.shuffle(vs)
    ne = rng.randint(0, min(2, n - 1))
    evidence = {str(v): rng.randint(0, 1) for v in vs[:ne]}
    rest = vs[ne:]
    queries = [{str(rest[0]): 1}]
    if len(rest) > 1 and rng.random() < 0.5:
        queries.append({str(rest[0]): 1, str(rest[1]): rng.randint(0, 1)})
    return {"id": f"vx-{seed}", "kind": "vertex", "n": n, "nodes": nodes, "branches": branches,
            "evidence": evidence, "queries": queries}


def case(seed):
    return lp_case(seed) if seed <= 300 else vertex_case(seed)


def lp_args(c):
    """(W, constraints with Fractions, evidence, queries)."""
    cons = [(e, cd, F(*a), F(*b)) for e, cd, a, b in c["constraints"]]
    return c["worlds"], cons, c["evidence"], c["queries"]


def independence_point(c):
    """P(q | e) with independent premises, for marginal-only point cases; else None."""
    W, cons, ev, qs = lp_args(c)
    n = W.bit_length() - 1
    if len(cons) != n or any(a != b or cd != (1 << W) - 1 for _, cd, a, b in cons):
        return None
    ms = [a for _, _, a, _ in cons]
    num = den = F(0)
    for w in range(W):
        p = F(1)
        for i, m in enumerate(ms):
            p *= m if (w >> i) & 1 else 1 - m
        if (ev >> w) & 1:
            den += p
            num += p * ((qs[0] >> w) & 1)
    return num / den if den else None
