"""Independent oracle for S3 in the PLN compiler: like pln_enum (every truth
assignment of the case's ground atoms, exact rationals, no aliasing, no
pruning, no plan), but templates may carry one subject variable $x besides
$t, and a rule branch with c < 1 is an *owner* shared by all of that rule's
groundings (C5): its rate t ~ Beta(ns+1, n(1-s)+1), n = k c/(1-c), is
integrated exactly -- each world's weight is a polynomial in the owners'
rates, and E[t^a (1-t)^b] = (alpha)_a (beta)_b / (alpha+beta)_{a+b}.
stated_branch="local" gives every grounding its own owner (master's reading
of a stated link), which equals substituting the branch mean.
Groundings: $x ranges over every constant in the subject position of an
atom (in the rules, case facts or queries) whose predicate some template
uses with $x.  Roots: (n1+1)/(n+2) from other cases' hard
labels (each root pattern is used once per case).  Shares no code with
pln.py, owners.py or the evaluator.
"""
import itertools, re
from fractions import Fraction

_tok = re.compile(r"\(|\)|[^\s()]+")


class MultiProducer(Exception):
    pass


def sexp(text):
    st, cur = [], []
    for t in _tok.findall(text):
        if t == "(":
            st.append(cur); cur = []
        elif t == ")":
            d = tuple(cur); cur = st.pop(); cur.append(d)
        else:
            cur.append(t)
    return cur[0]


def _sub(t, b):
    if isinstance(t, str):
        return b.get(t, t)
    return tuple(_sub(x, b) for x in t)


def _truth(t, w):
    if t[0] == "And":
        return all(_truth(x, w) for x in t[1:])
    if t[0] == "Or":
        return any(_truth(x, w) for x in t[1:])
    if t[0] == "Not":
        return not _truth(t[1], w)
    return w[t]


def _atoms(t, out):
    if t[0] in ("And", "Or", "Not"):
        for x in t[1:]:
            _atoms(x, out)
    else:
        out.add(t)


def _subjects(t, out):
    if isinstance(t, tuple):
        if t and t[0] not in ("And", "Or", "Not", "Implication", ":", "CTV", "STV") and len(t) >= 3 and isinstance(t[1], str) and not t[1].startswith("$"):
            out.add((t[0], t[1]))
        for x in t:
            _subjects(x, out)


def _rising(x, n):
    v = Fraction(1)
    for i in range(n):
        v *= x + i
    return v


def _law(s, c, k):
    s, c = Fraction(s), Fraction(c)
    if c == 1:
        return None, s
    n = k * c / (1 - c)
    a, b = n * s + 1, n * (1 - s) + 1
    return (a, b), a / (a + b)


