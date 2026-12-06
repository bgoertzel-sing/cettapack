"""S3: master's event-graph reading of a small PLN graph -> owner model ->
quadrature latents (owners.py) -> S1 evaluator.  Answers (S, V, confidence)
as PeTTaChainer master's event_node_answer does.

Input: MeTTa statements as master reads them (fixtures/joint/master_sv/graphs):
  !(set-base-rate &kb PAT (STV s c))                 population law of PAT
  (: name (Implication A C) (CTV (STV s1 c1) (STV s0 c0)))
  (: id ATOM (STV s c))                              a fact
  ;@query Q   ;@refine true   (directive comments)
Reading (master 33cca343: event_graph.pl, event_node.pl, LANGUAGE_SPEC.md, as
established by the fixtures task and its review):
  discovery   from the query's atoms: each atom's producer antecedent, and the
              conclusions of rules over it that carry a fact (evidence below)
  one bit per atom, one deterministic bit per compound (And/Or/Not)
  laws (C5)   stored (s, c) -> Beta(ns+1, n(1-s)+1), n = k c/(1-c); point at
              c = 1; uniform at c = 0
  owners      root with no fact: the population law -- a matching base rate
              (owner = its pattern), else the tally of certain facts with the
              same head, Beta(pos+1, neg+1) (owner = the head), else a local
              uniform; root with a fact: a local owner with the fact's law;
              a stated link's branches: local to each application; a refined
              rule (;@refine, c < 1, a variable in the conclusion): one owner
              per branch, shared by every application, with law
              Beta(n s + pos + 1, n (1-s) + neg + 1) over its certain
              labelled instances (pos/neg in that branch)
  facts       on an atom with a producer: a Pearl factor [1-m, m],
              m = (ns+1)/(n+2), m = s at c = 1; one factor per fact
law_override  {owner: law} replaces a derived law (master's logged laws for
              refined rules whose instances master did not fold)
"""
import os, sys

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import owners  # noqa: E402
from pln import parse, show, is_var, subst, stv, OPS  # noqa: E402

K = 800.0


def unify(p, t, b):
    if is_var(p):
        if p in b:
            return b if b[p] == t else None
        b = dict(b); b[p] = t
        return b
    if isinstance(p, str) or isinstance(t, str):
        return b if p == t else None
    if len(p) != len(t):
        return None
    for x, y in zip(p, t):
        b = unify(x, y, b)
        if b is None:
            return None
    return b


def ground(t):
    return not any(is_var(x) for x in _leaves(t))


def _leaves(t):
    if isinstance(t, str):
        yield t
    else:
        for x in t:
            yield from _leaves(x)


def atoms_in(t):
    if isinstance(t, tuple) and t and t[0] in OPS:
        for x in t[1:]:
            yield from atoms_in(x)
    else:
        yield t


def holds(t, val):
    if isinstance(t, tuple) and t and t[0] in OPS:
        if t[0] == "Not":
            return not holds(t[1], val)
        r = [holds(x, val) for x in t[1:]]
        return all(r) if t[0] == "And" else any(r)
    return val[t]


def stored_law(s, c, k=K):
    if c >= 1.0:
        return ["point", s]
    if c <= 0.0:
        return [1.0, 1.0]
    n = k * c / (1.0 - c)
    return [n * s + 1.0, n * (1.0 - s) + 1.0]


def pearl(s, c, k=K):
    if c >= 1.0:
        return s
    n = k * c / (1.0 - c)
    return (n * s + 1.0) / (n + 2.0)


