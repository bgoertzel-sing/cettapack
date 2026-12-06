"""Random mixed DAGs (interval ops I J N K and non-interval ops R O P X G C V W A B M), each checked against the exact
true range of exact_oracle.py, with no tolerance: the kernel's lo/hi (doubles) are compared as exact rationals.
usage: random_mixed.py K3_BIN N_DAGS SEED [JOBS] > log ; prints one line per unsound interval and a summary.
Also the reviewer's demo DAG (And(a,b) through R, then And with a again)."""
import json, os, random, subprocess, sys
from fractions import Fraction as F
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exact_oracle as X

S = [0.0, 0.25, 0.5, 0.75, 1.0, 1 / 3, 2 / 3, 0.1, 0.6, 0.9, 0.3, 0.7]
CONF = [1.0] * 6 + [0.9, 0.5, 0.0]

def tv(r): return '%r %r' % (r.choice(S) if r.random() < 0.8 else r.random(), r.choice(CONF))

def gen(r):
    """One DAG text. Base events (atoms + rule events + numbers used as events) <= 6, so <= 64 worlds."""
    while True:
        L = []; kind = []; nl = r.randint(2, 4); nump = 0; base = nl; consumed_num = set()
        for i in range(nl): L.append('L %d %s' % (i, tv(r))); kind.append('L')
        ni = r.randint(3, 6)
        for j in range(ni):
            i = len(L); prev = list(range(i))
            def pick(k): return [r.choice(prev[-4:] if r.random() < 0.6 else prev) for _ in range(k)]
            op = r.choice('IJN' if r.random() < 0.45 else 'ROPXGCVWABM')
            if op == 'P' and nump: op = 'R'
            if op in 'IJAB': ch = pick(r.randint(2, 3)); L.append('%s %d %d %s' % (op, i, len(ch), ' '.join(map(str, ch))))
            elif op in 'ORX': ch = pick(r.randint(1, 3)); L.append('%s %d %d %s' % (op, i, len(ch), ' '.join(map(str, ch))))
            elif op == 'G': ch = pick(1); L.append('G %d 1 %d' % (i, ch[0]))
            elif op == 'P': ch = pick(2); L.append('P %d %d %d' % (i, ch[0], ch[1])); nump = 1
            elif op in 'MN': ch = pick(1); L.append('%s %d %d %s %s' % (op, i, ch[0], tv(r), tv(r)))
            elif op in 'CW': ch = pick(1); L.append('%s %d %d %s %s %s' % (op, i, ch[0], tv(r), tv(r), tv(r)))
            elif op == 'V': ch = pick(1); L.append('V %d %d %s %s %s %s' % (i, ch[0], tv(r), tv(r), tv(r), tv(r)))
            if op in 'MNCVW': base += 1
            if op in 'IJABOGMNCVW':
                for c in ch:
                    if kind[c] in 'RXP': consumed_num.add(c)
            if op in 'RX':
                for c in ch:
                    if kind[c] == 'P': consumed_num.add(c)
            kind.append(op)
        if r.random() < 0.3 and not nump:
            i = len(L); x, e = r.sample(range(i), 2); L.append('K %d 2 %d %d' % (i, x, e)); kind.append('K')
            for c in (x, e):
                if kind[c] in 'RXP': consumed_num.add(c)
        if base + len(consumed_num) > 6: continue
        if not (set(kind) & set('IJNK')) or not (set(kind) & set('ROPXGCVWABM')): continue
        n = len(L)
        return 'N %d\n%s\nQ 0 %d %s\n' % (n, '\n'.join(L), n, ' '.join(map(str, range(n))))

def kernel(binp, text):
    out = subprocess.run([binp], input=text, capture_output=True, text=True, check=True).stdout
    res = {}
    for ln in out.split('\n'):
        t = ln.split()
        if t and t[0] == 'Q': res[int(t[2])] = 'empty' if t[3] == 'empty' else tuple(float(x) for x in t[3:])
    return res

def downstream(nodes, root):
    d = {root}; changed = True
    while changed:
        changed = False
        for i, (op, ch, _) in nodes.items():
            if i not in d and any(c in d for c in ch): d.add(i); changed = True
    return d

def check(binp, text):
    """Returns list of per-node records: (node, op, klo, khi, tlo, thi, exact, sound)."""
    n, nodes, _ = X.parse_dag(text); kr = kernel(binp, text)
    empty = {i: kr[i] == 'empty' for i in nodes}; conf = {i: (0.0 if empty[i] else kr[i][1]) for i in nodes}
    for i, (op, ch, p) in nodes.items():
        if op in 'VW': assert (X.branches(op, p) is None) == empty[i], (i, text)
    cons_p = [i for i, (op, _, _) in nodes.items() if op == 'P' and any(i in nodes[j][1] for j in nodes)]
    m0 = X.Model(n, nodes, conf, empty)
    D = downstream(nodes, cons_p[0]) - {cons_p[0]} if cons_p else set()
    inner = {}
    if cons_p:
        pi = cons_p[0]; pr = X.true_range(m0, pi)
        if pr is not None:
            lo, hi = pr; grid = sorted({lo, hi, (lo + hi) / 2, lo + (hi - lo) / 3, lo + 2 * (hi - lo) / 3})
            for v in grid:
                mv = X.Model(n, nodes, conf, empty, pfix={pi: v})
                for i in D:
                    if empty[i] or len(kr[i]) < 4 or mv.form.get(i) is None: continue
                    rr = X.lp_range(mv.rows, mv.form[i])
                    if rr is None: continue
                    for val, x in ((rr[0], rr[2]), (rr[1], rr[3])):
                        if X.p_value(mv, pi, x) == v:
                            a, b = inner.get(i, (val, val)); inner[i] = (min(a, val), max(b, val))
    recs = []
    for i, (op, ch, _) in sorted(nodes.items()):
        if empty[i] or len(kr[i]) < 4: continue
        klo, khi = F(kr[i][2]), F(kr[i][3])
        if i in D:
            if i not in inner: continue
            tlo, thi = inner[i]; exact = False
        else:
            tr = X.true_range(m0, i)
            if tr is None: continue
            tlo, thi = tr; exact = True
        recs.append((i, op, float(klo), float(khi), str(tlo), str(thi), exact, klo <= tlo and thi <= khi, float(thi - tlo), float(khi - klo)))
    return recs

