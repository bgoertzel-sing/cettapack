"""End-to-end per-query time of the S2 path: parse, ground, plan or cache hit, evaluate.

    CGB_SRC=<suite>/src python3 bench_s2.py [family:size ...]

For each cell (seed 1) the suite's own game loop is run once through a
recording adapter, which keeps every round's statement text (rules, the
labelled-case facts told so far, the round's observation facts and keys).
The rounds are then replayed in-process on the compiler:
  cold  a kernel that has seen the rules and the labelled facts, but has no
        plan: parse + ground + prune/key + C plan compile + evaluate;
  warm  the same round asked again on that kernel: the front cache hits, so
        parse + key lookup + value updates + C evaluate.
Times are thread CPU time per query (time.thread_time), median and max over
the rounds; load1 is printed with each line.
"""
import os, statistics, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pln  # noqa: E402

CELLS = ["explaining-away:s", "explaining-away:l", "treewidth:w3", "treewidth:w6", "treewidth:w10", "lures:s", "lures:m", "lures:l",
         "interventions:l", "shared-evidence:l", "late-evidence:l"]


def record(fam, size):
    src = os.environ["CGB_SRC"]
    if src not in sys.path:
        sys.path.insert(0, src)
    from probes import statements
    from probes.game import GameConfig, run_game
    from jsg_backend import JointKernel

    class Rec(JointKernel):
        def __init__(self):
            JointKernel.__init__(self); self.rec, self.told, self.rules = [], [], None

        def begin(self, network, rates, history):
            self.rules = statements.rules(network); JointKernel.begin(self, network, rates, history)

        def resolve(self, period, observation):
            self.told += statements.observation_facts(observation) + statements.resolution_facts(period, observation)
            JointKernel.resolve(self, period, observation)

        def beliefs(self, observation, keys, budget):
            self.rec.append((len(self.told), statements.observation_facts(observation), ["(%s %s %s)" % tuple(k) for k in keys],
                             observation.period))
            return JointKernel.beliefs(self, observation, keys, budget)
    b = Rec(); b.statements = statements
    run_game(GameConfig(fam, size, 1, 200, 20, None, 16.0), b); b.close()
    return b.rules, b.told, b.rec


def bench(fam, size):
    rules, told, rec = record(fam, size)
    cold, warm, nq, steps = [], [], 0, {}
    for ntold, facts, qs, case in rec:
        k = pln.Kernel(); k.add_rules(rules); k.tell(told[:ntold])
        k.t.clear()
        t0 = time.thread_time(); k.ask(facts, qs, case=case); t1 = time.thread_time()
        cold.append((t1 - t0) / len(qs))
        for s, v in k.t.items():
            steps.setdefault(s, []).append(v / len(qs))
        t0 = time.thread_time(); k.ask(facts, qs, case=case); t1 = time.thread_time()
        warm.append((t1 - t0) / len(qs)); nq += len(qs)
        k.close()
    us = lambda xs: "%.1f / %.1f" % (1e6 * statistics.median(xs), 1e6 * max(xs))
    st = " ".join("%s=%.1f" % (s, 1e6 * statistics.median(v)) for s, v in sorted(steps.items()) if s != "tell" and s != "rules")
    print("BENCH %s %s rounds=%d keys=%d cold_us_per_query(med/max)=%s warm_us_per_query(med/max)=%s cold_steps_median_us: %s load1=%s" % (
        fam, size, len(rec), nq, us(cold), us(warm), st, open("/proc/loadavg").read().split()[0]), flush=True)


if __name__ == "__main__":
    for c in sys.argv[1:] or CELLS:
        f, s = c.split(":")
        bench(f, s)
