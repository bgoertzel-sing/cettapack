"""Exact rational oracle for the true strength range of a mixed pln_kernel3 DAG under unknown dependence.
Independent of the kernel's interval code (tvi3.h): it never reads lo/hi. It builds the joint worlds of the DAG's
base events and solves exact linear programs over them (fractions.Fraction, two-phase simplex, Bland's rule).

Semantics (docs/PLN_INTERVAL_ANDOR.md, "Where soundness holds"):
- L: an atom; its marginal is s (exactly, as the double) if c > 0, free if c = 0.
- A, I: conjunction; B, J, O: disjunction (O of no child = false); G: complement. Children are events.
- M, N, C, V, W: a rule event B with P(B | premise) = p and P(B | not premise) = n, each fixed only if its confidence
  is > 0 and 0 <= s <= 1 (else free). C, V, W derive (p, n) from their constant parameters (IMPLCTV, INV).
- R: a number, the revision fold of the children's values with MERGE's weights (c2n of the confidences, as doubles).
  X: the value of the child with the highest confidence (first wins). P: OrProjection f(e, d) = clip((e-d)/(1-d)),
  0 if d >= 1. K: P(x and e) / P(e).
- A number used where an event is needed (child of an event op) is a fresh event whose probability equals the
  number, with unknown dependence on everything else. An empty node (V/W with an inconsistent inversion, G of an
  empty node) used as a child is a fresh event with a free probability.
This is the widest of the readings (a fresh event can also be coupled as the same event as its child), so an interval
that contains this range also contains the range under narrower readings.
The confidences (for R's weights and X's selection) and emptiness are taken from the kernel's default-path point
output (bit-exact formulas, not interval code); the C/V/W branch constants are recomputed here.
K must be a root (not consumed). At most one P may be consumed by another op; such a DAG is solved for a grid of
fixed values v of that P (each optimum is re-checked as a real model), which gives an inner approximation of the
true range: still exact rationals, and any value outside the kernel's interval is a real counterexample."""
from fractions import Fraction as F
import itertools

# ---------- exact simplex: maximize c.x  s.t. rows (a, sense, b), x >= 0 ----------
def _pivot(T, r, c):
    pr = T[r]; pv = pr[c]
    if pv != 1: T[r] = pr = [x / pv for x in pr]
    for i, row in enumerate(T):
        if i != r and row[c] != 0:
            f = row[c]; T[i] = [a - f * b for a, b in zip(row, pr)]

def _run(T, basis, obj, allowed):
    m = len(T); n = len(obj)
    while True:
        cb = [obj[b] for b in basis]; enter = None
        for j in range(n):
            if not allowed[j] or j in basis: continue
            rj = obj[j]
            for i in range(m):
                if T[i][j] != 0 and cb[i] != 0: rj -= cb[i] * T[i][j]
            if rj > 0: enter = j; break
        if enter is None: return 'opt'
        best = None
        for i in range(m):
            a = T[i][enter]
            if a > 0:
                ratio = T[i][-1] / a
                if best is None or ratio < best[0] or (ratio == best[0] and basis[i] < basis[best[1]]): best = (ratio, i)
        if best is None: return 'unbounded'
        _pivot(T, best[1], enter); basis[best[1]] = enter

def lp_max(rows, c):
    """rows: list of (coeffs list, '=' | '<=', rhs). Returns (status, value, x)."""
    n0 = len(c); eq = []
    nsl = sum(1 for r in rows if r[1] == '<='); k = 0
    for a, sense, b in rows:
        a = [F(x) for x in a] + [F(0)] * nsl
        if sense == '<=': a[n0 + k] = F(1); k += 1
        b = F(b)
        if b < 0: a = [-x for x in a]; b = -b
        eq.append((a, b))
    n = n0 + nsl; m = len(eq)
    T = [a + [F(1) if i == j else F(0) for j in range(m)] + [b] for i, (a, b) in enumerate(eq)]
    basis = [n + i for i in range(m)]
    obj1 = [F(0)] * n + [F(-1)] * m
    _run(T, basis, obj1, [True] * (n + m))
    if sum(T[i][-1] for i in range(m) if basis[i] >= n) != 0: return 'infeasible', None, None
    for i in range(m):  # drive artificials out
        if basis[i] >= n:
            for j in range(n):
                if T[i][j] != 0 and j not in basis: _pivot(T, i, j); basis[i] = j; break
    keep = [i for i in range(m) if basis[i] < n]
    T = [T[i][:n] + [T[i][-1]] for i in keep]; basis = [basis[i] for i in keep]
    obj = [F(x) for x in c] + [F(0)] * nsl
    st = _run(T, basis, obj, [True] * n)
    if st != 'opt': return st, None, None
    x = [F(0)] * n
    for i, b in enumerate(basis): x[b] = T[i][-1]
    return 'opt', sum(obj[j] * x[j] for j in range(n)), x[:n0]

def lp_range(rows, c):
    s1, hi, xh = lp_max(rows, c); s2, lo, xl = lp_max(rows, [-x for x in c])
    if s1 != 'opt' or s2 != 'opt': return None
    return -lo, hi, xl, xh