def job(args):
    binp, seed = args; r = random.Random(seed); text = gen(r)
    try: return seed, text, check(binp, text), None
    except Exception as e: return seed, text, [], repr(e)

def demo(binp):
    """Reviewer's demo: a = 0.75, b = 0.5; I(a,b) -> R -> I(a, R). True range of a and (a and b) = [0.25, 0.5]."""
    text = 'N 5\nL 0 0.75 1\nL 1 0.5 1\nI 2 2 0 1\nR 3 1 2\nI 4 2 0 3\nQ 0 5 0 1 2 3 4\n'
    kr = kernel(binp, text); recs = check(binp, text)
    # narrower reading (R = its child's event): P(a and (a and b)) = P(a and b), by the oracle's LP on that event.
    n, nodes, _ = X.parse_dag(text); m = X.Model(n, nodes, {i: kr[i][1] for i in nodes}, {i: False for i in nodes})
    same = X.lp_range(m.rows, m.form[2])[:2]
    return text, kr, recs, same

if __name__ == '__main__':
    binp, N, seed0 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); jobs = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    text, kr, recs, same = demo(binp)
    print('# demo DAG:', text.replace('\n', ' | '))
    print('# demo kernel node 4: lo %r hi %r; true range (fresh-event reading) [%s, %s] sound=%s; R-as-child reading [%s, %s] sound=%s' % (
        kr[4][2], kr[4][3], recs[-1][4], recs[-1][5], recs[-1][7], same[0], same[1], F(kr[4][2]) <= same[0] and same[1] <= F(kr[4][3])))
    demo_bad = sum(1 for x in recs if not x[7])
    tot = {'dags': 0, 'errors': 0, 'intervals': 0, 'exact': 0, 'inner': 0, 'unsound': 0, 'kw': 0.0, 'sw': 0.0, 'kw_in': 0.0, 'sw_in': 0.0,
           'by_op': {}, 'mixed_edges': 0, 'sharp_hits': 0}
    with Pool(jobs) as pool:
        for seed, text, recs, err in pool.imap_unordered(job, [(binp, seed0 + k) for k in range(N)], chunksize=4):
            tot['dags'] += 1
            if err: tot['errors'] += 1; print('ERROR seed %d %s :: %s' % (seed, err, text.replace('\n', ' | '))); continue
            _, nodes, _ = X.parse_dag(text)
            for i, (op, ch, _) in nodes.items():
                if op in 'IJNK' and any(nodes[c][0] in 'ROPXGCVWABM' for c in ch): tot['mixed_edges'] += 1
            for rec in recs:
                i, op, klo, khi, tlo, thi, exact, sound, sw, kw = rec
                tot['intervals'] += 1; b = tot['by_op'].setdefault(op, [0, 0, 0.0, 0.0]); b[0] += 1; b[1] += (not sound)
                if exact: tot['exact'] += 1; tot['kw'] += kw; tot['sw'] += sw; b[2] += kw; b[3] += sw; tot['sharp_hits'] += (F(klo) == F(tlo) and F(khi) == F(thi))
                else: tot['inner'] += 1; tot['kw_in'] += kw; tot['sw_in'] += sw
                if not sound:
                    tot['unsound'] += 1; gap = max(F(klo) - F(tlo), F(thi) - F(khi))
                    tot['unsound_rounding' if gap <= F(1, 10 ** 12) else 'unsound_structural'] = tot.get('unsound_rounding' if gap <= F(1, 10 ** 12) else 'unsound_structural', 0) + 1
                    print('UNSOUND seed %d node %d op %s kernel [%r, %r] true [%s, %s] exact=%s :: %s' % (seed, i, op, klo, khi, tlo, thi, exact, text.replace('\n', ' | ')))
    e = max(tot['exact'], 1); ii = max(tot['inner'], 1)
    print('unsound by more than 1e-12: %d; by at most 1e-12 (rounding): %d' % (tot.get('unsound_structural', 0), tot.get('unsound_rounding', 0)))
    print('dags %d errors %d mixed_edges(interval op <- non-interval child) %d interval_outputs %d (exact %d, inner %d) unsound %d demo_unsound %d' % (
        tot['dags'], tot['errors'], tot['mixed_edges'], tot['intervals'], tot['exact'], tot['inner'], tot['unsound'], demo_bad))
    print('exact: mean kernel width %.4f, mean sharp width %.4f, kernel = sharp on %d/%d' % (tot['kw'] / e, tot['sw'] / e, tot['sharp_hits'], tot['exact']))
    print('inner (downstream of a consumed P): mean kernel width %.4f, mean inner-range width %.4f (a lower bound on sharp)' % (tot['kw_in'] / ii, tot['sw_in'] / ii))
    for op, (n, bad, kw, sw) in sorted(tot['by_op'].items()):
        print('  op %s outputs %d unsound %d mean_kernel_width_exact %.4f mean_sharp_width_exact %.4f' % (op, n, bad, kw / max(n, 1), sw / max(n, 1)))
    print('RANDOM_DONE')
