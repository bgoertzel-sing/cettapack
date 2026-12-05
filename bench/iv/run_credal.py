"""Score the kernel on ChainerGame unknown-dependence (sizes s/m/l, given seeds) with the suite's own run_game/_score,
next to the suite's Oracle (sharp interval) and Independent controls and the kernel's default (flag-off) points.
Usage: python3 run_credal.py OUT.json [seeds...]   (default seeds 1 2 3)"""
import json, sys, time
import credal_kernel as ck
from probes import credal
seeds = [int(x) for x in sys.argv[2:]] or [1, 2, 3]
rows = []; widths = []
for size in credal.SIZES:
    for seed in seeds:
        cfg = credal.GameConfig(size=size, seed=seed)
        for label, mk in (('kernel-interval', lambda: ck.KernelCredal(True)), ('kernel-default', lambda: ck.KernelCredal(False)),
                          ('independent', credal.Independent), ('oracle', credal.Oracle)):
            b = mk(); t = time.perf_counter(); summ = credal.run_game(cfg, b); dt = time.perf_counter() - t
            rows.append({'size': size, 'seed': seed, 'backend': label, 'seconds': round(dt, 3), 'summary': summ,
                         'log': [list(map(str, x)) for x in getattr(b, 'log', [])]})
            print(size, seed, label, {k: summ.get(k) for k in ('coverage', 'admissible', 'sound', 'width_excess', 'distance', 'overcommitted')}, flush=True)
json.dump(rows, open(sys.argv[1], 'w'), indent=1, default=str)
print('RUN_DONE')