def ratio_range(rows, num, den):
    """min/max of num.x / den.x over {rows, x >= 0, den.x > 0} by Charnes-Cooper (y = t x). None if den.x = 0 always."""
    n = len(num)
    cc = [(list(a) + [-F(b)], '=' if s == '=' else '<=', 0) for a, s, b in rows] + [(list(den) + [F(0)], '=', 1)]
    s1, hi, y1 = lp_max(cc, list(num) + [F(0)]); s2, lo, y2 = lp_max(cc, [-x for x in num] + [F(0)])
    if s1 == 'infeasible' or s2 == 'infeasible': return None
    # unbounded: the ratio is unbounded on that side (P's (e-d)/(1-d) as d -> 1 with e < d); the clip handles it
    return (float('-inf') if s2 == 'unbounded' else -lo), (float('inf') if s1 == 'unbounded' else hi)

# ---------- the DAG's point-path constants (tv_formulas; doubles, as the op's definition) ----------
def c2n(c): return (c * 800) / (1 - min(c, 0.9999))
def neg_branch_s(sa, sb, sba): return sb if sa >= 1.0 else max(0.0, min(1.0, (sb - (sa * sba)) / (1.0 - sa)))
def implctv(a, b, i): return (i, (neg_branch_s(a[0], b[0], i[0]), 0.25 * min(a[1], min(b[1], i[1]))))
def inv_consistent(sa, sb, sab):
    if sa <= 0.0 or sb <= 0.0: return False
    return max(0.0, ((sa + sb) - 1.0) / sa) <= sab and sab <= min(1.0, sb / sa)
def inv(a, b, pos):
    """Returns ((ps, pc>0?), (ns, nc>0?)) or None (empty). Only s and whether c > 0 matter here."""
    if b[0] <= 0.0 or b[0] >= 1.0: return ((0.0, 0.0), (0.0, 0.0))
    if a[0] > 0.0 and not inv_consistent(a[0], b[0], pos[0]): return None
    sp = min(1.0, (pos[0] * a[0]) / b[0]); sn = min(1.0, ((1.0 - pos[0]) * a[0]) / (1.0 - b[0]))
    return ((sp, 1.0), (sn, 1.0))  # conf_from_var is >= 1e-6 > 0

def parse_dag(text):
    nodes = {}; q = []
    toks = text.split('\n'); n = int(toks[0].split()[1])
    for ln in toks[1:]:
        t = ln.split()
        if not t: continue
        if t[0] == 'Q': q += [int(x) for x in t[3:]]; continue
        op, i = t[0], int(t[1]); a = t[2:]
        if op == 'L': nodes[i] = (op, [], [float(a[0]), float(a[1])])
        elif op in 'CW': nodes[i] = (op, [int(a[0])], [float(x) for x in a[1:7]])
        elif op == 'V': nodes[i] = (op, [int(a[0])], [float(x) for x in a[1:9]])
        elif op in 'MN': nodes[i] = (op, [int(a[0])], [float(x) for x in a[1:5]])
        elif op == 'P': nodes[i] = (op, [int(a[0]), int(a[1])], [])
        else: k = int(a[0]); nodes[i] = (op, [int(x) for x in a[1:1 + k]], [])
    return n, nodes, q

def branches(op, p):
    """(P, N) branch TVs of a rule node, or None if empty."""
    if op in 'MN': return (p[0], p[1]), (p[2], p[3])
    if op == 'C': return implctv((p[0], p[1]), (p[2], p[3]), (p[4], p[5]))
    if op == 'V': return inv((p[0], p[1]), (p[2], p[3]), (p[4], p[5]))
    if op == 'W': pos, _ = implctv((p[0], p[1]), (p[2], p[3]), (p[4], p[5])); return inv((p[0], p[1]), (p[2], p[3]), pos)

EVENT = set('LAIBJOGMNCVW'); NUMERIC = set('RXPK')

