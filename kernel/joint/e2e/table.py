"""jsg-integrate e2e: wall table, routed CeTTa (joint tier in process) vs native master 33cca343.

    python3 table.py <e2e outdir> <master dir>   -> markdown table on stdout
Routed: median warm CeTTa process wall over the reps (rep 1 = cold page cache, listed separately); answers scored by
the suite (Replay). Master: the suite's own pettachainer backend run; 'suite s' = the suite's timed section
(setup + rounds), 'process s' = the whole python process (imports, PeTTa/SWI load).
"""
import glob
import json
import os
import re
import statistics
import sys

O, M = sys.argv[1:3]
print("| game | keys | routes | learned_error (routed / master) | coverage | routed warm ms (median) | rep1 ms | tier ms "
      "| master suite s | master ms/q | master process s | x vs master suite | x vs master process |")
print("|" + "---|" * 13)
for f in sorted(glob.glob(os.path.join(O, "*.e2e.json"))):
    r = json.loads(open(f).read())
    run = r["run"]
    warm = statistics.median(r["wall_ms"][1:]) if len(r["wall_ms"]) > 1 else r["wall_ms"][0]
    tier = re.search(r"tier_s=([0-9.]+)", r["tier"] or "")
    routes = " ".join("%s=%s" % (k, v) for k, v in r["routes"].items() if k not in ("keys", "answered"))
    mo, me = os.path.join(M, run + ".out"), os.path.join(M, run + ".err")
    ms = mp = me_err = mq = None
    if os.path.exists(mo):
        try:
            s = json.loads(open(mo).read().strip().splitlines()[-1])
            ms, mq, me_err = s["seconds"] + s.get("setup_seconds", 0), s["ms_per_query"], s.get("learned_error")
        except Exception:
            pass
    if os.path.exists(me):
        w = re.findall(r"wall_s=(\d+)", open(me).read())
        mp = int(w[-1]) if w else None
    fx = lambda a, b: "%.1fx" % (a * 1000 / b) if a and b else "-"
    print("| %s | %s | %s | %s / %s | %s | %d | %d | %.0f | %s | %s | %s | %s | %s |" % (
        run, r["keys"], routes, "%.1e" % r["learned_error"] if r["learned_error"] is not None else "-", "%.1e" % me_err if me_err is not None else "-", r["coverage"], warm,
        r["wall_ms"][0], float(tier.group(1)) * 1000 if tier else -1, "%.2f" % ms if ms else "-", mq or "-", mp or "-",
        fx(ms, warm), fx(mp, warm)))
