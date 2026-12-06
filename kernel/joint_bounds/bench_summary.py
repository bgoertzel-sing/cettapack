"""Groups the per-case times of bench.py (py_cases.jsonl) and jb_bench
(bench_c.txt, same order) by fixture group: median and max per query.
Usage: python3 bench_summary.py OUTDIR"""
import json
import statistics
import sys
from collections import defaultdict


def group(cid):
    if cid.startswith("lp-"):
        return "random LP"
    if cid.startswith("vx-"):
        return "random vertex"
    if cid.startswith("ud-"):
        return "suite unknown-dependence " + cid.split("-")[1]
    return "suite unidentified-stated"


def main(out):
    py = [json.loads(l) for l in open(f"{out}/py_cases.jsonl")]
    c = [l.split() for l in open(f"{out}/bench_c.txt") if l[0].isdigit()]
    assert len(py) == len(c)
    g = defaultdict(lambda: defaultdict(list))
    for p, row in zip(py, c):
        k = group(p["id"])
        g[k]["C solve us"].append(float(row[2]))
        if row[1] == "L":
            if row[3] == "certified":
                g[k]["C solve+cert us"].append(float(row[4]))
            g[k]["rational LP us"].append(p["rational_lp_us"])
            g[k]["py re-check us"].append(p["py_recheck_us"])
        else:
            g[k]["rational vertex us"].append(p["rational_vertex_us"])
    res = {}
    for k in sorted(g):
        res[k] = {m: [len(v), round(statistics.median(v), 3), round(max(v), 3)] for m, v in g[k].items()}
    for k, v in res.items():
        print(k, json.dumps(v))
    json.dump(res, open(f"{out}/bench_groups.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
