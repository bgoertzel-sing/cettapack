"""S2: PLN statements -> factor models for the S1 evaluator (libjsg via jsg.py).

Reads MeTTa statement text only:
  rules  (: name (Implication A C) (CTV (STV s1 c1) (STV s0 c0)))   templates over $vars
  facts  (: id (Pred subj case) (STV s c))                            ground atoms
and answers P(atom | facts) for ground query atoms under the completions of
the joint-subgraph design, section 1:
  C1  a rule is the CPT P(C|A)=m1, P(C|not A)=m0; one producer per atom
      (several producers: DECLINE, tag multi-producer)
  C2  And/Or/Not (flat or nested) are deterministic bits, one per ground
      compound; one ground atom is one bit
  C3  an atom no rule concludes is a root; its rate is the population count of
      the template pattern over the facts of other cases, Beta(n1+1, n0+1),
      used once per graph -> its mean (n1+1)/(n+2)
  C4  a fact (STV s 1), s in {0,1}, conditions on the atom; any other STV is a
      Pearl likelihood m on the atom; one report id gives one factor
  C5  a branch (STV s c) is Beta(ns+1, n(1-s)+1), n = k c/(1-c), k = 800; a
      point at c = 1.  An owner with a non-point law used more than once in
      one graph needs quadrature (S3): DECLINE, tag shared-owner
Certain links alias: (CTV (STV 1 1) (STV 0 1)) makes C the same bit as A,
(CTV (STV 0 1) (STV 1 1)) makes C = Not A.  Barren parts (no query or evidence
below them) are never grounded; components with no query are dropped.
The shape key hashes the case-abstracted ground template, the evidence-atom set
and the query set; plans are cached by it, and a front cache maps
(rule-set version, evidence set, query set) straight to the shape, so a repeat
shape costs no grounding.
"""
import hashlib, heapq, os, re, sys, time
from collections import defaultdict

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import jsg  # noqa: E402
import owners  # noqa: E402
import bounds_route  # noqa: E402
from fractions import Fraction  # noqa: E402

K_DEFAULT = 800          # DECISIONS.md: the joint tier's k
BUDGET_WORK = 10 ** 7    # S6: plan-time work cap W (sum over ops of |C| * (in(C) + 1))
BUDGET_TABLE = 1 << 22   # S6: largest clique table, states
CASE_INDEX_MAX = 64      # S5: per-case component indexes kept (most recent cases)
FANIN_SPLIT = 6          # compounds wider than this are split into a balanced tree of exact sub-compounds
OPS = ("And", "Or", "Not")

_tok = re.compile(r"\(|\)|[^\s()]+")


def parse(text):
    """One s-expression -> nested tuples of strings."""
    stack, cur = [], []
    for t in _tok.findall(text):
        if t == "(":
            stack.append(cur); cur = []
        elif t == ")":
            done = tuple(cur); cur = stack.pop(); cur.append(done)
        else:
            cur.append(t)
    if stack or len(cur) != 1:
        raise ValueError("unbalanced: %r" % text[:80])
    return cur[0]


def show(t):
    return t if isinstance(t, str) else "(" + " ".join(show(x) for x in t) + ")"


def is_var(x):
    return isinstance(x, str) and x.startswith("$")


def subst(t, b):
    if isinstance(t, str):
        return b.get(t, t)
    return tuple(subst(x, b) for x in t)


def unify_atom(pat, ground, b):
    """Match a template atom against a ground atom (flat tuples); None on failure."""
    if len(pat) != len(ground):
        return None
    b = dict(b)
    for p, g in zip(pat, ground):
        if is_var(p):
            if b.setdefault(p, g) != g:
                return None
        elif p != g:
            return None
    return b


def stv(t):
    if not (isinstance(t, tuple) and len(t) == 3 and t[0] == "STV"):
        raise ValueError("not an STV: %s" % show(t))
    return float(t[1]), float(t[2])


def branch_mean(s, c, k=K_DEFAULT):
    """C5: the mean of the branch law; point at c = 1; uniform at c = 0."""
    if c >= 1.0:
        return s, True
    n = k * c / (1.0 - c)
    return (n * s + 1.0) / (n + 2.0), False


def branch_law(s, c, k=K_DEFAULT):
    """C5: the branch's Beta law (alpha, beta), None for a point (c = 1)."""
    if c >= 1.0:
        return None
    if c <= 0.0:
        return (1.0, 1.0)
    n = k * c / (1.0 - c)
    return (n * s + 1.0, n * (1.0 - s) + 1.0)


def atoms_of(t):
    """The atoms inside an antecedent (compounds unfolded)."""
    if isinstance(t, tuple) and t and t[0] in OPS:
        for x in t[1:]:
            yield from atoms_of(x)
    else:
        yield t


def parse_fact(line):
    """(: id atom (STV s c)) -> (id, atom tuple, s, c).  Fast path for the flat
    three-argument atom, the general parser otherwise."""
    p = line.split()
    if (len(p) == 8 and p[0] == "(:" and p[2][:1] == "(" and p[4][-1:] == ")" and p[5] == "(STV"
            and p[7][-2:] == "))" and "(" not in p[3] + p[4][:-1] + p[6] + p[7][:-2]):
        return p[1], (p[2][1:], p[3], p[4][:-1]), float(p[6]), float(p[7][:-2])
    t = parse(line)
    if len(t) != 4 or t[0] != ":":
        raise ValueError("not a fact: %r" % line[:80])
    s, c = stv(t[3])
    return t[1], t[2], s, c


class Rule:
    __slots__ = ("name", "ante", "concl", "m1", "pt1", "m0", "pt0", "idx", "law1", "law0", "free")

    def __init__(self, name, ante, concl, b1, b0, k, idx):
        self.name, self.ante, self.concl, self.idx = name, ante, concl, idx
        self.m1, self.pt1 = branch_mean(b1[0], b1[1], k)
        self.m0, self.pt0 = branch_mean(b0[0], b0[1], k)
        self.law1, self.law0 = branch_law(b1[0], b1[1], k), branch_law(b0[0], b0[1], k)
        self.free = frozenset()                    # branches a CTV states with confidence 0 (S4 route)

    def certain(self):
        """'alias', 'not', 'const1', 'const0' or None (a stochastic CPT)."""
        if not (self.pt1 and self.pt0) or self.m1 not in (0.0, 1.0) or self.m0 not in (0.0, 1.0):
            return None
        return {(1.0, 0.0): "alias", (0.0, 1.0): "not", (1.0, 1.0): "const1", (0.0, 0.0): "const0"}[(self.m1, self.m0)]


class Decline(Exception):
    def __init__(self, tag, detail=""):
        Exception.__init__(self, tag, detail)
        self.tag, self.detail = tag, detail


def _abstract(t, case):
    if isinstance(t, str):
        return "$t" if t == case else t
    return tuple(_abstract(x, case) for x in t)


def _abstract_id(fid, case):
    """A report id names its case as a suffix (cause-c1-t5): abstract it like the atom."""
    return fid[: -len(case)] + "$t" if fid.endswith(case) else fid


