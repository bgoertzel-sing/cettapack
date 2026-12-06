"""S5 fixes bench: lures cold and warm per-query kernel time, on every reuse path.
    CGB_SRC=<suite>/src python3 bench_s5f.py lures:l lures:m
(For "before", copy this file into a checkout of the older kernel/joint and run it there.)
Rounds are recorded from the suite's game loop (bench_s2.record).  Per round, a
kernel with the round's rules and told facts is built, then (thread CPU per query):
  cold      ask(facts) on a fresh kernel (index built inside the ask)
  warm_same ask(facts) again with the SAME list object
  warm_copy ask(list(facts)): a new list of the same strings
  warm_new  ask(new list of new, equal strings): what a caller that re-renders
            its facts every ask pays (each line compared by content)
and, when the kernel has observe():
  observe   observe(case, facts) on a fresh kernel (arrival; not a query cost)
  cold_obs  the first ask(None) after it
  warm_obs  a second ask(None)
Medians (and max) over rounds, in microseconds per query."""
import os, statistics, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench_s2  # noqa: E402
import pln  # noqa: E402


def cpu(f):
    t0 = time.thread_time(); f(); return time.thread_time() - t0


def bench(fam, size):
    rules, told, rec = bench_s2.record(fam, size)
    r = {k: [] for k in ("cold", "warm_same", "warm_copy", "warm_new", "observe", "cold_obs", "warm_obs")}
    obs = hasattr(pln.Kernel, "observe")
    nlines = []
    for ntold, facts, qs, case in rec:
        q = len(qs); nlines.append(len(facts))
        k = pln.Kernel(); k.add_rules(rules); k.tell(told[:ntold])
        r["cold"].append(cpu(lambda: k.ask(facts, qs, case=case)) / q)
        r["warm_same"].append(cpu(lambda: k.ask(facts, qs, case=case)) / q)
        r["warm_copy"].append(cpu(lambda: k.ask(list(facts), qs, case=case)) / q)
        fresh = [("%s" % x).encode().decode() for x in facts]      # equal strings, new objects
        r["warm_new"].append(cpu(lambda: k.ask(fresh, qs, case=case)) / q)
        k.close()
        if obs:
            k = pln.Kernel(); k.add_rules(rules); k.tell(told[:ntold])
            r["observe"].append(cpu(lambda: k.observe(case, facts)) / q)
            r["cold_obs"].append(cpu(lambda: k.ask(None, qs, case=case)) / q)
            r["warm_obs"].append(cpu(lambda: k.ask(None, qs, case=case)) / q)
            k.close()
    us = lambda xs: "%.1f/%.1f" % (1e6 * statistics.median(xs), 1e6 * max(xs)) if xs else "-"
    print("BENCH5F %s %s pln=%s rounds=%d lines(med)=%d %s load1=%s" % (
        fam, size, os.path.dirname(pln.__file__), len(rec), statistics.median(nlines),
        " ".join("%s=%s" % (k, us(v)) for k, v in r.items()), open("/proc/loadavg").read().split()[0]), flush=True)


if __name__ == "__main__":
    for c in sys.argv[1:] or ["lures:l", "lures:m"]:
        f, s = c.split(":")
        bench(f, s)
