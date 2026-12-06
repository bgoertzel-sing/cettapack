"""Seeded random PLN statement sets for the S2 compiler checks (no suite needed).

generate(seed) -> {"rules", "told", "case_facts", "queries", "case"}: a random
DAG of atoms (Node aI $t); roots get no rule; every other atom gets one rule
whose antecedent is an atom or an And/Or/Not compound (nested to depth 2, some
wide Ors that the compiler must split), with a stochastic, certain-alias,
certain-Not, constant or confidence<1 CTV.  Labelled cases h1..h30 label the
atoms; the asked case t1 shows some atoms (hard facts, sometimes a soft one)
and asks others.  ``nested=True`` states every flat And/Or as nested binary
compounds, the logically equal form."""
import random

CASE = "t1"


def _atom(i, case="$t"):
    return "(Node a%d %s)" % (i, case)


def _compound(op, parts, nested):
    if len(parts) == 1:
        return parts[0]
    if nested:
        return "(%s %s %s)" % (op, parts[0], _compound(op, parts[1:], True))
    return "(%s %s)" % (op, " ".join(parts))


def _term(rng, earlier, depth, nested, wide):
    r = rng.random()
    if depth == 0 or r < 0.35 or len(earlier) < 2:
        t = _atom(rng.choice(earlier))
        return "(Not %s)" % t if rng.random() < 0.15 else t
    op = rng.choice(("And", "Or"))
    k = rng.randint(2, min(len(earlier), 9 if wide else 3))
    parts = [_term(rng, earlier, depth - 1, nested, False) for _ in range(k)]
    t = _compound(op, parts, nested)
    return "(Not %s)" % t if rng.random() < 0.1 else t


def _num(x):
    return ("%.4f" % x).rstrip("0").rstrip(".") if x not in (0, 1) else str(int(x))


def _ctv(rng):
    r = rng.random()
    if r < 0.15:
        return "(CTV (STV 1 1) (STV 0 1))"
    if r < 0.25:
        return "(CTV (STV 0 1) (STV 1 1))"
    if r < 0.28:
        return "(CTV (STV 1 1) (STV 1 1))"
    c1 = c0 = "1"
    if r > 0.9:
        c1, c0 = "0.9", "0.5"
    return "(CTV (STV %s %s) (STV %s %s))" % (_num(rng.uniform(0.05, 0.95)), c1, _num(rng.uniform(0.0, 0.6)), c0)


def generate(seed, nested=False, natoms=None):
    rng = random.Random(seed)
    n = natoms or rng.randint(5, 11)
    nroots = rng.randint(2, min(4, n - 1))
    wide = rng.random() < 0.3
    rules = []
    for i in range(nroots, n):
        earlier = list(range(i))
        ante = _term(rng, earlier, 2, False, wide)
        rules.append((i, ante, _ctv(rng)))
    if nested:
        rng2 = random.Random(seed)   # same structure: re-derive with nested compounds
        rng2.randint(5, 11) if natoms is None else None
        rng2.randint(2, min(4, n - 1)); rng2.random()
        rules = []
        for i in range(nroots, n):
            earlier = list(range(i))
            ante = _term(rng2, earlier, 2, True, wide)
            rules.append((i, ante, _ctv(rng2)))
        rng = rng2
    lines = ["(: rule-a%d (Implication %s %s) %s)" % (i, ante, _atom(i), ctv) for i, ante, ctv in rules]
    told = []
    for h in range(1, 31):
        for i in range(n):
            if rng.random() < 0.8:
                told.append("(: node-a%d-h%d %s (STV %d 1))" % (i, h, _atom(i, "h%d" % h), rng.random() < 0.4))
    atoms = list(range(n)); rng.shuffle(atoms)
    ne = rng.randint(1, min(4, n - 2))
    facts = ["(: node-a%d-%s %s (STV %d 1))" % (i, CASE, _atom(i, CASE), rng.random() < 0.5) for i in atoms[:ne]]
    if rng.random() < 0.3:
        i = atoms[ne]
        facts.append("(: soft-a%d-%s %s (STV %s 0.6))" % (i, CASE, _atom(i, CASE), _num(rng.uniform(0.1, 0.9))))
    queries = [_atom(i, CASE) for i in atoms[ne + 1:ne + 4]] or [_atom(atoms[-1], CASE)]
    return {"rules": lines, "told": told, "case_facts": facts, "queries": queries, "case": CASE}
