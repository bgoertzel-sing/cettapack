import subprocess, sys, time
d = sys.argv[1]; bs = sys.argv[2:]; ts = {b: [] for b in bs}
for i in range(9):
    for b in bs:
        t = time.perf_counter(); p = subprocess.run([b, d], capture_output=True, text=True); ts[b].append(time.perf_counter() - t)
        if i == 0: print('   ', b.split('/')[-1], p.stdout.strip()[:100])
for b in bs:
    x = sorted(ts[b]); print('%-10s %-14s median %.1f ms min %.1f ms' % (b.split('/')[-1], d.split('/')[-1], x[4] * 1e3, x[0] * 1e3))
