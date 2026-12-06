"""Tabulate run_s4route.sh output: python3 s4route_table.py OUTDIR"""
import glob, json, os, sys

FIELDS = ("coverage", "admissible", "sound", "width_excess", "overcommitted", "bounds_sound", "bounds_excess",
          "error", "learned_error", "bounded", "declined", "ms_per_query")
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.out"))):
    summ = None
    for line in open(f):
        line = line.strip()
        if line.startswith("{"):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("type") == "run-summary":
                summ = d
    if summ is None:
        print(os.path.basename(f), "NO SUMMARY"); continue
    vals = []
    for k in FIELDS:
        if k in summ:
            v = summ[k]
            vals.append("%s=%s" % (k, ("%.3g" % v) if isinstance(v, float) else v))
    print(os.path.basename(f)[:-4], " ".join(vals))
