"""jsg-integrate Do 1: where observe's time goes, text lines vs structured items (lures l recorded rounds).
    python3 items_steps.py [PKL]   (PKL from bench_s2.record, pickled as (rules, told, rec))"""
import pickle, statistics, sys, time
sys.path.insert(0, ".")
import pln  # noqa: E402

pk = sys.argv[1] if len(sys.argv) > 1 else "/hive/protomega2/work/tmp/s5f/lures_l.pkl"
rules, told, rec = pickle.load(open(pk, "rb"))
render = lambda p, a, c, v: "(: %s-%s-%s (%s %s %s) (STV %d 1))" % (p.lower(), a, c, p, a, c, 1 if v else 0)
res = {"lines": [], "items": [], "lines_guard": [], "items_guard": [], "ask_lines": [], "ask_items": []}
for rep in range(3):
    for ntold, facts, qs, case in rec:
        items = []
        for ln in facts:
            m = pln._FLAT_LINE.match(ln); items.append((m.group(2), m.group(3), m.group(5) == "1"))
        assert [render(p, a, case, v) for p, a, v in items] == list(facts)
        for mode in ("lines", "items") if rep % 2 == 0 else ("items", "lines"):
            k = pln.Kernel(); k.add_rules(rules); k.tell(told[:ntold]); k._relevance(); k._fileinfo(); k.t.clear()
            if mode == "lines":
                k.observe(case, facts)
            else:
                k.observe_items(case, items, render)
            res[mode].append(k.t["observe"]); res[mode + "_guard"].append(k.t["observe_guard"])
            t0 = time.thread_time(); k.ask(None, qs, case=case); res["ask_" + mode].append((time.thread_time() - t0) / len(qs))
            k.close()
med = lambda v: 1e6 * statistics.median(v)
print("OBSERVE per case us (median, %d cases x3): index lines=%.1f items=%.1f | guard lines=%.1f items=%.1f | cold ask(None) per query lines=%.1f items=%.1f | lines/case=%d" % (
    len(rec), med(res["lines"]), med(res["items"]), med(res["lines_guard"]), med(res["items_guard"]), med(res["ask_lines"]), med(res["ask_items"]), max(len(r[1]) for r in rec)))
print("load1=%s" % open("/proc/loadavg").read().split()[0])
