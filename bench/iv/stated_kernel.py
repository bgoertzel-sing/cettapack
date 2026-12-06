"""Unknown-branch case (ChainerGame unidentified-stated): a potential outcome is the link
(Implication (Tendency x $t) (IfTreated y $t)) with CTV (STV given 1) (STV 0.5 0) -- one branch stated unknown (c=0).
The kernel answers it as MP over the tendency's base rate: flag off, op M (a point); flag on, op N, whose interval for
a c=0 branch is the branch's whole [0,1] range: [t*g, t*g + (1-t)], the natural bounds. The base rate is counted from
the labelled cases as the suite's stated-bounds control does, (true+1)/(cases+2), with confidence n/(n+800).
Only IfTreated/IfUntreated keys are answered (Outcome needs the observed treatment path; left unanswered).
usage: python3 stated_kernel.py OUT.json [seeds...]"""
import json, subprocess, sys, time
from collections import Counter
import credal_kernel as ck  # suite path + kernel binary
from probes import game, unidentified_stated as us
from probes.unidentified import treatments
from supplynet.game import Bounded

class KernelStated:
    def __init__(self, interval=True): self.interval = interval; self.name = 'kernel-' + ('interval' if interval else 'default'); self.log = []
    def begin(self, world, rates, history):
        self.links = {v.var: v for v in world.variables if v.kind == 'link'}; self.treatments = treatments(world)
        self.true, self.cases = Counter(), Counter()
        for period, observation in history: self.resolve(period, observation)
    def resolve(self, period, observation):
        labels = period.labels()
        for x in self.treatments: self.cases[x] += 1; self.true[x] += labels[('Tendency', x)]
    def beliefs(self, observation, keys, budget):
        out = {}; lines = []; qs = []
        for key in keys:
            predicate, subject = key[:2]
            if predicate not in ('IfTreated', 'IfUntreated'): continue
            x = 'x' + subject[1:]; n = self.cases[x]; t = (self.true[x] + 1) / (n + 2)
            link = self.links[(predicate, subject)]
            br = lambda v: (0.5, 0.0) if v is None else (float(v), 1.0)  # stated unknown -> (STV 0.5 0)
            i = len(lines); lines.append('L %d %r %r' % (i, t, n / (n + 800.0)))
            lines.append('%s %d %d %r %r %r %r' % (('N' if self.interval else 'M'), i + 1, i, *br(link.given), *br(link.without)))
            qs.append((key, i + 1))
        if not qs: return out
        dag = 'N %d\n%s\nQ 0 %d %s\n' % (len(lines), '\n'.join(lines), len(qs), ' '.join(str(q[1]) for q in qs))
        ans = {a[0]: a[1:] for a in ck.kernel_answers(dag).get(0, [])}
        for key, node in qs:
            a = ans[node]; out[key] = Bounded(a[0], a[2], a[3]) if len(a) >= 4 else a[0]; self.log.append((key, a))
        return out

if __name__ == '__main__':
    seeds = [int(x) for x in sys.argv[2:]] or [1, 2, 3]; rows = []
    for size in us.SIZES:
        for seed in seeds:
            cfg = game.GameConfig(family=us.NAME, size=size, seed=seed)
            for label, mk in (('kernel-interval', lambda: KernelStated(True)), ('kernel-default', lambda: KernelStated(False)),
                              ('stated-bounds', us.StatedBounds), ('sharp', us.Sharp)):
                b = mk(); t0 = time.perf_counter(); s = game.run_game(cfg, b)
                rows.append({'size': size, 'seed': seed, 'backend': label, 'seconds': round(time.perf_counter() - t0, 3), 'summary': s})
                k = s.get('kinds', {}).get('unidentified', {})
                print(size, seed, label, {m: (round(k[m], 4) if isinstance(k.get(m), float) else k.get(m)) for m in sorted(k)}, flush=True)
    json.dump(rows, open(sys.argv[1], 'w'), indent=1, default=str); print('RUN_DONE')
