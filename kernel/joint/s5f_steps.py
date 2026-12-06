"""S5 fixes: where the lures time goes now, and what the sound reuse test costs.
    CGB_SRC=<suite>/src python3 s5f_steps.py [family:size]
Per recorded round: observe(case, facts) on a fresh kernel (index build and guard
verdicts split), then the cold ask(None) with its step times (kernel.t).  Then
the cost of the full reuse compare (list == kernel copy) on the round with the
most lines and on the told block: same string objects, and re-rendered equal strings."""
import os, statistics, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_s2  # noqa: E402
import pln  # noqa: E402


def main(fam="lures", size="l"):
    rules, told, rec = bench_s2.record(fam, size)
    steps, cold = {}, []
    for ntold, facts, qs, case in rec:
        k = pln.Kernel(); k.add_rules(rules); k.tell(told[:ntold]); k._relevance(); k.t.clear()
        k.observe(case, facts)
        for s in ("observe", "observe_guard"):
            steps.setdefault(s, []).append(k.t[s])
        k.t.clear()
        t0 = time.thread_time(); k.ask(None, qs, case=case); cold.append((time.thread_time() - t0) / len(qs))
        for s, v in k.t.items():
            steps.setdefault("ask." + s, []).append(v / len(qs))
        k.close()
    med = lambda v: 1e6 * statistics.median(v)
    print("STEPS %s %s rounds=%d per case: observe_index_us=%.1f observe_guard_us=%.1f | cold ask(None) per query us=%.1f: %s" % (
        fam, size, len(rec), med(steps.pop("observe")), med(steps.pop("observe_guard")), med(cold),
        " ".join("%s=%.1f" % (s[4:], med(v)) for s, v in sorted(steps.items()))))
    big = max(rec, key=lambda r: len(r[1]))[1]
    for name, lines in (("largest case", big), ("told block", told)):
        text, new = list(lines), [("%s" % x).encode().decode() for x in lines]
        def t(f):
            xs = []
            for _ in range(200):
                t0 = time.perf_counter_ns(); f(); xs.append(time.perf_counter_ns() - t0)
            return statistics.median(xs) / 1e3
        print("COMPARE %s lines=%d same_strings_us=%.1f rerendered_us=%.1f" % (name, len(lines), t(lambda: lines == text), t(lambda: new == text)))
    print("load1=%s" % open("/proc/loadavg").read().split()[0])


if __name__ == "__main__":
    f, s = (sys.argv[1] if len(sys.argv) > 1 else "lures:l").split(":")
    main(f, s)
