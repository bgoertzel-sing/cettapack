"""Seeded random binary models in the PLN completion semantics (C1-C4).

Each variable is a root (prior rate), a link conclusion (one producer: CPT
P(Q|P) = m1, P(Q|not P) = m0; soft, certain-positive or negative links), or a
deterministic compound (And / Or of 2-3 earlier variables, Not of one; nested
compounds allowed).  Soft facts add Pearl likelihood factors [1-m, m] (one per
report).  Evidence is a forward sample of the model restricted to the observed
variables, so P(E) > 0.  All numbers are exact rationals ("p/q" strings).
Hidden (unobserved) bits, compounds included: 3..18.

owner_variant (about one model in three): the same structure with 1-2 shared
owners (integer Beta laws) replacing some root rates (population owner) and
some link branches (shared rule branch).  Used by the E[N]/E[Z] oracle check.
"""
import random
from fractions import Fraction


def _rat(rng):
    kind = rng.random()
    if kind < 0.5:                       # Laplace rate from counts
        n = rng.randint(1, 40); k = rng.randint(0, n)
        return Fraction(k + 1, n + 2)
    return Fraction(rng.randint(1, 19), 20)


def _s(x):
    return "%d/%d" % (x.numerator, x.denominator)


def generate(seed):
    rng = random.Random(seed)
    hidden_target = rng.randint(3, 18)
    nobs = rng.randint(1, 8)
    n = hidden_target + nobs
    kinds, parents, factors, cpt = [], [], [], []
    for i in range(n):
        r = rng.random()
        if i < 2 or r < 0.3:
            p = _rat(rng)
            kinds.append("root"); parents.append([])
            factors.append({"vars": [i], "table": [_s(1 - p), _s(p)]}); cpt.append(("root", p))
        elif r < 0.55:
            op = rng.choice(["and", "or", "or", "and", "not"])
            k = 1 if op == "not" else rng.randint(2, min(3, i))
            ins = rng.sample(range(i), k)
            kinds.append(op); parents.append(ins)
            tab = []
            for w in range(2 ** k):
                bits = [(w >> (k - 1 - j)) & 1 for j in range(k)]
                v = (1 - bits[0]) if op == "not" else (int(all(bits)) if op == "and" else int(any(bits)))
                tab += ["1", "0"] if v == 0 else ["0", "1"]
            factors.append({"vars": ins + [i], "table": tab}); cpt.append((op, None))
        else:
            par = rng.randrange(i)
            lk = rng.random()
            if lk < 0.2:                    # certain-positive link
                m1, m0 = Fraction(1), _rat(rng) * Fraction(1, 2)
            elif lk < 0.35:                 # negative link
                m1, m0 = Fraction(rng.randint(1, 6), 20), Fraction(rng.randint(10, 19), 20)
            else:
                m1, m0 = _rat(rng), _rat(rng)
            kinds.append("link"); parents.append([par])
            factors.append({"vars": [par, i], "table": [_s(1 - m0), _s(m0), _s(1 - m1), _s(m1)]}); cpt.append(("link", (m1, m0)))
    nprior = len(factors)
    # soft facts (Pearl likelihoods) on non-compound variables
    for i in range(n):
        if kinds[i] in ("root", "link") and rng.random() < 0.25:
            for _ in range(rng.choice([1, 1, 2])):
                m = Fraction(rng.randint(1, 19), 20)
                factors.append({"vars": [i], "table": [_s(1 - m), _s(m)]})
    # forward sample (prior only; soft-fact likelihoods are strictly positive)
    val = []
    for i in range(n):
        f = factors[i]
        if kinds[i] == "root":
            p = Fraction(f["table"][1])
        else:
            idx = 0
            for v in f["vars"][:-1]:
                idx = idx * 2 + val[v]
            p = Fraction(f["table"][2 * idx + 1])
        val.append(1 if rng.random() < float(p) else 0)
    late = list(range(n))
    rng.shuffle(late)
    late.sort(key=lambda v: -(v + rng.randint(0, n)))   # prefer later variables
    obs = sorted(late[:nobs])
    hid = [v for v in range(n) if v not in obs]
    qs = hid[:]
    pairs = []
    for _ in range(3):
        a, b = rng.choice(hid), rng.choice(hid)
        pairs.append([a, rng.randint(0, 1), b, rng.randint(0, 1)])
    model = {"name": "rand_%d" % seed, "seed": seed, "card": [2] * n, "factors": factors,
             "evidence": [[v, val[v]] for v in obs], "queries": qs, "pairs": pairs,
             "kinds": kinds}
    out = {"seed": seed, "model": model}
    if rng.random() < 0.34:
        roots = [i for i in range(n) if kinds[i] == "root"]
        links = [i for i in range(n) if kinds[i] == "link"]
        nown = rng.randint(1, 2)
        owners = [[rng.randint(1, 6), rng.randint(1, 6)] for _ in range(nown)]
        ofs = [dict(f, table=list(f["table"])) for f in factors]
        used = 0
        for i in rng.sample(roots, min(len(roots), rng.randint(1, 3))):
            k = rng.randrange(nown); ofs[i]["table"] = ["1-t%d" % k, "t%d" % k]; used += 1
        for i in rng.sample(links, min(len(links), rng.randint(0, 2))):
            k = rng.randrange(nown); t = ofs[i]["table"]
            ofs[i]["table"] = [t[0], t[1], "1-t%d" % k, "t%d" % k]; used += 1
        if used:
            out["owner_variant"] = dict(model, factors=ofs, owners=owners, name="rand_%d_owners" % seed)
    return out


SEEDS = list(range(1001, 1201))   # the 200 committed seeds
