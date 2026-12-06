"""Cutset-conditioning oracle in exact rationals (no owners).

A cutset K of unobserved variables is chosen greedily (highest degree first)
until every connected component of the remaining unobserved variables has at
most `comp_max` variables.  For each assignment k of K:
  w(k) = prod(factors over observed/cutset vars only) * prod_c Z_c(k),
where Z_c(k) is the local sum over component c's assignments.  Components with
the same local structure, tables, evidence and cutset links are evaluated once
per k and raised to their multiplicity, so a family of M identical units
under shared latent variables costs O(distinct component kinds) per k.  Query
marginals and pairs are read from the components that hold them.
"""
import math
from fractions import Fraction


def _parse(x):
    if isinstance(x, str):
        if "t" in x:
            raise ValueError("cutset_exact: owner entries are not supported")
        return Fraction(x)
    return Fraction(x)


def solve(model, comp_max=8, cut_max=16):
    card = model["card"]
    nv = len(card)
    ev = dict((v, x) for v, x in model.get("evidence", []))
    hidden = [v for v in range(nv) if v not in ev]
    facs = []
    for f in model["factors"]:
        vs = list(f["vars"])
        strides, s = [0] * len(vs), 1
        for i in range(len(vs) - 1, -1, -1):
            strides[i] = s; s *= card[vs[i]]
        facs.append((vs, strides, [_parse(x) for x in f["table"]]))
    queries = list(model.get("queries", []))
    pairs = [tuple(p) for p in model.get("pairs", [])]
    hset = set(hidden)
    adj = dict((v, set()) for v in hidden)
    for vs, _, _ in facs:
        hs = [v for v in vs if v in hset]
        for a in hs:
            for b in hs:
                if a != b:
                    adj[a].add(b)

    def components(cut):
        seen, comps = set(cut), []
        for v in hidden:
            if v in seen:
                continue
            stack, comp = [v], []
            seen.add(v)
            while stack:
                u = stack.pop(); comp.append(u)
                for w in adj[u]:
                    if w not in seen:
                        seen.add(w); stack.append(w)
            comps.append(sorted(comp))
        return comps

    cut = []
    comps = components(cut)
    while comps and max(len(c) for c in comps) > comp_max and len(cut) < cut_max:
        rest = [v for v in hidden if v not in cut]
        best = max(rest, key=lambda v: (len([u for u in adj[v] if u not in cut]), -v))
        cut.append(best)
        comps = components(cut)
    if comps and max(len(c) for c in comps) > comp_max:
        raise ValueError("cutset_exact: no small cutset")
    cset = set(cut)
    comp_of = {}
    for i, c in enumerate(comps):
        for v in c:
            comp_of[v] = i
    const_f, comp_f = [], [[] for _ in comps]
    for f in facs:
        hs = [v for v in f[0] if v in hset and v not in cset]
        if not hs:
            const_f.append(f)
        else:
            comp_f[comp_of[hs[0]]].append(f)
    # signature for grouping identical components (local renumbering)
    def signature(i):
        c = comps[i]; loc = dict((v, j) for j, v in enumerate(c))
        items = []
        for vs, st, tab in comp_f[i]:
            items.append((tuple(("h", loc[v]) if v in loc else ("k", v) if v in cset else ("e", ev[v], card[v]) for v in vs),
                          tuple(tab)))
        return (tuple(card[v] for v in c), tuple(sorted(items, key=repr)))
    special = set()
    for q in queries:
        if q in comp_of:
            special.add(comp_of[q])
    for a, va, b, vb in pairs:
        for v in (a, b):
            if v in comp_of:
                special.add(comp_of[v])
    groups = {}
    for i in range(len(comps)):
        if i in special:
            continue
        groups.setdefault(signature(i), []).append(i)

    val = dict(ev)

    def fval(f):
        vs, st, tab = f
        idx = 0
        for v, s in zip(vs, st):
            idx += val[v] * s
        return tab[idx]

    def local(i, want):
        """sum over component i; want: list of predicates (dict -> bool); returns Z, [sums]"""
        c = comps[i]
        Z, S = Fraction(0), [Fraction(0)] * len(want)
        tot = 1
        for v in c:
            tot *= card[v]
        for w in range(tot):
            x = w
            for v in reversed(c):
                val[v] = x % card[v]; x //= card[v]
            p = Fraction(1)
            for f in comp_f[i]:
                p *= fval(f)
                if p == 0:
                    break
            if p == 0:
                continue
            Z += p
            for j, pred in enumerate(want):
                if pred():
                    S[j] += p
        return Z, S

    # predicates: query values and pairs, evaluated jointly over all special components
    Ztot = Fraction(0)
    M = dict((q, [Fraction(0)] * card[q]) for q in queries)
    PP = [Fraction(0)] * len(pairs)
    K = list(cut)
    ktot = 1
    for v in K:
        ktot *= card[v]
    spec = sorted(special)
    for kw in range(ktot):
        x = kw
        for v in reversed(K):
            val[v] = x % card[v]; x //= card[v]
        w = Fraction(1)
        for f in const_f:
            w *= fval(f)
            if w == 0:
                break
        if w == 0:
            continue
        for sig, members in groups.items():
            z, _ = local(members[0], [])
            w *= z ** len(members)
            if w == 0:
                break
        if w == 0:
            continue
        # special components: joint distribution over the variables we read
        # (queries and pair variables); components are independent given k
        cz, cdist = {}, {}
        for i in spec:
            reads = [v for v in comps[i] if v in M or any(v in (a, b) for a, _, b, _ in pairs)]
            assigns = []
            tot = 1
            for v in reads:
                tot *= card[v]
            for t in range(tot):
                y, asg = t, {}
                for v in reversed(reads):
                    asg[v] = y % card[v]; y //= card[v]
                assigns.append(asg)
            preds = [(lambda asg=asg: all(val[v] == x for v, x in asg.items())) for asg in assigns]
            z, S = local(i, preds)
            cz[i] = z
            cdist[i] = [(assigns[j], S[j]) for j in range(len(assigns))]
            w *= z
            if w == 0:
                break
        if w == 0:
            continue
        Ztot += w

        def prob(conds):
            """P(conds | k) for a dict var -> value (cutset vars checked directly)"""
            p = Fraction(1)
            byc = {}
            for v, x in conds.items():
                if v in cset:
                    if val[v] != x:
                        return Fraction(0)
                else:
                    byc.setdefault(comp_of[v], {})[v] = x
            for i, cd in byc.items():
                s = Fraction(0)
                for asg, mass in cdist[i]:
                    if all(asg[v] == x for v, x in cd.items()):
                        s += mass
                p *= s / cz[i]
            return p
        for q in queries:
            for j in range(card[q]):
                M[q][j] += w * prob({q: j})
        for i, (a, va, b, vb) in enumerate(pairs):
            if a == b:
                PP[i] += w * (prob({a: va}) if va == vb else 0)
            else:
                PP[i] += w * prob({a: va, b: vb})
    if Ztot == 0:
        return {"impossible": True}
    lz = math.log(Ztot.numerator) - math.log(Ztot.denominator)
    return {"marg": dict((q, [m / Ztot for m in M[q]]) for q in queries),
            "pairs": [x / Ztot for x in PP], "logz": lz, "cutset": K, "ncomp": len(comps)}