class Model:
    """Base events -> worlds; every node -> an indicator (events) or a linear form over worlds (numbers)."""
    def __init__(self, n, nodes, conf, empty, pfix=None):
        self.nodes, self.conf, self.empty = nodes, conf, empty
        cons = {i: set() for i in nodes}  # who consumes i, as event or as number
        for i, (op, ch, _) in nodes.items():
            for c in ch: cons[c].add('ev' if op in EVENT or op == 'K' else 'num')
        self.var = {}; nb = 0
        for i in sorted(nodes):
            op = nodes[i][0]
            if empty.get(i): 
                if cons[i]: self.var[i] = nb; nb += 1  # free fresh event
            elif op == 'L' or op in 'MNCVW': self.var[i] = nb; nb += 1
            elif op in NUMERIC and 'ev' in cons[i]: self.var[i] = nb; nb += 1  # fresh event, P = value
        self.nb = nb; self.W = list(itertools.product((0, 1), repeat=nb)); self.pfix = pfix or {}
        self.ind = {}; self.form = {}; self.rows = [([F(1)] * len(self.W), '=', 1)]
        for i in sorted(nodes): self._node(i)
    def _ev(self, c):
        """indicator tuple of child c used as an event."""
        if self.empty.get(c) or self.nodes[c][0] in NUMERIC: v = self.var[c]; return tuple(w[v] for w in self.W)
        return self.ind[c]
    def _num(self, c):
        if self.empty.get(c): v = self.var[c]; return [F(w[v]) for w in self.W]
        return self.form[c]  # None: depends on a consumed P that is not fixed in this model
    def _node(self, i):
        op, ch, p = self.nodes[i]; W = self.W
        if self.empty.get(i): return
        if op == 'L':
            v = self.var[i]; ind = tuple(w[v] for w in W)
            if p[1] > 0: self.rows.append(([F(x) for x in ind], '=', F(p[0])))
        elif op in 'AI': ind = tuple(int(all(e)) for e in zip(*[self._ev(c) for c in ch]))
        elif op in 'BJO': ind = tuple(int(any(e)) for e in zip(*[self._ev(c) for c in ch])) if ch else tuple(0 for _ in W)
        elif op == 'G': ind = tuple(1 - x for x in self._ev(ch[0]))
        elif op in 'MNCVW':
            v = self.var[i]; ind = tuple(w[v] for w in W); E = self._ev(ch[0]); (ps, pc), (ns, nc) = branches(op, p)
            if pc > 0 and 0.0 <= ps <= 1.0: self.rows.append(([F(r * e) - F(ps) * e for r, e in zip(ind, E)], '=', 0))
            if nc > 0 and 0.0 <= ns <= 1.0: self.rows.append(([F(r * (1 - e)) - F(ns) * (1 - e) for r, e in zip(ind, E)], '=', 0))
        else: ind = None
        if ind is not None: self.ind[i] = ind; self.form[i] = [F(x) for x in ind]; return
        if op in 'RX' and any(self._num(c) is None for c in ch): self.form[i] = None
        elif op == 'R':
            f = self._num(ch[0]); rc = self.conf[ch[0]]
            for c in ch[1:]:
                g = self._num(c); bc = self.conf[c]; n1, n2 = c2n(rc), c2n(bc); cs = n1 + n2
                if cs <= 0.0: f = [(a + b) / 2 for a, b in zip(f, g)]; rc = 0.0
                else:
                    w1, w2, den = F(n1), F(n2), F(n1) + F(n2)
                    f = [(a * w1 + b * w2) / den for a, b in zip(f, g)]; rc = cs / (cs + 800)
            self.form[i] = f
        elif op == 'X':
            s = 0
            for j in range(1, len(ch)):
                if self.conf[ch[j]] > self.conf[ch[s]]: s = j
            self.form[i] = self._num(ch[s])
        elif op == 'P':
            if i in self.pfix:
                v = F(self.pfix[i]); self.form[i] = [v] * len(W); e, d = self._num(ch[0]), self._num(ch[1])
                if v == 0: self.rows.append(([a - b for a, b in zip(e, d)], '<=', 0))  # e <= d: f = 0 (d < 1 or d = 1)
                else: self.rows.append(([a - b - v * (1 - b) for a, b in zip(e, d)], '=', 0))  # (e-d) = v (1-d); d = 1 re-checked
            else: self.form[i] = None  # root, or consumed: see Model(pfix=...)
        elif op == 'K': self.form[i] = None
        if op in NUMERIC and i in self.var and self.form[i] is not None:  # fresh event tied to the value
            v = self.var[i]; self.rows.append(([F(w[v]) - f for w, f in zip(W, self.form[i])], '=', 0))

def true_range(m, i):
    """Exact [lo, hi] of node i's value over all models of m (None: no model / undefined)."""
    op, ch, _ = m.nodes[i]
    if op == 'K':
        x, e = m._ev(ch[0]), m._ev(ch[1])
        return ratio_range(m.rows, [F(a * b) for a, b in zip(x, e)], [F(b) for b in e])
    if op == 'P' and m.form[i] is None:
        e, d = m._num(ch[0]), m._num(ch[1])
        r = ratio_range(m.rows, [a - b for a, b in zip(e, d)], [1 - b for b in d])
        dmax = lp_range(m.rows, d)
        if dmax is None: return None
        cands = []
        if r is not None: cands += [min(F(1), max(F(0), r[0])), min(F(1), max(F(0), r[1]))]
        if dmax[1] >= 1: cands.append(F(0))
        return min(cands), max(cands)
    r = lp_range(m.rows, m.form[i])
    return None if r is None else (r[0], r[1])

def p_value(m, pi, x):
    """OrProjection value of node pi at the world distribution x (exact)."""
    _, ch, _ = m.nodes[pi]
    e = sum(a * b for a, b in zip(m._num(ch[0]), x)); d = sum(a * b for a, b in zip(m._num(ch[1]), x))
    return F(0) if d >= 1 else min(F(1), max(F(0), (e - d) / (1 - d)))
