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

    def __init__(self, k=800, fan=0, degcap=0, fanin_split=6):
        self.kernel = Kernel(k=k, fan=fan, degcap=degcap, fanin_split=fanin_split)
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
