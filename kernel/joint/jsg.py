"""ctypes binding for kernel/joint/libjsg.so (the C plan compiler + jt_run).

Model format (shared with the fixtures; the oracles read the same JSON but
never import this module):
  {"card": [2, 2, ...],
   "factors": [{"vars": [i, j], "table": [..]}],   # row-major, last var fastest;
                                                    # entries are numbers or "p/q" strings
   "evidence": [[var, value], ...],
   "queries": [var, ...],
   "pairs": [[a, va, b, vb], ...]}
Library path: $JSG_LIB, else build/libjsg.so next to this file.
"""
import ctypes, os
from fractions import Fraction

_here = os.path.dirname(os.path.abspath(__file__))
_lib = None


def lib():
    global _lib
    if _lib is None:
        path = os.environ.get("JSG_LIB") or os.path.join(_here, "build", "libjsg.so")
        L = ctypes.CDLL(path)
        P, I, D = ctypes.c_void_p, ctypes.c_int, ctypes.c_double
        IP, DP = ctypes.POINTER(I), ctypes.POINTER(D)
        L.jsg_model_new.restype = P; L.jsg_model_new.argtypes = [I, IP]
        L.jsg_model_add_factor.restype = I; L.jsg_model_add_factor.argtypes = [P, I, IP, DP]
        L.jsg_model_free.argtypes = [P]
        L.jsg_model_add_factors.restype = I; L.jsg_model_add_factors.argtypes = [P, I, IP, IP, DP]
        L.jsg_compile.restype = P; L.jsg_compile.argtypes = [P, I, IP, I, IP, I, IP, I, I]
        L.jsg_plan_free.argtypes = [P]
        L.jsg_last_error.restype = ctypes.c_char_p
        L.jsg_set_budget.argtypes = [ctypes.c_long, ctypes.c_long]
        L.jsg_last_error_kind.restype = I
        L.jsg_run.restype = I; L.jsg_run.argtypes = [P, IP, DP, DP, DP]
        L.jsg_set_obs.restype = I; L.jsg_set_obs.argtypes = [P, I, I]
        L.jsg_set_factor.restype = I; L.jsg_set_factor.argtypes = [P, I, DP]
        L.jsg_run_dirty.restype = I; L.jsg_run_dirty.argtypes = [P, DP, DP, DP, IP]
        L.jsg_plan_stats.argtypes = [P, ctypes.c_void_p]
        L.jsg_factor_slot.restype = I; L.jsg_factor_slot.argtypes = [P, I, ctypes.POINTER(ctypes.c_long), ctypes.POINTER(ctypes.c_long)]
        L.jsg_obs_slot.restype = I; L.jsg_obs_slot.argtypes = [P, I]
        _lib = L
    return _lib


class Stats(ctypes.Structure):
    _fields_ = [("nops", ctypes.c_int), ("nreduce", ctypes.c_int), ("ncliques", ctypes.c_int),
                ("max_clique_vars", ctypes.c_int), ("max_clique_states", ctypes.c_long),
                ("work_units", ctypes.c_long), ("arena_doubles", ctypes.c_long), ("nhidden", ctypes.c_int)]


def _num(x):
    return float(Fraction(x)) if isinstance(x, str) else float(x)


def _iarr(xs):
    return (ctypes.c_int * max(1, len(xs)))(*xs)


def _darr(xs):
    return (ctypes.c_double * max(1, len(xs)))(*xs)


class BudgetError(ValueError):
    """S6: the planner refused the shape before allocating it.  kind is
    "budget-table" (a clique table above max_table states) or "budget-work"
    (sum over ops of |C| * (in(C) + 1) above max_work)."""

    def __init__(self, kind, detail):
        ValueError.__init__(self, detail)
        self.kind, self.detail = kind, detail


