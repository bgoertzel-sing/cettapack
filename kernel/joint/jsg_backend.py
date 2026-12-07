"""ChainerGame suite adapter: the S2 compiler (pln.py) answering through the S1
C evaluator (libjsg).

    cd <ChainerGame-benchmarks>/src
    JSG_LIB=<cettapack>/kernel/joint/build/libjsg.so python3 -m probes.cli run --family F --size S --seed N \\
        --rounds 20 --steps-per-query 16 --backend-class jsg_backend:JointKernel --backend-path <cettapack>/kernel/joint

The contestant reads statement text only: ``statements.rules(network)``,
``observation_facts`` and ``resolution_facts`` from the statements module the
harness hands it (flat or ``--compounds nested``), and each round's keys as
query atoms (Pred subj case).  It never reads rates, the world's variables or
the scorer's posterior.  A declined key gets no belief, so it lowers
coverage and is scored at 0.5 in learned_error; summary() lists every decline
with its tag.
"""
import os
import time

from pln import Kernel


def _bounded(p, lo, hi):
    try:
        from supplynet.game import Bounded
    except ImportError:                           # outside the suite: a plain triple
        return (p, lo, hi)
    return Bounded(p, lo, hi)


class JointKernel:
    name = "joint-kernel"

    def __init__(self, k=800, fan=0, degcap=0, fanin_split=6, items=None):
        self.kernel = Kernel(k=k, fan=fan, degcap=degcap, fanin_split=fanin_split)
        # jsg-integrate Do 1: hand observe the observation's structured evidence
        # (observe_items) instead of its text.  JSG_ITEMS=0 restores the text path.
        self.items = (os.environ.get("JSG_ITEMS", "1") != "0") if items is None else items
        self.statements = None          # the harness sets this (probes.statements or statements.nested)
        self.declined = []              # [case, key, tag, detail]
        self.bounded = 0                # keys answered Bounded by the S4 route
        self.qtime, self.nkeys, self.rounds = 0.0, 0, 0
        self.round_ms = []

    def _st(self):
        if self.statements is None:
            from probes import statements
            self.statements = statements
        return self.statements

    def begin(self, network, rates, history):
        st = self._st()
        self.kernel.add_rules(st.rules(network))
        for period, observation in history:
            self.resolve(period, observation)

    def beliefs(self, observation, keys, budget):
        t0 = time.perf_counter()
        st = self._st()
        # S5 fixes: the period's facts are indexed when they arrive (observe);
        # the kernel keeps its own copy, so the ask reads that index directly.
        # A repeated beliefs call for the same period re-observes, and observe
        # compares the lines with its copy, so a changed observation is never
        # answered from the old index.
        if self.items and self._fact_renderer() is not None:
            # the same facts as st.observation_facts(observation), filed from
            # observation.seen {(pred, subj, case): bool}; a line is rendered
            # by the statements module's own _fact, only when a query needs it
            case, seen = observation.period, observation.seen
            items = [(p, a, v) for (p, a, c), v in seen.items() if c == case]
            if len(items) == len(seen):
                self.kernel.observe_items(case, items, self._render)
            else:                                   # facts of another case: the text path decides
                self.kernel.observe(case, st.observation_facts(observation))
        else:
            self.kernel.observe(observation.period, st.observation_facts(observation))
        atoms = ["(%s %s %s)" % tuple(key) for key in keys]
        ans = self.kernel.ask(None, atoms, case=observation.period)
        out = {}
        for key in keys:
            a = ans[tuple(key)]
            if a[0] == "point":
                out[key] = a[1]
            elif a[0] == "bounded":                 # S4 route: point, sound interval (bounds_route.py)
                out[key] = _bounded(a[1], a[2], a[3])
                self.bounded += 1
            else:
                self.declined.append([observation.period, "%s %s %s" % tuple(key)] + list(a))
        dt = time.perf_counter() - t0
        self.qtime += dt; self.nkeys += len(keys); self.rounds += 1
        self.round_ms.append(round(1000 * dt / max(1, len(keys)), 4))
        return out

    def _render(self, pred, subj, case, value):
        return self._fact((pred, subj, case), value)

    def _fact_renderer(self):
        """The renderer the statements module's own observation_facts uses
        (probes.statements._fact, also behind the nested namespace), or None:
        then the text path."""
        if not hasattr(self, "_fact"):
            of = getattr(self._st(), "observation_facts", None)
            self._fact = getattr(of, "__globals__", {}).get("_fact")
        return self._fact

    def resolve(self, period, observation):
        st = self._st()
        self.kernel.tell(st.observation_facts(observation) + st.resolution_facts(period, observation))

    def summary(self):
        s = self.kernel.summary()
        s.update({"keys": self.nkeys, "declined": len(self.declined), "bounded": self.bounded, "declined_list": self.declined[:50],
                  "ms_per_query_adapter": round(1000 * self.qtime / max(1, self.nkeys), 4),
                  "ms_per_query_rounds": self.round_ms})
        return s

    def close(self):
        self.kernel.close()
