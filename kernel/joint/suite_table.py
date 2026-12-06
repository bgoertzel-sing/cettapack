"""Tabulate run_suite.sh output: per family/size, both seeds.
  python3 suite_table.py OUTDIR [--json]
learned = the suite's learned_error (mean |answer - LearnedOracle|, a declined
key scored at 0.5); coverage = the suite's share of keys answered; declined =
keys the adapter declined, by tag; ms/q = the suite's ms_per_query (wall, the
harness's clock); steps = the kernel's own split per query (parse = fact text
-> atoms and the front-cache key; ground = grounding + factor model on a
front-cache miss; prune+key; plan = C plan compile on a shape-key miss; eval =
values + C run, guard included)."""
import glob, json, os, sys

ORDER = ["explaining-away", "explaining-away(nested)", "treewidth", "lures", "interventions", "shared-evidence", "late-evidence"]
SIZES = ["pair", "s", "m", "l", "w2", "w3", "w4", "w5", "w6", "w7", "w8", "w10"]


def load(d):
    cells = {}
    for f in glob.glob(os.path.join(d, "*.out")):
        base = os.path.basename(f)[:-4]
        nested = base.endswith("_nested")
        core = base[:-7] if nested else base
        fam, size, seed = core.rsplit("_", 2)
        try:
            s = json.loads(open(f).read().strip().splitlines()[-1])
        except Exception:
            s = {"error": open(f[:-4] + ".err").read()[-300:]}
        cells[(fam + ("(nested)" if nested else ""), size, int(seed[1:]))] = s
    return cells


def main():
    d = sys.argv[1]
    cells = load(d)
    keys = sorted(cells, key=lambda k: (ORDER.index(k[0]) if k[0] in ORDER else 99, SIZES.index(k[1]) if k[1] in SIZES else 99, k[2]))
    print("| family / size | seed | keys | coverage | learned_error | posterior err | declined | ms/q (suite) | parse | ground | prune+key | plan | eval | plans / front hits | max clique / hidden |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    worst, mincov, total_decl, nrun = 0.0, 1.0, {}, 0
    for k in keys:
        s = cells[k]
        if "error" in s:
            print("| %s %s | %d | ERROR %s |" % (k[0], k[1], k[2], s["error"].replace("\n", " ")[:120])); mincov = 0; continue
        b = s.get("backend_summary", {}); sec = b.get("seconds", {}); n = max(1, s["keys"])
        ms = lambda x: "%.4f" % (1000.0 * sec.get(x, 0.0) / n)
        dec = b.get("declines", {})
        for t, c in dec.items():
            total_decl[(k[0], t)] = total_decl.get((k[0], t), 0) + c
        worst = max(worst, s.get("learned_error", 1.0)); mincov = min(mincov, s.get("coverage", 0.0)); nrun += 1
        print("| %s %s | %d | %d | %.3f | %.1e | %.4f | %s | %.3f | %s | %s | %s | %s | %s | %d / %d | %d / %d |" % (
            k[0], k[1], k[2], s["keys"], s["coverage"], s.get("learned_error", float("nan")), s.get("posterior_error", float("nan")),
            ",".join("%s:%d" % x for x in dec.items()) or "0", s["ms_per_query"], ms("parse"), ms("ground"), ms("prune_key"), ms("plan"), ms("eval"),
            b.get("plans", 0), b.get("front_hit", 0), b.get("max_clique_vars", 0), b.get("max_hidden", 0)))
    print()
    print("runs %d, worst learned_error %.3e, min coverage %.3f, declines %s" % (nrun, worst, mincov, total_decl or "none"))
    ok = nrun > 0 and worst <= 1e-12 and (mincov >= 1.0 or total_decl)
    print("SUITE -> %s" % ("PASS" if ok else "FAIL"))


if __name__ == "__main__":
    main()