def posterior(rules, told, case_facts, queries, case, k=800, stated_branch="shared", moments=False):
    """{query: Fraction} or None (impossible evidence).  moments=True: every
    uncertain parameter is an owner (roots: their population law
    Beta(n1+1, n0+1); c < 1 branches), and the answer per query is
    {"S", "EN", "EZ", "ENN", "ENZ", "EZZ"} in exact rationals."""
    k = Fraction(k)
    texts = [sexp(x) for x in rules]
    facts = [sexp(x) for x in case_facts]
    xpred = set()                     # predicates of atoms that carry $x in some template
    for t in texts:
        for part in (t[2][1], t[2][2]):
            at = set(); _atoms(part, at)
            xpred |= {a[0] for a in at if "$x" in a}
    found = set()
    for t in texts:
        _subjects(t[2], found)
    for t in facts:
        _subjects(t[2], found)
    for q in queries:
        _subjects((q,), found)
    subj = {x for pr, x in found if pr in xpred}
    owners = []                       # [(alpha, beta)]
    prod = {}
    for t in texts:
        tv = t[3]
        b1, b0 = (tv[1], tv[2]) if tv[0] == "CTV" else (tv, ("STV", "0.5", "0"))
        laws = [_law(b1[1], b1[2], k), _law(b0[1], b0[2], k)]
        shared_ix = {}
        xs = sorted(subj) if "$x" in str(t[2]) else [None]
        for x in xs:
            b = {"$t": case}
            if x is not None:
                b["$x"] = x
            ante, concl = _sub(t[2][1], b), _sub(t[2][2], b)
            br = []
            for j, (law, mean) in enumerate(laws):
                if law is None:
                    br.append(("c", mean))
                elif stated_branch == "local" and not moments:
                    br.append(("c", mean))
                elif stated_branch == "local":
                    br.append(("o", len(owners))); owners.append(law)
                else:
                    if j not in shared_ix:
                        shared_ix[j] = len(owners); owners.append(law)
                    br.append(("o", shared_ix[j]))
            if concl in prod:
                raise MultiProducer(concl)
            prod[concl] = (ante, br[0], br[1])
    counts, seen = {}, set()
    for line in told:
        t = sexp(line)
        if t[1] in seen:
            continue
        seen.add(t[1])
        a, s, c = t[2], Fraction(t[3][1]), Fraction(t[3][2])
        if c == 1 and s in (0, 1) and a[-1] != case:
            counts.setdefault(a[:-1], {}).setdefault(a[-1], set()).add(int(s))
    soft, hard, seen = [], {}, set()
    for t in facts:
        if t[1] in seen:
            continue
        seen.add(t[1])
        a, s, c = t[2], Fraction(t[3][1]), Fraction(t[3][2])
        if c == 1 and s in (0, 1):
            if hard.get(a, int(s)) != int(s):
                return None
            hard[a] = int(s)
        else:
            soft.append((a, _law(s, c, k)[1]))
    atoms = set(hard) | {a for a, _ in soft} | set(queries)
    for concl, (ante, _, _) in prod.items():
        atoms.add(concl); _atoms(ante, atoms)
    atoms = sorted(atoms)

    def rate(a):
        cs = counts.get(a[:-1], {})
        n1 = sum(1 for v in cs.values() if v == {1})
        n0 = sum(1 for v in cs.values() if v == {0})
        return Fraction(n1 + 1, n1 + n0 + 2)
    rates = {a: rate(a) for a in atoms if a not in prod}
    rown = {}
    if moments:                                  # roots as owners with their population law
        for a in atoms:
            if a not in prod:
                cs = counts.get(a[:-1], {})
                n1 = sum(1 for v in cs.values() if v == {1})
                n0 = sum(1 for v in cs.values() if v == {0})
                rown[a] = len(owners); owners.append((Fraction(n1 + 1), Fraction(n0 + 1)))
    no = len(owners)
    Z, N = {}, {q: {} for q in queries}
    free = [a for a in atoms if a not in hard]
    for bits in itertools.product((0, 1), repeat=len(free)):
        w = dict(hard); w.update(zip(free, bits))
        p = Fraction(1)
        ex = [0] * (2 * no)
        for a in atoms:
            if a in prod:
                ante, e1, e0 = prod[a]
                kind, x = e1 if _truth(ante, w) else e0
                if kind == "o":
                    ex[2 * x + (0 if w[a] else 1)] += 1
                    continue
                m = x
            else:
                if a in rown:
                    ex[2 * rown[a] + (0 if w[a] else 1)] += 1
                    continue
                m = rates[a]
            p *= m if w[a] else 1 - m
            if p == 0:
                break
        if p == 0:
            continue
        for a, m in soft:
            p *= m if w[a] else 1 - m
        ex = tuple(ex)
        Z[ex] = Z.get(ex, 0) + p
        for q in queries:
            if w[q]:
                N[q][ex] = N[q].get(ex, 0) + p

    def E(poly):
        tot = Fraction(0)
        for ex, c in poly.items():
            m = Fraction(1)
            for i, (al, be) in enumerate(owners):
                a, b = ex[2 * i], ex[2 * i + 1]
                m *= _rising(al, a) * _rising(be, b) / _rising(al + be, a + b)
            tot += c * m
        return tot
    ez = E(Z)
    if ez == 0:
        return None
    if not moments:
        return {q: E(N[q]) / ez for q in queries}

    def mul(p1, p2):
        r = {}
        for e1, c1 in p1.items():
            for e2, c2 in p2.items():
                e = tuple(x + y for x, y in zip(e1, e2))
                r[e] = r.get(e, 0) + c1 * c2
        return r
    ezz = E(mul(Z, Z))
    out = {}
    for q in queries:
        en = E(N[q])
        out[q] = {"S": en / ez, "EN": en, "EZ": ez, "ENN": E(mul(N[q], N[q])), "ENZ": E(mul(N[q], Z)), "EZZ": ezz}
    return out
