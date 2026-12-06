"""Exact re-scoring of a run_credal.py run: each kernel-interval answer (lo, hi as doubles, compared as exact
rationals) against the suite's sharp interval from its checked certificates (credal.sharp: Fractions). No tolerance.
usage: exact_score_credal.py RUN.json [LABEL]"""
import json, random, sys
from fractions import Fraction as F
import credal_kernel  # noqa: F401  (puts the suite on sys.path)
from probes import credal
rows = json.load(open(sys.argv[1])); label = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]
P = credal.load(); n = sound = 0; kw = sw = 0.0; miss = []; groups = {}
for r in sorted(rows, key=lambda r: (r['size'], r['seed'])):
    if r['backend'] != 'kernel-interval': continue
    pool = [p for p in P if p.size == r['size']]; chosen = random.Random(r['seed']).sample(pool, min(20, len(pool)))
    for x in r['log']:
        name = x[0]; p = chosen[int(name[1:]) - 1]; lo, hi = credal.sharp(p); t = eval(x[2])
        klo, khi = F(t[3]), F(t[4]); ok = klo <= lo and hi <= khi; task = 'diag' if p.evidence else 'pred'
        n += 1; sound += ok; kw += float(khi - klo); sw += float(hi - lo)
        g = groups.setdefault(task, [0, 0, 0.0, 0.0]); g[0] += 1; g[1] += ok; g[2] += float(khi - klo); g[3] += float(hi - lo)
        if not ok: miss.append((r['size'], r['seed'], name, p.name, str(lo), str(hi), repr(t[3]), repr(t[4]), float(max(klo - lo, hi - khi))))
print('%s: answers %d exact-sound %d/%d mean kernel width %.4f mean sharp width %.4f' % (label, n, sound, n, kw / n, sw / n))
for k, (gn, gs, gk, gsw) in sorted(groups.items()): print('  %s: %d sound %d/%d width %.4f sharp %.4f' % (k, gn, gs, gn, gk / gn, gsw / gn))
for m in miss: print('  MISS', *m)