class Graph:
    def __init__(self, text, k=K):
        self.k, self.query, self.refine = k, None, False
        self.base, self.rules, self.facts = [], [], {}
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith(";@query "):
                self.query = parse(line[8:])
            elif line == ";@refine true":
                self.refine = True
            elif line.startswith(";"):
                continue
            elif line.startswith("!(set-base-rate"):
                e = parse(line[1:])
                self.base.append((e[2], stv(e[3])))
            else:
                e = parse(line)
                if e[0] != ":":
                    raise ValueError("not a statement: %s" % line[:80])
                if isinstance(e[2], tuple) and e[2][0] == "Implication":
                    tv = e[3]
                    if tv[0] != "CTV":
                        raise ValueError("rule without CTV: %s" % line[:80])
                    self.rules.append({"name": e[1], "ante": e[2][1], "concl": e[2][2],
                                       "b": {1: stv(tv[1]), 0: stv(tv[2])}})
                else:
                    self.facts.setdefault(e[2], []).append((e[1], stv(e[3])))

    def producers(self, a):
        out = []
        for r in self.rules:
            b = unify(r["concl"], a, {})
            if b is not None:
                out.append((r, subst(r["ante"], b)))
        return out

    def children(self, a):
        out = []
        for r in self.rules:
            for x in atoms_in(r["ante"]):
                b = unify(x, a, {})
                if b is None:
                    continue
                c = subst(r["concl"], b)
                if ground(c) and c in self.facts:
                    out.append(c)
        return out

    def tally(self, r):
        """Certain labelled instances of rule r: {branch: (pos, neg)}."""
        cnt = {1: [0, 0], 0: [0, 0]}
        for atom, lst in self.facts.items():
            for _, (s, c) in lst[:1]:
                b = unify(r["concl"], atom, {})
                if b is None or c < 1.0:
                    continue
                ante = subst(r["ante"], b)
                if not ground(ante):
                    continue
                val = {}
                for x in atoms_in(ante):
                    f = self.facts.get(x)
                    if not f or f[0][1][1] < 1.0:
                        val = None; break
                    val[x] = f[0][1][0] == 1.0
                if val is None:
                    continue
                cnt[1 if holds(ante, val) else 0][0 if s == 1.0 else 1] += 1
        return cnt

    def population(self, a):
        for pat, (s, c) in self.base:
            if unify(pat, a, {}) is not None:
                return ("population", show(pat)), stored_law(s, c, self.k)
        pos = neg = 0
        for atom, lst in self.facts.items():
            if isinstance(atom, tuple) and atom[0] == a[0] and len(atom) == len(a) and atom != a:
                for _, (s, c) in lst:
                    if c >= 1.0 and s == 1.0:
                        pos += 1
                    elif c >= 1.0 and s == 0.0:
                        neg += 1
        if pos + neg:
            return ("population", a[0] + "/%d" % (len(a) - 1)), [float(pos + 1), float(neg + 1)]
        return ("local", show(a)), [1.0, 1.0]

    def model(self, query=None, law_override=None):
        """Owner model (owners.py format) and the query variable."""
        query = self.query if query is None else query
        order, seen, todo = [], set(), list(atoms_in(query))
        while todo:
            a = todo.pop(0)
            if a in seen:
                continue
            seen.add(a); order.append(a)
            prods = self.producers(a)
            for _, ante in prods:
                todo += list(atoms_in(ante))
            todo += self.children(a)
        var, card, factors = {}, [], []
        own_ix, laws = {}, []
        law_override = law_override or {}

        def owner(name, law):
            law = law_override.get(name, law)
            if law[0] == "point":
                return float(law[1])
            if name not in own_ix:
                own_ix[name] = len(laws); laws.append(list(law))
            return own_ix[name]

        def ent(o, val):
            if isinstance(o, float):
                return o if val else 1.0 - o
            return ("t%d" if val else "1-t%d") % o

        def bit(t):
            if t in var:
                return var[t]
            if isinstance(t, tuple) and t and t[0] in OPS:
                cs = [bit(x) for x in t[1:]]
                v = len(card); card.append(2); var[t] = v
                tab = []
                for w in range(2 ** len(cs)):
                    xs = [(w >> (len(cs) - 1 - j)) & 1 for j in range(len(cs))]
                    y = (not xs[0]) if t[0] == "Not" else (all(xs) if t[0] == "And" else any(xs))
                    tab += [0.0, 1.0] if y else [1.0, 0.0]
                factors.append({"vars": cs + [v], "table": tab})
                return v
            v = len(card); card.append(2); var[t] = v
            return v

        for a in order:
            bit(a)
        self.owner_names = {}
        for a in order:
            v = var[a]
            prods = self.producers(a)
            facts = self.facts.get(a, [])
            if len(prods) > 1:
                raise owners.OwnerDecline("multi-producer", show(a))
            if prods:
                r, ante = prods[0]
                p = bit(ante)
                br = {}
                for b in (0, 1):
                    s, c = r["b"][b]
                    refined = self.refine and c < 1.0 and not ground(r["concl"])
                    if refined:
                        pos, neg = self.tally(r)[b]
                        n = self.k * c / (1.0 - c)
                        br[b] = owner(("rule", r["name"], b), [n * s + pos + 1.0, n * (1.0 - s) + neg + 1.0])
                    else:
                        br[b] = owner(("branch", show(a), b), stored_law(s, c, self.k))
                factors.append({"vars": [p, v], "table": [ent(br[0], 0), ent(br[0], 1), ent(br[1], 0), ent(br[1], 1)]})
                for _, (s, c) in facts:
                    if c > 0.0:
                        m = pearl(s, c, self.k)
                        factors.append({"vars": [v], "table": [1.0 - m, m]})
            else:
                if len(facts) > 1:
                    raise owners.OwnerDecline("several-facts-on-root", show(a))
                if facts:
                    s, c = facts[0][1]
                    o = owner(("local", show(a)), stored_law(s, c, self.k))
                else:
                    name, law = self.population(a)
                    o = owner(name, law)
                factors.append({"vars": [v], "table": [ent(o, 0), ent(o, 1)]})
        self.owner_names = {i: n for n, i in own_ix.items()}
        q = bit(query)
        return {"card": card, "factors": factors, "owners": laws, "evidence": [], "queries": [q]}, q

    def answer(self, query=None, law_override=None, qmax=owners.QMAX):
        m, q = self.model(query, law_override)
        out = owners.evaluate_owner_model(m, q, True, self.k, qmax)
        out["uses"] = {self.owner_names[i]: u for i, u in enumerate(owners.owner_uses(m))}
        out["model"] = m
        return out