def atoms_flat(t):
    if isinstance(t, str):
        yield t
    else:
        for x in t:
            yield from atoms_flat(x)


# The flat one-case fact form, "(: id (pred arg case) (STV s c))", with single
# spaces and no parentheses inside a field.  A line it matches splits into
# exactly the tokens the per-line test in _index_add accepts; any other line
# takes the per-line path, so the index is the same either way.
_FLAT_LINE = re.compile(r"^(?:\(: ([^\s()]+) \(([^\s()]+) ([^\s()]+) ([^\s()]+)\) \(STV ([^\s()]+) ([^\s()]+)\)\)|.*)$", re.M)


class _CaseIndex:
    __slots__ = ("version", "n", "last", "text", "ids", "lines", "items", "other", "sig", "open", "bad", "render")

    def __init__(self, version):
        self.version, self.n, self.last, self.text, self.render = version, 0, None, [], None
        self.ids, self.lines, self.items, self.other = set(), {}, {}, []
        self.sig, self.open, self.bad = {}, set(), set()


class Kernel:
    """JointInfer over PLN statement text.  add_rules() once, tell() the facts
    of labelled cases as they arrive, ask(case facts, query atoms) per round."""

    def __init__(self, k=K_DEFAULT, fan=0, degcap=0, fanin_split=FANIN_SPLIT, stated_branch="shared", qmax=None, relevance=True,
                 budget=(BUDGET_WORK, BUDGET_TABLE), incremental=True, bounds=True):
        self.k, self.fan, self.degcap, self.fanin_split = k, fan, degcap, fanin_split
        self.budget = budget                      # S6: (W, table max) for jsg.Plan, or None
        if stated_branch not in ("shared", "local"):
            raise ValueError("stated_branch: shared | local")
        self.stated_branch = stated_branch          # C5 (shared, default) or master's reading (local)
        self.qmax = owners.QMAX if qmax is None else qmax
        self.rule_by_name = {}
        self.relevance, self._rel, self.qf_memo = relevance, None, {}
        self._finfo = None                        # jsg-integrate: observe_items filing table
        self.cidx = {}                            # S5: case -> _CaseIndex (insertion order = age)
        self.pver = {}                            # S5: atom pattern -> count version (rate slots)
        self.incremental = incremental            # S5: value edits re-run dirty ops only
        self.bounds = bounds                      # S4 route for unknown dependence / branches (Bounded)
        self.rules, self.by_pred, self.by_key, self.version = [], defaultdict(list), defaultdict(list), 0
        self.reports = {}                         # fact id -> (atom, s, c), told facts (other cases)
        self.hard = defaultdict(dict)             # atom[:-1] -> {case: value, or None on conflicting labels}
        self.npat = {}                            # atom[:-1] -> [n1, n0], kept up to date
        self.soft_told = 0
        self.plans, self.front, self.guards = {}, {}, {}
        self.t = defaultdict(float)               # seconds by step
        self.n = defaultdict(int)                 # counters
        self.declines = defaultdict(int)          # tag -> queries declined

    # ---- statements ----
    def add_rules(self, lines):
        t0 = time.perf_counter()
        for line in lines:
            t = parse(line)
            if len(t) != 4 or t[0] != ":" or not (isinstance(t[2], tuple) and t[2][0] == "Implication" and len(t[2]) == 3):
                raise ValueError("not a rule: %r" % line[:100])
            tv = t[3]
            if tv[0] == "CTV":
                b1, b0 = stv(tv[1]), stv(tv[2])
            else:                                  # a one-sided STV leaves P(C | not A) unstated: confidence 0
                b1, b0 = stv(tv), (0.5, 0.0)
            concl = t[2][2]
            if not isinstance(concl, tuple) or concl[0] in OPS:
                raise ValueError("conclusion is not an atom: %r" % line[:100])
            r = Rule(t[1], t[2][1], concl, b1, b0, self.k, len(self.rules))
            if tv[0] == "CTV":
                r.free = frozenset(b for b, (_, c) in ((1, b1), (0, b0)) if c <= 0.0)
            self.rules.append(r); self.rule_by_name[r.name] = r
            # index by (predicate, first argument) when the template fixes it, else by predicate
            if len(concl) > 1 and isinstance(concl[1], str) and not is_var(concl[1]):
                self.by_key[(concl[0], concl[1])].append(r)
            else:
                self.by_pred[concl[0]].append(r)
        self.version += 1
        self.close()
        if self.relevance:
            self._relevance()                     # template components and shapes: once per rule-set version
        self.t["rules"] += time.perf_counter() - t0

    def tell(self, lines):
        """Facts of labelled (other) cases: they feed the roots' population counts (C3).
        The case is an atom's last argument."""
        t0 = time.perf_counter()
        for line in lines:
            fid, atom, s, c = parse_fact(line)
            if fid in self.reports:
                continue
            self.reports[fid] = (atom, s, c)
            if c < 1.0 or s not in (0.0, 1.0):
                self.soft_told += 1                # a soft label gives no count; reported in the summary
                continue
            pat, case, v = atom[:-1], atom[-1], int(s)
            cases = self.hard[pat]
            old = cases.get(case, -1)
            if old == v or old is None:
                continue
            cnt = self.npat.setdefault(pat, [0, 0])
            self.pver[pat] = self.pver.get(pat, 0) + 1     # S5: the rate slot's version
            if old == -1:
                cases[case] = v; cnt[1 - v] += 1
            else:                                  # two labels of one case disagree: the case no longer counts
                cases[case] = None; cnt[1 - old] -= 1
        self.t["tell"] += time.perf_counter() - t0

    def root_law(self, pat, case=None):
        """C3 as a law: Beta(n1+1, n0+1) over the labelled cases other than ``case``."""
        n1, n0 = self.npat.get(pat, (0, 0))
        own = self.hard.get(pat, {}).get(case) if case is not None else None
        if own is not None:
            n1, n0 = n1 - own, n0 - (1 - own)
        return (n1 + 1.0, n0 + 1.0)

    def root_rate(self, pat, case=None):
        """C3: the mean of Beta(n1+1, n0+1) over the labelled cases other than ``case``."""
        n1, n0 = self.npat.get(pat, (0, 0))
        own = self.hard.get(pat, {}).get(case) if case is not None else None
        if own is not None:
            n1, n0 = n1 - own, n0 - (1 - own)
        return (n1 + 1.0) / (n1 + n0 + 2.0)

    def _shareable(self, o):
        """A rule owner is shared across its applications under C5 (default);
        under master's reading a stated link's branches are local."""
        return o[0] != "rule" or self.stated_branch == "shared"

    # ---- grounding and factor model (front-cache miss) ----
    def _ground(self, queries, ev_atoms):
        """Backward from the demanded atoms through the rule templates: each
        atom gets its one producer, or is a root, or is marked."""
        node, stack = {}, list(queries) + list(ev_atoms)
        while stack:
            a = stack.pop()
            if a in node:
                continue
            prods = []
            cands = self.by_pred.get(a[0], [])
            if len(a) > 1:
                cands = cands + self.by_key.get((a[0], a[1]), [])
            for r in cands:
                b = unify_atom(r.concl, a, {})
                if b is not None:
                    prods.append((r, b))
            if len(prods) > 1:
                antes = [subst(r.ante, b) for r, b in prods]
                antes = [g for g in antes if not any(is_var(x) for x in atoms_flat(g))]
                node[a] = ("multi-producer", ",".join(r.name for r, _ in prods), antes)
                for g in antes:
                    stack.extend(atoms_of(g))
                continue
            if not prods:
                node[a] = ("root", a[:-1]); continue
            r, b = prods[0]
            g = subst(r.ante, b)
            if any(is_var(x) for x in atoms_flat(g)):
                node[a] = ("unbound-variable", r.name); continue
            node[a] = ("rule", r, g)
            stack.extend(atoms_of(g))
        return node

    def _model(self, case, node, ev_hard, soft, queries):
        """Factor model of the grounded subgraph (C1-C5), then pruning to the
        components that hold an unobserved query."""
        var, busy, factors, bad, ties = {}, set(), [], {}, []
        names = []                                    # var -> abstracted term (first one bound to it)

        def new(t, path=""):
            names.append(show(_abstract(t, case)) + ("#" + path if path else "")); return len(names) - 1

        def term_var(t):
            v = var.get(t)
            if v is not None:
                return v
            if t in busy:
                raise Decline("cycle", show(t))
            busy.add(t)
            v = compound_var(t) if (isinstance(t, tuple) and t and t[0] in OPS) else atom_var(t)
            busy.discard(t); var[t] = v
            return v

        def atom_var(a):
            kind = node[a]
            if kind[0] == "rule":
                r, g = kind[1], kind[2]
                c = r.certain()
                if c == "alias":                       # certain link: the same bit
                    return term_var(g)
                if c == "not":
                    return term_var(("Not", g))
                v = new(a)
                if c is not None:                      # certain constant: C does not depend on A
                    factors.append(([v], [0.0, 1.0] if c == "const1" else [1.0, 0.0], "const", r.name, None))
                else:
                    p = term_var(g)
                    owner = None if (r.pt1 and r.pt0) else ("rule", r.name)
                    factors.append(([p, v], [1.0 - r.m0, r.m0, 1.0 - r.m1, r.m1], "cpt", r.name, owner))
                return v
            v = new(a)
            if kind[0] == "root":
                factors.append(([v], None, "root", kind[1], ("root", kind[1])))
            else:
                bad[v] = (kind[0], show(_abstract(a, case)))
                for g in (kind[2] if kind[0] == "multi-producer" else ()):
                    ties.append((v, term_var(g)))      # keeps the producers in the declined component
            return v

        def det(op, cs, v):
            k = len(cs); tab = []
            for w in range(2 ** k):
                bits = [(w >> (k - 1 - j)) & 1 for j in range(k)]
                val = all(bits) if op == "And" else any(bits)
                tab += [0.0, 1.0] if val else [1.0, 0.0]
            factors.append((cs + [v], tab, op.lower(), None, None))

        def compound_var(t):
            op, args = t[0], t[1:]
            if op == "Not":
                if len(args) != 1:
                    raise ValueError("Not takes one argument: %s" % show(t))
                c = term_var(args[0]); v = new(t)
                factors.append(([c, v], [0.0, 1.0, 1.0, 0.0], "not", None, None))
                return v
            cs = sorted(set(term_var(x) for x in args))     # And/Or are idempotent and commutative
            return combine(op, cs, t, "")

        def combine(op, cs, t, path):
            if len(cs) == 1:
                return cs[0]
            if len(cs) > self.fanin_split:                   # exact split: Or(a..z) = Or(Or(a..m), Or(n..z))
                h = len(cs) // 2
                cs = sorted({combine(op, cs[:h], t, path + "0"), combine(op, cs[h:], t, path + "1")})
            v = new(t, path); det(op, cs, v)
            return v

        obs, impossible = {}, False
        for a, val in ev_hard.items():
            v = term_var(a)
            if obs.get(v, val) != val:
                impossible = True
            obs[v] = val
        for fid, a, m in soft:
            v = term_var(a)
            factors.append(([v], [1.0 - m, m], "soft", (show(_abstract(a, case)), _abstract_id(fid, case)), None))
        qv = [term_var(q) for q in queries]
        return names, factors, bad, obs, qv, impossible, var, ties

    def _compile(self, case, ev_hard, soft, queries):
        """Ground, build, prune, key; reuse a cached plan with the same key."""
        t0 = time.perf_counter()
        node = self._ground(queries, list(ev_hard) + [a for _, a, _ in soft])
        names, factors, bad, obs, qv, _, var, ties = self._model(case, node, ev_hard, soft, queries)
        t1 = time.perf_counter(); self.t["ground"] += t1 - t0
        # components (union-find over factor scopes)
        parent = list(range(len(names)))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        for f in factors:
            r0 = find(f[0][0])
            for v in f[0][1:]:
                rv = find(v)
                if rv != r0:
                    parent[rv] = r0
        for v, w in ties:
            rv, rw = find(v), find(w)
            if rv != rw:
                parent[rw] = rv
        # S3: a shared owner couples every component that uses it (evidence in
        # one moves the owner's posterior and so the answers in another), so
        # components are joined through their owners before pruning.
        orep = {}
        for f in factors:
            o = f[4]
            if o is None or not self._shareable(o):
                continue
            r0, rr = find(f[0][0]), find(orep.setdefault(o, f[0][0]))
            if rr != r0:
                parent[r0] = rr
        keep_roots = {find(v) for v in qv if v not in obs}
        comp_bad, comp_owner = defaultdict(list), defaultdict(lambda: defaultdict(int))
        for v, why in bad.items():
            comp_bad[find(v)].append(why)
        for f in factors:
            if f[4] is not None:
                comp_owner[find(f[0][0])][f[4]] += 1
        declined = {}
        for c in keep_roots:
            if comp_bad[c]:
                declined[c] = (comp_bad[c][0][0], comp_bad[c][0][1])
            else:
                big = sorted(str(o) for o, n in comp_owner[c].items()
                             if n > 1 and self._shareable(o) and owners.nodes_for(n) > self.qmax)
                if big:                                    # the cost rule: too many Gauss nodes
                    declined[c] = ("owner-degree", big[0])
        live = keep_roots - set(declined)
        qown = {}                                          # shared owner -> uses (one latent per uncertain branch)
        for c in live:
            for o, n in comp_owner[c].items():
                if n > 1 and self._shareable(o):
                    qown[o] = n
        # Evidence in a dropped component cannot move a kept answer, but it can
        # have zero mass, and then nothing is defined.  Only a component with a
        # zero table entry can (roots and soft facts are strictly positive), so
        # those are compiled into a guard plan with no queries.
        gcomps = {find(v) for v in obs} - live - set(declined)
        zc = {find(f[0][0]) for f in factors if f[1] is not None and find(f[0][0]) in gcomps and min(f[1]) == 0.0}
        guard, gpos = self._guard(names, factors, obs, find, zc) if zc else (None, {})
        # canonical order (vars by name, factors by description), so that every
        # build with this key gives the same model, slot for slot
        kv = sorted((v for v in range(len(names)) if find(v) in live), key=lambda v: names[v])
        ren = {v: i for i, v in enumerate(kv)}

        def fdesc(f):
            tag = f[2] + ":" + (show(f[3]) if isinstance(f[3], tuple) else str(f[3] or ""))
            return tag + "|" + " ".join(names[v] for v in f[0])
        kf = sorted(((fdesc(f), f) for f in factors if find(f[0][0]) in live), key=lambda x: x[0])
        model = {"card": [2] * len(kv), "factors": [], "evidence": [], "queries": [], "pairs": []}
        # quadrature latents (owners.py): one per uncertain branch of a shared
        # owner, n = ceil((uses + 1) / 2) Gauss nodes; named and ordered canonically
        lat = {}
        for o in sorted(qown, key=str):
            n = owners.nodes_for(qown[o])
            if o[0] == "root":
                br = [("root", None)]
            else:
                r = self.rule_by_name[o[1]]
                br = [(b, law) for b, law in ((1, r.law1), (0, r.law0)) if law is not None]
            for b, law in br:
                nodes = owners.gauss_beta(law[0], law[1], n) if law is not None else None
                lat[(o, b)] = (len(model["card"]), n, nodes)
                model["card"].append(n)
        roots, softs, desc, qroots = [], {}, [], {}
        for fid, (d, f) in enumerate(kf):
            scope = [ren[v] for v in f[0]]
            tab = f[1] if f[1] is not None else [0.5, 0.5]
            o = f[4]
            if o in qown and f[2] == "root":
                L, n, _ = lat[(o, "root")]
                scope, tab = [L] + scope, [0.5] * (2 * n)
                qroots.setdefault(o, [None, [], n])[1].append(fid)
                d += "|L%d" % n
            elif o in qown:
                r = self.rule_by_name[o[1]]
                l1, l0 = lat.get((o, 1)), lat.get((o, 0))
                n1, n0 = (l1[1] if l1 else 1), (l0[1] if l0 else 1)
                tab = []
                for i1 in range(n1):
                    t1 = l1[2][0][i1] if l1 else r.m1
                    for i0 in range(n0):
                        t0 = l0[2][0][i0] if l0 else r.m0
                        tab += [1.0 - t0, t0, 1.0 - t1, t1]
                scope = ([l1[0]] if l1 else []) + ([l0[0]] if l0 else []) + scope
                d += "|L%d,%d" % (n1 if l1 else 0, n0 if l0 else 0)
            model["factors"].append({"vars": scope, "table": tab})
            if f[2] == "root" and o not in qown:
                roots.append((fid, f[3]))
            elif f[2] == "soft":
                softs[f[3]] = fid
            desc.append(d)
        for (o, b), (L, n, nodes) in sorted(lat.items(), key=lambda x: x[1][0]):
            if o[0] == "root":
                qroots[o][0] = len(model["factors"])
                model["factors"].append({"vars": [L], "table": [1.0 / n] * n})
            else:
                model["factors"].append({"vars": [L], "table": list(nodes[1])})
            desc.append("latent:%s:%s|%d" % (show(o[1]) if isinstance(o[1], tuple) else o[1], b, n))
        obsvars = sorted(ren[v] for v in obs if v in ren)
        opos = {v: i for i, v in enumerate(obsvars)}
        model["evidence"] = [[v, 0] for v in obsvars]
        qlist = sorted({ren[v] for v in qv if v in ren and v not in obs})
        model["queries"] = qlist
        qpos = {v: i for i, v in enumerate(qlist)}
        evkey = sorted(names[v] for v in obs if v in ren)
        qkey = sorted(names[ren_v] for ren_v in [kv[q] for q in qlist])
        text = "\n".join(desc) + "\n#E " + " ".join(evkey) + "\n#Q " + " ".join(qkey)
        key = hashlib.sha1(text.encode()).hexdigest()[:16]
        # how each query atom and each evidence atom reaches the plan (by abstracted atom)
        qmap, rcomp = {}, {}
        for q, v in zip(queries, qv):
            aq = _abstract(q, case)
            r = find(v)
            if v in obs:
                qmap[aq] = ("obs", v)
            elif r in declined:
                qmap[aq] = ("decline",) + declined[r]
            else:
                qmap[aq] = ("var", qpos[ren[v]])
                if self.bounds:                                # S4 route: structure only, values at ask time
                    ci = rcomp.get(r)
                    if ci is None:
                        cf = [f for f in factors if find(f[0][0]) == r]
                        ci = rcomp[r] = ({"vars": [u for u in range(len(names)) if find(u) == r], "factors": cf}
                                         if bounds_route.trigger(self, cf) else False)
                    if ci:
                        qmap[aq] = ("var", qpos[ren[v]], ci, v)
        emap = {}
        for a in ev_hard:
            v = var[a]
            emap[_abstract(a, case)] = (opos.get(ren.get(v, -1)), v, gpos.get(v))
        t2 = time.perf_counter(); self.t["prune_key"] += t2 - t1
        sh = self.plans.get(key)
        if sh is None:
            # S6 router: the planner refuses a shape over budget (plan-time work
            # sum |C| * (in + 1) > W, or a clique table > table_max states)
            # before allocating it; its queries are declined, route-tagged.
            budget_decline = None
            try:
                plan = jsg.Plan(model, self.fan, self.degcap, budget=self.budget) if kv else None
            except jsg.BudgetError as b:
                plan, budget_decline = None, (b.kind, b.detail)
                self.n["budget_declines"] += 1
            sh = {"key": key, "plan": plan, "budget": budget_decline, "roots": roots, "softs": softs, "nobs": len(obsvars),
                  "root_vals": {}, "root_stamp": {}, "obs_last": None, "qroots": [(v[0], v[1], o[1], v[2]) for o, v in sorted(qroots.items(), key=str)],
                  "stats": plan.stats() if plan else {}, "text": text}
            self.plans[key] = sh
            self.n["plans"] += 1
            self.t["plan"] += time.perf_counter() - t2
        else:
            self.n["plan_key_hits"] += 1
        if sh["budget"] is not None:
            qmap = {a: (("decline",) + sh["budget"] if m[0] == "var" else m) for a, m in qmap.items()}
        return {"shape": sh, "qmap": qmap, "emap": emap, "guard": guard}

    def _guard(self, names, factors, obs, find, zc):
        gv = sorted((v for v in range(len(names)) if find(v) in zc), key=lambda v: names[v])
        ren = {v: i for i, v in enumerate(gv)}
        gf = sorted(((f[2] + "|" + " ".join(names[v] for v in f[0]), f) for f in factors if find(f[0][0]) in zc), key=lambda x: x[0])
        ov = sorted(ren[v] for v in obs if v in ren)
        text = "\n".join(d for d, _ in gf) + "\n#E " + " ".join(names[gv[i]] for i in ov)
        key = hashlib.sha1(text.encode()).hexdigest()[:16]
        g = self.guards.get(key)
        if g is None:
            model = {"card": [2] * len(gv), "evidence": [[v, 0] for v in ov], "queries": [], "pairs": [],
                     "factors": [{"vars": [ren[v] for v in f[0]], "table": f[1] if f[1] is not None else [0.5, 0.5]} for _, f in gf]}
            g = {"plan": jsg.Plan(model, self.fan, self.degcap), "nobs": len(ov)}
            self.guards[key] = g; self.n["guards"] += 1
        pos = {gv[i]: k for k, i in enumerate(ov)}
        return g, pos

    # ---- per query ----
    # ---- template-level relevance (S3: the lures speed-up) ----
    def _relevance(self):
        """Components of the template graph, once per rule-set version:
        {atom[:-1] -> component id}, or None when the templates are not all
        single-case (an atom with another variable, or $t not last), where a
        case's ground graph need not be a copy of the template graph."""
        if self._rel is not None and self._rel[0] == self.version:
            return self._rel[1]
        parent = {}

        def find(x):
            while parent.setdefault(x, x) != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        comp = {}
        for r in self.rules:
            atoms = list(atoms_of(r.ante)) + [r.concl]
            if any(not isinstance(a, tuple) or len(a) < 2 or a[-1] != "$t"
                   or any(is_var(x) for x in atoms_flat(a[:-1])) for a in atoms):
                comp = None; break
            keys = [a[:-1] for a in atoms]
            r0 = find(keys[0])
            for k in keys[1:]:
                rk = find(k)
                if rk != r0:
                    parent[rk] = r0
        shape, local = {}, {}
        if comp is not None:
            comp = {k: find(k) for k in parent}
            # each component's support shape: its rules in statement order, atoms
            # numbered by first appearance, and which branch means are exactly 0
            # or 1.  Zero mass depends on nothing else (other entries are
            # positive), so components with equal shapes share guard results.
            parts, nloc = defaultdict(list), defaultdict(int)

            def lid(k):
                if k not in local:
                    c = comp[k]; local[k] = nloc[c]; nloc[c] += 1
                return local[k]

            def lt(t):
                if isinstance(t, tuple) and t and t[0] in OPS:
                    return "(" + t[0] + " " + " ".join(lt(x) for x in t[1:]) + ")"
                return str(lid(t[:-1]))
            zo = lambda m: str(m) if m in (0.0, 1.0) else "p"
            for r in self.rules:
                a = lt(r.ante)
                parts[comp[r.concl[:-1]]].append("%s>%d:%s,%s" % (a, lid(r.concl[:-1]), zo(r.m1), zo(r.m0)))
            shape = {c: ";".join(v) for c, v in parts.items()}
        self._shape, self._local = shape, local
        self._rel = (self.version, comp)
        self.qf_memo = {}
        return comp

    def _case_index(self, case, case_facts, rel):
        """S5 per-case component index: the case's fact lines split once by
        template component, {component: [(position, line)]}, plus each
        component's hard evidence and its guard signature.  The index is kept
        for the rule-set version and updated incrementally: a list that only
        grew since the last ask (the same list object, or an equal prefix) adds
        just its new lines; anything else rebuilds the index.  Position order
        is the text order, so the lines handed to the S2 path are unchanged.

        The reuse test compares the whole indexed prefix with the kernel's own
        copy of the lines (ix.text), never object identity: an edit in place,
        a removal or a reorder rebuilds.  Equal strings that are the same
        objects compare by pointer, so an unchanged list costs one pass."""
        ix = self.cidx.get(case)
        n = len(case_facts)
        if ix is not None and ix.version == self.version and ix.render is None:
            m = ix.n
            if n == m and case_facts == ix.text:
                self.n["index_hits"] += 1
                return ix
            if n > m and (m == 0 or case_facts[m - 1] == ix.last) and case_facts[:m] == ix.text:
                self.n["index_appends"] += 1
                self._index_add(ix, case_facts, m, rel, case)
                return ix
        ix = _CaseIndex(self.version)
        self.n["index_builds"] += 1
        self._index_add(ix, case_facts, 0, rel, case)
        self.cidx[case] = ix
        while len(self.cidx) > CASE_INDEX_MAX:              # oldest case first
            self.cidx.pop(next(iter(self.cidx)))
        return ix

    def _index_add(self, ix, case_facts, start, rel, case):
        loc, relget, shp, cp = self._local, rel.get, self._shape, case + ")"
        ids, lines, items, other = ix.ids, ix.lines, ix.items, ix.other
        touched = set()
        flat = self._flat_tokens(case_facts, start)
        for pos in range(start, len(case_facts)):
            line = case_facts[pos]
            if flat is not None:
                g = flat[pos - start]
                if g[0] and g[3] == case:                   # the flat form, tokens from the block regex
                    if g[0] in ids:
                        continue                          # C4: one report id gives one factor (the first)
                    ids.add(g[0])
                    k = (g[1], g[2])
                    c = relget(k, k)
                    lc = lines.get(c)
                    if lc is None:
                        lines[c] = [(pos, line)]
                    else:
                        lc.append((pos, line))
                    sv, cv = g[4], g[5]
                    if not (cv == "1" or float(cv) >= 1.0):
                        continue                          # soft: a strictly positive factor
                    if sv == "1" or sv == "0":
                        v = int(sv)
                    else:
                        f = float(sv)
                        if f not in (0.0, 1.0):
                            continue                      # soft
                        v = int(f)
                    it = items.get(c)
                    if it is None:
                        items[c] = [((loc.get(k, 0), v), line)]
                    else:
                        it.append(((loc.get(k, 0), v), line))
                    touched.add(c)
                    continue
            p = line.split()
            n = len(p)
            if n > 1 and p[0] == "(:":
                if p[1] in ids:
                    continue                              # C4: one report id gives one factor (the first)
                ids.add(p[1])
            if not (n == 8 and p[0] == "(:" and p[4] == cp and p[5] == "(STV" and p[2][:1] == "(" and p[7][-2:] == "))"):
                other.append((pos, line)); continue      # not the flat one-case form: the S2 path
            k = (p[2][1:], p[3])
            c = relget(k, k)
            lc = lines.get(c)
            if lc is None:
                lines[c] = [(pos, line)]
            else:
                lc.append((pos, line))
            sv, cv = p[6], p[7]
            if not (cv == "1))" or float(cv[:-2]) >= 1.0):
                continue                                  # soft: a strictly positive factor
            if sv == "1" or sv == "0":
                v = int(sv)
            else:
                f = float(sv)
                if f not in (0.0, 1.0):
                    continue                              # soft
                v = int(f)
            it = items.get(c)
            if it is None:
                items[c] = [((loc.get(k, 0), v), line)]
            else:
                it.append(((loc.get(k, 0), v), line))
            touched.add(c)
        for c in touched:                                 # new hard evidence: the verdict is open again
            it = items[c]
            ix.sig[c] = (shp.get(c, "free"), (it[0][0],) if len(it) == 1 else tuple(sorted(x[0] for x in it)))
            ix.bad.discard(c); ix.open.add(c)
        ix.n = len(case_facts)
        ix.last = case_facts[-1] if case_facts else None
        if start == 0:
            ix.text = list(case_facts)
        else:
            ix.text.extend(case_facts[start:])

    @staticmethod
    def _flat_tokens(case_facts, start):
        """Tokens of case_facts[start:] from one regex pass over the joined
        block: per line (id, pred, arg, case, s, c), or all "" when the line
        is not in the flat form.  None when a line holds a newline (the
        matches would not line up with the lines): the per-line path then."""
        if len(case_facts) - start < 2:
            return None
        g = _FLAT_LINE.findall("\n".join(case_facts[start:] if start else case_facts))
        return g if len(g) == len(case_facts) - start else None

    def observe(self, case, lines):
        """S5 fixes: index a case's fact lines when they arrive.  The kernel
        keeps its own copy, so ask(None, queries, case) then answers from it
        without a reuse test on the query path.  A later observe of the same
        case with more lines adds them; anything else rebuilds.  Returns the
        number of lines indexed for the case."""
        rel = self._relevance() if self.relevance else None
        if rel is None:
            ix = _CaseIndex(self.version)
            ix.text, ix.n = list(lines), len(lines)
            self.cidx[case] = ix
        else:
            t0 = time.perf_counter()
            ix = self._case_index(case, lines, rel)
            t1 = time.perf_counter()
            self._settle(ix, (), case)
            self.t["observe"] += t1 - t0
            self.t["observe_guard"] += time.perf_counter() - t1
        return len(lines)

    def observe_items(self, case, items, render):
        """jsg-integrate: index a case's hard evidence handed in as structured
        items, not text.  items: (pred, subj, value) in report order, value
        True/False or 1/0 (a hard fact, confidence 1); render(pred, subj, case,
        value) gives the fact line the caller would have written.  Each item
        is filed by one lookup of its (pred, subj) in the template components;
        lines are rendered only when a query's component or an open zero-mass
        verdict needs them, so answers are those of observe(case, lines) on the
        rendered lines.  A repeated (pred, subj) keeps the first item (C4).
        Always rebuilds the case's index, and ask(list) on a case indexed from
        items always rebuilds from its own lines."""
        rel = self._relevance() if self.relevance else None
        if rel is None:
            return self.observe(case, [render(p, a, case, v) for p, a, v in items])
        t0 = time.perf_counter()
        fi = self._fileinfo()
        ix = _CaseIndex(self.version)
        ix.render = render
        lines, it, seen = ix.lines, ix.items, ix.ids
        pos = 0
        for p, a, v in items:
            k = (p, a)
            if k in seen:
                continue
            seen.add(k)
            f = fi.get(k)
            if f is None:
                f = (k, 0)
            c = f[0]
            v = 1 if v else 0
            e = (pos, k, v)
            lc = lines.get(c)
            if lc is None:
                lines[c] = [e]; it[c] = [((f[1], v), e)]
            else:
                lc.append(e); it[c].append(((f[1], v), e))
            pos += 1
        shp = self._shape
        for c, x in it.items():
            ix.sig[c] = (shp.get(c, "free"), (x[0][0],) if len(x) == 1 else tuple(sorted(y[0] for y in x)))
        ix.open.update(it)
        ix.n = pos
        self.n["index_builds_items"] += 1
        self.cidx.pop(case, None)
        self.cidx[case] = ix
        while len(self.cidx) > CASE_INDEX_MAX:              # oldest case first
            self.cidx.pop(next(iter(self.cidx)))
        t1 = time.perf_counter()
        self._settle(ix, (), case)
        self.t["observe"] += t1 - t0
        self.t["observe_guard"] += time.perf_counter() - t1
        return pos

    def _fileinfo(self):
        """{(pred, subj): (component, local index)} for the rule-set version."""
        f = self._finfo
        if f is None or f[0] != self.version:
            loc = self._local
            f = self._finfo = (self.version, {k: (c, loc.get(k, 0)) for k, c in self._rel[1].items()})
        return f[1]

    @staticmethod
    def _rendered(ix, entries, case):
        """Fact lines of index entries filed by observe_items: (pos, (pred, subj), value)."""
        r = ix.render
        return [r(e[1][0], e[1][1], case, e[2]) for e in entries]

    def _settle(self, ix, qc, case):
        """Decide the open zero-mass verdicts of the case's components outside
        qc (the query's components), from the memo or by one guarded build;
        True when one of them makes the evidence impossible.  ask() calls it
        with its query components; observe() with none, so the verdicts are
        settled when the facts arrive (a verdict depends only on the
        component's hard evidence, so settling it early changes no answer)."""
        bad = any(c not in qc for c in ix.bad)
        miss, seen, memo = [], set(), self.qf_memo
        if not bad and ix.open:
            for c in list(ix.open):
                if c in qc:
                    continue
                ok = memo.get(ix.sig[c])
                if ok is None:
                    if ix.sig[c] not in seen:
                        seen.add(ix.sig[c]); miss.append((ix.sig[c], ix.items[c]))
                    continue
                ix.open.discard(c)
                if not ok:
                    ix.bad.add(c); bad = True
        self.n["qf_open_checked"] += len(miss)
        if miss and not bad:
            # one guarded build for all new (component, evidence) pairs; only
            # when that evidence is impossible are they decided one by one
            if ix.render is not None:                   # filed by observe_items: render these lines only
                miss = [(key, [(None, ln) for ln in self._rendered(ix, [x[1] for x in items], case)]) for key, items in miss]
            if self._possible([x[1] for _, items in miss for x in items], case):
                for key, _ in miss:
                    self.qf_memo[key] = True
            else:
                for key, items in miss:
                    ok = self.qf_memo[key] = self._possible([x[1] for x in items], case)
                    bad = bad or not ok
            self.n["qf_guard_builds"] += 1
            for c in list(ix.open):                      # settle the verdicts just decided
                ok = memo.get(ix.sig[c])
                if ok is not None and c not in qc:
                    ix.open.discard(c)
                    if not ok:
                        ix.bad.add(c)
        return bad

    def _possible(self, lines, case):
        """Is the evidence of one query-free template component possible?
        Built and guarded by the S2 path (_ask_core with no queries)."""
        self._ask_core(lines, [], case)
        return not self._last_conflict

    def ask(self, case_facts, queries, case=None):
        """case_facts: fact lines of the asked case (its evidence); queries: ground
        atoms (text or tuples), all of one case (their last argument).
        Returns {atom tuple: ("point", p) | ("decline", tag, detail) | ("impossible",)}.

        Template-level relevance: every template is single-case, so a case's
        ground graph is a copy of the template graph and each ground component
        lies inside one template component.  Facts in a template component that
        holds no query are set aside before parsing (by their first two
        tokens): such a component factors out of P(q | e) (C1), so the answer
        is unchanged.  What it can still do is make the evidence impossible
        (zero mass, through zero CPT entries, certain links or conflicting
        labels).  Zero mass depends only on which entries are zero -- root
        rates (Laplace) and soft facts are strictly positive -- so it is decided
        once per (component, hard evidence values) and remembered for the
        rule-set version.  Answers are byte-identical to the S2 path."""
        queries = [parse(q) if isinstance(q, str) else tuple(q) for q in queries]
        if case is None:
            case = queries[0][-1]
        if case_facts is None:                           # S5 fixes: the lines given to observe(case, ...)
            ox = self.cidx.get(case)
            if ox is None:
                raise KeyError("ask(None, ...): case %r was not observed" % (case,))
            case_facts = ox.text
        rel = self._relevance() if (self.relevance and queries) else None
        if rel is None:
            return self._ask_core(case_facts, queries, case)
        t0 = time.perf_counter()
        qc = set()
        for q in queries:
            k = q[:-1]
            qc.add(rel.get(k, k))
        ix = self.cidx.get(case)
        if ix is None or ix.version != self.version or case_facts is not ix.text:
            ix = self._case_index(case, case_facts, rel)
        # the query's components' lines and the lines outside the flat form, in text order
        groups = [g for g in [ix.other] + [ix.lines.get(c) for c in qc] if g]
        if not groups:
            keep = []
        elif ix.render is not None:                     # filed by observe_items: render the query's lines
            keep = self._rendered(ix, groups[0] if len(groups) == 1 else heapq.merge(*groups), case)
        elif len(groups) == 1:
            keep = [x[1] for x in groups[0]]
        else:
            keep = [x[1] for x in heapq.merge(*groups)]
        # query-free components: only their hard evidence matters (zero mass);
        # each component's verdict is kept on the index, so a query touches
        # only the components whose verdict is still open
        bad = self._settle(ix, qc, case)
        self.n["facts_set_aside"] += ix.n - len(keep)     # lines not handed to the S2 path
        self.t["relevance"] += time.perf_counter() - t0
        ans = self._ask_core(keep, queries, case)
        if bad:
            for q, a in ans.items():
                if a[0] != "decline":
                    ans[q] = ("impossible",)
                    if a[0] != "impossible":
                        self.declines["evidence-impossible"] += 1
            self.n["guard_impossible"] += 1
        return ans

    def _ask_core(self, case_facts, queries, case):
        """The S2 path: parse every fact, front cache, compile, guard, evaluate."""
        t0 = time.perf_counter()

        def ab(a):
            return a[:-1] + ("$t",) if a[-1] == case and all(isinstance(x, str) for x in a) else _abstract(a, case)
        ev_hard, soft, ids, conflict, stated = {}, [], set(), False, {}
        for line in case_facts:
            fid, atom, s, c = parse_fact(line)
            if fid in ids:
                continue                                 # C4: one report id gives one factor
            ids.add(fid)
            if c >= 1.0 and s in (0.0, 1.0):
                if ev_hard.setdefault(atom, int(s)) != int(s):
                    conflict = True
            else:
                soft.append((fid, atom, branch_mean(s, c, self.k)[0]))
                if c >= 1.0:
                    stated[(fid, atom)] = s              # a stated marginal (S4 route reads it exactly)
        akey = (self.version, frozenset(ab(a) for a in ev_hard),
                frozenset((ab(a), _abstract_id(f, case)) for f, a, _ in soft), frozenset(ab(q) for q in queries))
        t1 = time.perf_counter(); self.t["parse"] += t1 - t0
        entry = self.front.get(akey)
        if entry is None:
            self.n["front_miss"] += 1
            try:
                entry = self._compile(case, ev_hard, soft, queries)
            except Decline as d:                          # a cycle: nothing about this graph is answered
                entry = {"shape": None, "qmap": {ab(q): ("decline", d.tag, d.detail) for q in queries}, "emap": {}}
            self.front[akey] = entry
        else:
            self.n["front_hit"] += 1
        t2 = time.perf_counter()
        sh = entry["shape"]
        out, byvar = None, {}
        if sh is not None:
            obsvals = [0] * sh["nobs"]
            g = entry.get("guard")
            gvals = [0] * g["nobs"] if g else None
            for a, val in ev_hard.items():
                pos, v, gp = entry["emap"][ab(a)]
                if byvar.setdefault(v, val) != val:
                    conflict = True
                if pos is not None:
                    obsvals[pos] = val
                if gp is not None:
                    gvals[gp] = val
            if g and not conflict and g["plan"].run(gvals).get("impossible"):
                conflict = True
                self.n["guard_impossible"] += 1
            plan = sh["plan"]
            if plan is not None and not conflict:
                # S5 version slots: a root slot is stamped with its pattern's
                # count version and the asked case's own label (C3 leaves it
                # out), so an unchanged rate costs two lookups and no edit
                rv, pver, hard = sh["root_vals"], self.pver, self.hard
                for fid, pat in sh["roots"]:
                    hp = hard.get(pat)
                    stamp = (pver.get(pat, 0), hp.get(case) if hp else None)
                    if sh["root_stamp"].get(fid) == stamp:
                        continue
                    sh["root_stamp"][fid] = stamp
                    r = self.root_rate(pat, case)
                    if rv.get(fid) != r:
                        plan.set_factor(fid, [1.0 - r, r]); rv[fid] = r
                        self.n["slot_edits"] += 1
                for pfid, ufids, pat, n in sh["qroots"]:       # a shared root owner: its law's Gauss rule
                    hp = hard.get(pat)
                    stamp = (pver.get(pat, 0), hp.get(case) if hp else None)
                    if sh["root_stamp"].get(pfid) == stamp:
                        continue
                    sh["root_stamp"][pfid] = stamp
                    law = self.root_law(pat, case)
                    if rv.get(pfid) != law:
                        th, w = owners.gauss_beta(law[0], law[1], n)
                        plan.set_factor(pfid, w)
                        tab = [x for t in th for x in (1.0 - t, t)]
                        for u in ufids:
                            plan.set_factor(u, tab)
                        rv[pfid] = law
                        self.n["slot_edits"] += 1
                for f, a, m in soft:                            # fact slots: edit only a changed likelihood
                    fid = sh["softs"].get((show(ab(a)), _abstract_id(f, case)))
                    if fid is not None and rv.get(("soft", fid)) != m:
                        plan.set_factor(fid, [1.0 - m, m]); rv[("soft", fid)] = m
                        self.n["slot_edits"] += 1
                # S5: a value edit re-runs only its dirty ops; the first run of a
                # plan (or of a new shape) is a full run
                last = sh["obs_last"]
                if last is None or not self.incremental:
                    out = plan.run(obsvals)
                else:
                    for i, v in enumerate(obsvals):
                        if last[i] != v:
                            plan.set_obs(i, v)
                    out = plan.run_dirty()
                    self.n["dirty_ops"] += out["ndirty"]
                sh["obs_last"] = obsvals
                self.n["evals"] += 1
        t3 = time.perf_counter(); self.t["eval"] += t3 - t2
        answers, softvals = {}, None
        for q in queries:
            mq = entry["qmap"][ab(q)]
            if mq[0] == "decline":
                answers[q] = mq; self.declines[mq[1]] += 1
            elif conflict or (out is not None and out.get("impossible")):
                answers[q] = ("impossible",); self.declines["evidence-impossible"] += 1
            elif mq[0] == "obs":
                answers[q] = ("point", float(byvar[mq[1]]))
            else:
                answers[q] = ("point", out["marg"][sh["plan"].queries[mq[1]]][1])
                if len(mq) > 2:                                  # S4 route (bounds_route.py)
                    if softvals is None:
                        softvals = {(show(ab(a)), _abstract_id(f, case)): (m, Fraction(repr(stated[(f, a)])) if (f, a) in stated else None)
                                    for f, a, m in soft}
                    b = bounds_route.answer(self, mq[2], mq[3], answers[q][1], byvar, softvals, case)
                    if b is not None:
                        answers[q] = b
                        if b[0] == "decline":
                            self.declines[b[1]] += 1
        self.n["queries"] += len(queries)
        self._last_conflict = conflict or (out is not None and bool(out.get("impossible")))
        self.t["answer"] += time.perf_counter() - t3
        return answers

    # ---- S3: strength and master's confidence (uncached) ----
    def stv(self, case_facts, queries, case=None, scope="component"):
        """(S, V, confidence) per query, as master's event_node_answer: every
        uncertain parameter (a root's population law Beta(n1+1, n0+1), a c < 1
        branch) is an owner, integrated by owners.py (Gauss latents; per-grid
        or doubled model for E[N^2], E[NZ], E[Z^2]).  scope="component": the
        query's component (joined through shared owners), as master's discovery
        reaches it; scope="graph": every grounded component with a query or
        evidence.  Returns {atom: ("stv", S, V, conf) | ("decline", tag, detail)
        | ("impossible",)}.  Not cached: one model per call."""
        queries = [parse(q) if isinstance(q, str) else tuple(q) for q in queries]
        if case is None:
            case = queries[0][-1]
        ev_hard, soft, ids = {}, [], set()
        for line in case_facts:
            fid, atom, s_, c_ = parse_fact(line)
            if fid in ids:
                continue
            ids.add(fid)
            if c_ >= 1.0 and s_ in (0.0, 1.0):
                if ev_hard.setdefault(atom, int(s_)) != int(s_):
                    return {q: ("impossible",) for q in queries}
            else:
                soft.append((fid, atom, branch_mean(s_, c_, self.k)[0]))
        try:
            node = self._ground(queries, list(ev_hard) + [a for _, a, _ in soft])
            names, factors, bad, obs, qv, impossible, var, ties = self._model(case, node, ev_hard, soft, queries)
        except Decline as d:
            return {q: ("decline", d.tag, d.detail) for q in queries}
        if impossible:
            return {q: ("impossible",) for q in queries}
        parent = list(range(len(names)))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra
        orep = {}
        for f in factors:
            for v in f[0][1:]:
                union(f[0][0], v)
            if f[4] is not None and self._shareable(f[4]):
                union(orep.setdefault(f[4], f[0][0]), f[0][0])
        for v, w in ties:
            union(v, w)
        out = {}
        for q, qvar in zip(queries, qv):
            if qvar in obs:
                out[q] = ("stv", float(obs[qvar]), 0.0, 1.0); continue
            rq = find(qvar)
            if any(find(v) == rq for v in bad):
                why = next(bad[v] for v in bad if find(v) == rq)
                out[q] = ("decline",) + tuple(why); continue
            if scope == "graph":
                comps = {find(v) for v in list(obs) + [qvar]} | {find(f[0][0]) for f in factors if f[2] == "soft"}
            else:
                comps = {rq}
            vs = sorted(v for v in range(len(names)) if find(v) in comps)
            ren = {v: i for i, v in enumerate(vs)}
            olaws, oix = [], {}

            def own(key, law):
                if key not in oix:
                    oix[key] = len(olaws); olaws.append(list(law))
                return oix[key]
            model = {"card": [2] * len(vs), "factors": [], "owners": olaws,
                     "evidence": [[ren[v], x] for v, x in sorted(obs.items()) if v in ren]}
            for fi, f in enumerate(factors):
                if find(f[0][0]) not in comps:
                    continue
                scope_ = [ren[v] for v in f[0]]
                if f[2] == "root":
                    k = own(("root", f[3], fi), self.root_law(f[3], case))
                    tab = ["1-t%d" % k, "t%d" % k]
                elif f[2] == "cpt" and f[4] is not None:
                    r = self.rule_by_name[f[4][1]]
                    tab = list(f[1])
                    for b, law, j in ((0, r.law0, 0), (1, r.law1, 2)):
                        if law is not None:
                            key = ("rule", r.name, b) if self._shareable(f[4]) else ("rule", r.name, b, fi)
                            k = own(key, law)
                            tab[j], tab[j + 1] = "1-t%d" % k, "t%d" % k
                else:
                    tab = list(f[1])
                model["factors"].append({"vars": scope_, "table": tab})
            try:
                a = owners.evaluate_owner_model(model, ren[qvar], True, self.k, self.qmax)
            except owners.OwnerDecline as d:
                out[q] = ("decline", d.tag, d.detail); continue
            out[q] = ("impossible",) if a.get("impossible") else ("stv", a["S"], a["V"], a["confidence"])
        return out

    def summary(self):
        shapes = [s for s in self.plans.values() if s["plan"] is not None]
        return {"plans": self.n["plans"], "plan_key_hits": self.n["plan_key_hits"], "front_miss": self.n["front_miss"],
                "front_hit": self.n["front_hit"], "evals": self.n["evals"], "queries": self.n["queries"],
                "guards": self.n["guards"], "guard_impossible": self.n["guard_impossible"],
                "max_guard_vars": max([len(g["plan"].card) for g in self.guards.values()] or [0]),
                "declines": dict(self.declines), "soft_labels_ignored": self.soft_told,
                "max_clique_vars": max([s["stats"]["max_clique_vars"] for s in shapes] or [0]),
                "max_hidden": max([s["stats"]["nhidden"] for s in shapes] or [0]),
                "max_work_units": max([s["stats"]["work_units"] for s in shapes] or [0]),
                "seconds": {k: round(v, 6) for k, v in self.t.items()}}

    def close(self):
        for sh in self.plans.values():
            if sh["plan"] is not None:
                sh["plan"].close()
        for g in self.guards.values():
            g["plan"].close()
        self.plans.clear(); self.front.clear(); self.guards.clear()
