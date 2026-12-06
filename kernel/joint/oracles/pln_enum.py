"""Independent oracle for the S2 compiler: the posterior of a case's atoms
under the PLN statements, by enumerating every truth assignment of the case's
ground atoms in exact rationals.

It shares no code with pln.py or the evaluator.  It grounds every rule for the
case at once ($t := case; templates with other variables are not supported),
keeps no aliasing and prunes nothing: every rule is a CPT over (antecedent
truth, conclusion), And/Or/Not are evaluated directly on the assignment, a
root's rate is (n1+1)/(n+2) from the hard labels of other cases, and a soft
fact multiplies by m or 1-m.  Several rules for one atom raise MultiProducer.
"""
import itertools, re
from fractions import Fraction

_tok = re.compile(r"\(|\)|[^\s()]+")


class MultiProducer(Exception):
    pass


def sexp(text):
    stack, cur = [], []
    for t in _tok.findall(text):
        if t == "(":
            stack.append(cur); cur = []
        elif t == ")":
            x = tuple(cur); cur = stack.pop(); cur.append(x)
        else:
            cur.append(t)
    return cur[0]


def _sub(t, case):
    return case if t == "$t" else (t if isinstance(t, str) else tuple(_sub(x, case) for x in t))


def _mean(s, c, k=800):
    s, c = Fraction(s), Fraction(c)
    if c == 1:
        return s
    n = k * c / (1 - c)
    return (n * s + 1) / (n + 2)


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


def posterior(rules, told, case_facts, queries, case, k=800):
    """{query atom tuple: Fraction} or None when the evidence is impossible."""
    prod = {}
    for line in rules:
        t = sexp(line)
        ante, concl = _sub(t[2][1], case), _sub(t[2][2], case)
        tv = t[3]
        m1, m0 = (_mean(tv[1][1], tv[1][2], k), _mean(tv[2][1], tv[2][2], k)) if tv[0] == "CTV" else (_mean(tv[1], tv[2], k), Fraction(1, 2))
        if concl in prod:
            raise MultiProducer(concl)
        prod[concl] = (ante, m1, m0)
    counts = {}
    seen = set()
    for line in told:
        t = sexp(line)
        if t[1] in seen:
            continue
        seen.add(t[1])
        a, s, c = t[2], Fraction(t[3][1]), Fraction(t[3][2])
        if c == 1 and s in (0, 1) and a[-1] != case:
            counts.setdefault(a[:-1], {}).setdefault(a[-1], set()).add(int(s))
    soft, hard, seen = [], {}, set()
    for line in case_facts:
        t = sexp(line)
        if t[1] in seen:
            continue
        seen.add(t[1])
        a, s, c = t[2], Fraction(t[3][1]), Fraction(t[3][2])
        if c == 1 and s in (0, 1):
            if hard.get(a, int(s)) != int(s):
                return None
            hard[a] = int(s)
        else:
            soft.append((a, _mean(s, c, k)))
    atoms = set(hard) | {a for a, _ in soft} | set(queries)
    for concl, (ante, _, _) in prod.items():
        atoms.add(concl); _atoms(ante, atoms)
    atoms = sorted(atoms)

    def rate(a):
        cases = counts.get(a[:-1], {})
        n1 = sum(1 for v in cases.values() if v == {1})
        n0 = sum(1 for v in cases.values() if v == {0})
        return Fraction(n1 + 1, n1 + n0 + 2)
    rates = {a: rate(a) for a in atoms if a not in prod}
    z, num = Fraction(0), {q: Fraction(0) for q in queries}
    free = [a for a in atoms if a not in hard]
    for bits in itertools.product((0, 1), repeat=len(free)):
        w = dict(hard); w.update(zip(free, bits))
        p = Fraction(1)
        for a in atoms:
            if a in prod:
                ante, m1, m0 = prod[a]
                m = m1 if _truth(ante, w) else m0
            else:
                m = rates[a]
            p *= m if w[a] else 1 - m
            if p == 0:
                break
        for a, m in soft:
            p *= m if w[a] else 1 - m
        if p:
            z += p
            for q in queries:
                if w[q]:
                    num[q] += p
    if z == 0:
        return None
    return {q: num[q] / z for q in queries}
