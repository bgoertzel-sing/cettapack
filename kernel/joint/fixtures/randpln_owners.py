"""Seeded random PLN statement sets with shared owners, for the S3 compiler
check (oracles/pln_owner_enum.py is the reference).

generate(seed) -> {"rules", "told", "case_facts", "queries", "case"}:
predicates P0..P(np-1) over subjects s1..s(ns) (np 2-3, ns 2-3); P0 is a
root, every other Pi has one template rule over $x (antecedent: an earlier
Pj, a Not, or an And/Or of two) whose branches often have c < 1, so the rule
is one owner grounded ns times; 1-2 observation rules over $t only (And/Or/
single over specific subjects, point or c < 1 CTV) conclude Obs atoms that the
asked case observes; labelled cases h1..h20 label every Pi; sometimes a hard
fact on a Pi atom and a soft report.  Queries: Pi atoms of the asked case."""
import random

CASE = "t1"


def _num(x):
    return ("%.4f" % x).rstrip("0").rstrip(".") if x not in (0, 1) else str(int(x))


def _branch(rng):
    s = _num(rng.uniform(0.05, 0.95))
    c = rng.choice(["1", "1", "0.002", "0.005", "0.01", "0.05", "0.2"])
    return "(STV %s %s)" % (s, c)


def generate(seed):
    rng = random.Random(seed)
    np_, ns = rng.randint(2, 3), rng.randint(2, 3)
    subs = ["s%d" % i for i in range(1, ns + 1)]
    rules = []
    for i in range(1, np_):
        js = list(range(i))
        r = rng.random()
        if r < 0.5 or i == 1:
            ante = "(P%d $x $t)" % rng.choice(js)
            if rng.random() < 0.15:
                ante = "(Not %s)" % ante
        else:
            a, b = rng.sample(js, 2) if len(js) >= 2 else (js[0], js[0])
            ante = "(%s (P%d $x $t) (P%d $x $t))" % (rng.choice(("And", "Or")), a, b)
        rules.append("(: rule-p%d (Implication %s (P%d $x $t)) (CTV %s %s))" % (i, ante, i, _branch(rng), _branch(rng)))
    nobs = rng.randint(1, 2)
    obs = []
    for o in range(nobs):
        p = rng.randrange(np_)
        ss = rng.sample(subs, rng.randint(1, ns))
        parts = ["(P%d %s $t)" % (p, x) for x in ss]
        ante = parts[0] if len(parts) == 1 else "(%s %s)" % (rng.choice(("And", "Or")), " ".join(parts))
        ctv = "(CTV (STV 1 1) (STV 0 1))" if rng.random() < 0.3 else "(CTV %s %s)" % (
            "(STV %s 1)" % _num(rng.uniform(0.6, 0.95)), "(STV %s %s)" % (_num(rng.uniform(0.02, 0.3)), rng.choice(["1", "0.01"])))
        rules.append("(: obs-%d (Implication %s (Obs o%d $t)) %s)" % (o, ante, o, ctv))
        obs.append(o)
    told = []
    for h in range(1, 21):
        for i in range(np_):
            for x in subs:
                if rng.random() < 0.7:
                    told.append("(: p%d-%s-h%d (P%d %s h%d) (STV %d 1))" % (i, x, h, i, x, h, rng.random() < 0.45))
    facts = ["(: obs%d-%s (Obs o%d %s) (STV %d 1))" % (o, CASE, o, CASE, rng.random() < 0.6) for o in obs]
    cands = [(i, x) for i in range(np_) for x in subs]
    rng.shuffle(cands)
    if rng.random() < 0.4:
        i, x = cands.pop()
        facts.append("(: p%d-%s-%s (P%d %s %s) (STV %d 1))" % (i, x, CASE, i, x, CASE, rng.random() < 0.5))
    if rng.random() < 0.3:
        i, x = cands.pop()
        facts.append("(: soft-p%d-%s-%s (P%d %s %s) (STV %s 0.6))" % (i, x, CASE, i, x, CASE, _num(rng.uniform(0.1, 0.9))))
    queries = ["(P%d %s %s)" % (i, x, CASE) for i, x in cands[:3]]
    return {"rules": rules, "told": told, "case_facts": facts, "queries": queries, "case": CASE}