class Plan:
    """One compiled shape: model structure, observed variable set, queries, pairs."""

    def __init__(self, model, fan=0, degcap=0, budget=None):
        """budget: (max_work, max_table) or None (unlimited); over budget ->
        BudgetError, raised before the arena is allocated."""
        L = lib()
        card = model["card"]
        self.card = list(card)
        m = L.jsg_model_new(len(card), _iarr(card))
        if not m:
            raise ValueError("bad model")
        try:
            fs = model["factors"]
            rc = L.jsg_model_add_factors(m, len(fs), _iarr([len(f["vars"]) for f in fs]),
                                         _iarr([v for f in fs for v in f["vars"]]),
                                         _darr([_num(t) for f in fs for t in f["table"]]))
            if rc < 0:
                raise ValueError("bad factor %r" % (fs[-rc - 1]["vars"],))
            self.obsvars = [v for v, _ in model.get("evidence", [])]
            self.queries = list(model.get("queries", []))
            self.pairs = [list(q) for q in model.get("pairs", [])]
            flat = [x for q in self.pairs for x in q]
            L.jsg_set_budget(*(budget or (0, 0)))
            try:
                self.p = L.jsg_compile(m, len(self.obsvars), _iarr(self.obsvars), len(self.queries), _iarr(self.queries),
                                       len(self.pairs), _iarr(flat), fan, degcap)
            finally:
                L.jsg_set_budget(0, 0)
            if not self.p:
                kind = L.jsg_last_error_kind()
                msg = L.jsg_last_error().decode()
                if kind in (1, 2):
                    raise BudgetError("budget-table" if kind == 1 else "budget-work", msg)
                raise ValueError("compile failed: " + msg)
        finally:
            L.jsg_model_free(m)
        self.margn = sum(card[q] for q in self.queries)
        self._marg = (ctypes.c_double * max(1, self.margn))()
        self._pair = (ctypes.c_double * max(1, len(self.pairs)))()
        self._logz = ctypes.c_double()

    def stats(self):
        s = Stats(); lib().jsg_plan_stats(self.p, ctypes.byref(s))
        return {k: getattr(s, k) for k, _ in Stats._fields_}

    def _out(self, rc):
        if rc != 0:
            return {"impossible": True, "rc": rc}
        marg, k = {}, 0
        for q in self.queries:
            marg[q] = [self._marg[k + j] for j in range(self.card[q])]
            k += self.card[q]
        return {"marg": marg, "pairs": [self._pair[i] for i in range(len(self.pairs))], "logz": self._logz.value}

    def run(self, obsvals):
        rc = lib().jsg_run(self.p, _iarr(list(obsvals)), self._marg, self._pair, ctypes.byref(self._logz))
        return self._out(rc)

    def set_obs(self, i, val):
        if lib().jsg_set_obs(self.p, i, val) != 0:
            raise ValueError("bad obs edit")

    def set_factor(self, fid, table):
        if lib().jsg_set_factor(self.p, fid, _darr([_num(t) for t in table])) != 0:
            raise ValueError("bad factor edit")

    def factor_slot(self, fid):
        """S5 touch test, O(1): ("arena", off, size) when factor fid feeds the
        plan's ops through an arena range, ("view", size) when its reduced
        region is read in place from the plan-owned table, ("const",) when
        evidence reduced it to a constant, None for an id the plan lacks."""
        off, size = ctypes.c_long(), ctypes.c_long()
        r = lib().jsg_factor_slot(self.p, fid, ctypes.byref(off), ctypes.byref(size))
        return {1: ("arena", off.value, size.value), 2: ("const",), 3: ("view", size.value)}.get(r)

    def obs_slot(self, i):
        """Number of reduce entries an edit of observation i touches (O(1))."""
        return lib().jsg_obs_slot(self.p, i)

    def run_dirty(self):
        nd = ctypes.c_int()
        rc = lib().jsg_run_dirty(self.p, self._marg, self._pair, ctypes.byref(self._logz), ctypes.byref(nd))
        out = self._out(rc); out["ndirty"] = nd.value
        return out

    def close(self):
        if self.p:
            lib().jsg_plan_free(self.p); self.p = None

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass


def evaluate(model, fan=0, degcap=0):
    p = Plan(model, fan, degcap)
    try:
        return p.run([v for _, v in model.get("evidence", [])])
    finally:
        p.close()


def to_text(model, path):
    """Write the model in the plain text format read by jsg_bench.c."""
    with open(path, "w") as f:
        f.write("card %d %s\n" % (len(model["card"]), " ".join(map(str, model["card"]))))
        for fa in model["factors"]:
            f.write("factor %d %s %s\n" % (len(fa["vars"]), " ".join(map(str, fa["vars"])),
                                           " ".join(repr(_num(t)) for t in fa["table"])))
        ev = model.get("evidence", [])
        f.write("evidence %d %s\n" % (len(ev), " ".join("%d %d" % (v, x) for v, x in ev)))
        q = model.get("queries", [])
        f.write("queries %d %s\n" % (len(q), " ".join(map(str, q))))
        pr = model.get("pairs", [])
        f.write("pairs %d %s\n" % (len(pr), " ".join("%d %d %d %d" % tuple(p) for p in pr)))
