"""Per-answer table from run_credal.py output: kernel interval vs the suite's sharp interval (oracle certificates),
with the kernel-default point and the independent control. usage: analyze_credal.py RUN.json > table"""
import json, random, sys
from collections import defaultdict
import credal_kernel  # noqa: F401  (puts the suite on sys.path)
from probes import credal
rows = json.load(open(sys.argv[1])); P = credal.load(); agg = defaultdict(lambda: defaultdict(float))
by = {(r['size'], r['seed'], r['backend']): r for r in rows}
print('size seed round name task kind sharp_lo sharp_hi iv_lo iv_hi iv_point default_point independent iv_sound')
for (size, seed, b), r in sorted(by.items()):
    if b != 'kernel-interval': continue
    pool = [p for p in P if p.size == size]; chosen = random.Random(seed).sample(pool, min(20, len(pool)))
    dlog = {x[0]: x for x in by[(size, seed, 'kernel-default')]['log']}
    for x in r['log']:
        name = x[0]; p = chosen[int(name[1:]) - 1]; lo, hi = (float(v) for v in credal.sharp(p))
        t = eval(x[2]); ilo, ihi, ipt = t[3], t[4], t[1]; dpt = eval(dlog[name][2])[1]; ind = p.independent()
        sound = ilo <= lo + 1e-9 and ihi >= hi - 1e-9; task = 'diag' if p.evidence else 'pred'; kind = 'closed' if lo == hi else 'open'
        print(size, seed, name, p.name, task, kind, '%.4f %.4f %.4f %.4f %.4f %.4f %.4f' % (lo, hi, ilo, ihi, ipt, dpt, ind), int(sound))
        for g in ('all', task, kind, size):
            a = agg[g]; a['n'] += 1; a['sound'] += sound; a['w'] += ihi - ilo; a['sw'] += hi - lo
            a['dadm'] += lo - 1e-9 <= dpt <= hi + 1e-9; a['iadm'] += lo - 1e-9 <= ind <= hi + 1e-9
            a['isound'] += lo == hi and abs(ind - lo) < 1e-9; a['dsound'] += lo == hi and abs(dpt - lo) < 1e-9
print('\ngroup n iv_sound mean_iv_width mean_sharp_width default_point_admissible independent_admissible default_point_sound independent_sound')
for g in ('all', 'pred', 'diag', 'open', 'closed', 's', 'm', 'l'):
    a = agg[g]; n = a['n']
    if n: print(g, int(n), '%.3f %.4f %.4f %.3f %.3f %.3f %.3f' % (a['sound'] / n, a['w'] / n, a['sw'] / n, a['dadm'] / n, a['iadm'] / n, a['dsound'] / n, a['isound'] / n))
