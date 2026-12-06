"""Unit tests for the opt-in interval ops of pln_kernel3.c (tvi3.h): I (And), J (Or), N (MP), K (conditional).
Stdlib unittest: python3 -m unittest bench/iv/test_interval_ops.py. Builds the kernel with $CC (default cc/gcc)."""
import json, os, random, shutil, subprocess, sys, tempfile, unittest
from fractions import Fraction as F
HERE = os.path.dirname(os.path.abspath(__file__)); KDIR = os.path.join(HERE, '..', 's1', 'kernel')
TMP = tempfile.mkdtemp(prefix='.ivt', dir=HERE)  # not /tmp: it may be mounted noexec
BIN = os.environ.get('K3_BIN') or os.path.join(TMP, 'k3')

def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)

def setUpModule():
    if not os.environ.get('K3_BIN'):
        cc = os.environ.get('CC') or shutil.which('cc') or shutil.which('gcc')
        subprocess.run([cc, '-O2', '-o', BIN, os.path.join(KDIR, 'pln_kernel3.c'), '-lm'], check=True)

def run(nodes, q):
    """nodes: list of op lines without ids ('L 0.75 1', 'I 2 0 1', ...); q: node ids. Returns {id: tuple}."""
    lines = ['N %d' % len(nodes)] + ['%s %d %s' % (n.split()[0], i, ' '.join(n.split()[1:])) for i, n in enumerate(nodes)]
    lines.append('Q 0 %d %s' % (len(q), ' '.join(map(str, q))))
    out = subprocess.run([BIN], input='\n'.join(lines) + '\n', capture_output=True, text=True, check=True).stdout
    res = {}
    for ln in out.split('\n'):
        t = ln.split()
        if t and t[0] == 'Q': res[int(t[2])] = tuple(float(x) for x in t[3:]) if t[3] != 'empty' else 'empty'
    return res

class Canary(unittest.TestCase):
    def test_triage_canary(self):  # A=0.75, B=0.5: And 0.375 in [0.25, 0.5], Or 0.875 in [0.75, 1]
        r = run(['L 0.75 1', 'L 0.5 1', 'I 2 0 1', 'J 2 0 1', 'A 2 0 1', 'B 2 0 1'], [2, 3, 4, 5])
        self.assertEqual((r[2][0], r[2][2], r[2][3]), (0.375, 0.25, 0.5))
        self.assertEqual((r[3][0], r[3][2], r[3][3]), (0.875, 0.75, 1.0))
        self.assertEqual(r[2][:2], r[4]); self.assertEqual(r[3][:2], r[5])  # point and confidence = bit-exact A/B

class Edges(unittest.TestCase):
    def iv(self, op, a, b, ca=1, cb=1):
        r = run(['L %r %r' % (a, ca), 'L %r %r' % (b, cb), '%s 2 0 1' % op], [2])[2]
        self.assertTrue(r[2] <= r[0] <= r[3]); return r[2], r[3]
    def test_zero_one(self):
        self.assertEqual(self.iv('I', 0.0, 0.6), (0.0, 0.0)); self.assertEqual(self.iv('I', 1.0, 0.6), (0.6, 0.6))
        self.assertEqual(self.iv('J', 0.0, 0.6), (0.6, 0.6)); self.assertEqual(self.iv('J', 1.0, 0.6), (1.0, 1.0))
        self.assertEqual(self.iv('I', 1.0, 1.0), (1.0, 1.0)); self.assertEqual(self.iv('J', 0.0, 0.0), (0.0, 0.0))
    def test_sum_exactly_one(self):
        for a, b in ((0.5, 0.5), (0.25, 0.75), (0.3, 0.7)):
            lo, hi = self.iv('I', a, b); self.assertEqual(lo, 0.0); self.assertEqual(hi, min(a, b))
            lo, hi = self.iv('J', a, b); self.assertEqual(lo, max(a, b)); self.assertEqual(hi, 1.0)
    def test_c_zero_input_is_unknown(self):
        self.assertEqual(self.iv('I', 0.7, 0.5, cb=0), (0.0, 0.7)); self.assertEqual(self.iv('J', 0.7, 0.5, cb=0), (0.7, 1.0))
        r = run(['L 0.7 1', 'L 0.5 0', 'I 2 0 1'], [2])[2]; self.assertEqual(r[1], 0.0)  # confidence as A: 0
    def test_mp_unknown_branch(self):  # a=0.75, P=(1,1), N=(0.5,0): [0.75, 1]; both branches known -> point
        r = run(['L 0.75 1', 'N 0 1 1 0.5 0', 'N 0 1 1 0 1', 'M 0 1 1 0.5 0'], [1, 2, 3])
        self.assertEqual(r[1][2:], (0.75, 1.0)); self.assertEqual(r[2][2:], (0.75, 0.75)); self.assertEqual(r[1][:2], r[3])
        r = run(['L 0.75 0', 'N 0 1 1 0 1'], [1])[1]; self.assertEqual(r[2:], (0.0, 1.0))  # unknown antecedent
    def test_conditional(self):
        r = run(['L 0.75 1', 'L 0.5 1', 'K 2 0 1'], [2])[2]; self.assertEqual(r[2:], (0.5, 1.0)); self.assertEqual(r[0], 0.75)
        r = run(['L 0.75 1', 'L 0.0 1', 'K 2 0 1'], [2])[2]; self.assertEqual(r[2:], (0.0, 1.0))
        r = run(['L 0.75 1', 'L 0.5 0', 'K 2 0 1'], [2])[2]; self.assertEqual(r[2:], (0.0, 1.0)); self.assertEqual(r[1], 0.0)

class Soundness(unittest.TestCase):
    """Random joints over 4 atoms: marginals from the joint, the chained ops' interval must contain the joint's value.
    The joint is dyadic (k / 2^20), so the marginals are exact doubles and the check is exact (no tolerance)."""
    def test_random_joints(self):
        rnd = random.Random(1)
        for t in range(150):
            k = [rnd.randint(0, 1000) ** 2 for _ in range(16)]; z = sum(k); k = [x * 2 ** 20 // z for x in k]; k[0] += 2 ** 20 - sum(k)
            w = [F(x, 2 ** 20) for x in k]
            P = lambda f: sum(p for k, p in enumerate(w) if f([(k >> i) & 1 for i in range(4)]))
            m = [P(lambda v, i=i: v[i]) for i in range(4)]
            nodes = ['L %r 1' % float(x) for x in m] + ['J 2 0 1', 'I 2 4 2', 'J 2 5 3', 'I 2 0 4', 'K 2 1 4']
            r = run(nodes, [4, 5, 6, 7, 8])
            exact = {4: P(lambda v: v[0] or v[1]), 5: P(lambda v: (v[0] or v[1]) and v[2]),
                     6: P(lambda v: ((v[0] or v[1]) and v[2]) or v[3]), 7: P(lambda v: v[0] and (v[0] or v[1])),
                     8: P(lambda v: v[1] and (v[0] or v[1])) / P(lambda v: v[0] or v[1])}
            for q, e in exact.items():
                if q == 8 and P(lambda v: v[0] or v[1]) == 0: continue
                self.assertTrue(F(r[q][2]) <= e <= F(r[q][3]), (t, q, e, r[q]))
                self.assertTrue(r[q][2] <= r[q][0] <= r[q][3])

class OutwardRounding(unittest.TestCase):
    """Review finding 4: endpoints that are not doubles (1/3, 2/3) are enclosed exactly; exact ones stay exact."""
    def test_thirds(self):  # P(x | e) with x = 1/4, e = 3/4: [0, 1/3]; x = 1/2, e = 3/4: [1/3, 2/3]
        r = run(['L 0.25 1', 'L 0.75 1', 'K 2 0 1', 'L 0.5 1', 'K 2 3 1'], [2, 4])
        self.assertTrue(F(r[2][3]) >= F(1, 3) and r[2][2] == 0.0, r[2])
        self.assertTrue(F(r[4][2]) <= F(1, 3) and F(r[4][3]) >= F(2, 3), r[4])
        self.assertEqual(r[4][3], 0.6666666666666667)  # one ulp above 2/3, not 0.6666666666666666
    def test_exact_stays_exact(self):
        r = run(['L 0.6 1', 'L 1.0 1', 'I 2 0 1', 'L 0.75 1', 'L 0.5 1', 'I 2 3 4'], [2, 5])
        self.assertEqual(r[2][2:], (0.6, 0.6)); self.assertEqual(r[5][2:], (0.25, 0.5))

class MixedDags(unittest.TestCase):
    """Review finding 1: an interval op over R, O, P, X, G, C, V, W (and A, B, M) children. Checked against the exact
    rational oracle (exact_oracle.py: LP over the enumerated joint worlds, independent of tvi3.h), no tolerance."""
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, HERE); import random_mixed; cls.rm = random_mixed
    def test_reviewer_demo(self):  # And(a,b) through R, then And with a: true range [1/4, 1/2] (R = its child's event)
        text, kr, recs, same = self.rm.demo(BIN)
        self.assertEqual(same, (F(1, 4), F(1, 2)))
        self.assertTrue(F(kr[4][2]) <= F(1, 4) and F(kr[4][3]) >= F(1, 2), kr[4])
        self.assertTrue(all(x[7] for x in recs), recs)
    def test_each_op_under_an_interval_op(self):
        for op in ('R 1 2', 'O 1 2', 'X 1 2', 'G 1 2', 'P 2 0', 'C 2 0.6 1 0.5 1 0.9 1', 'V 2 0.6 1 0.5 1 0.7 1 0.2 1',
                   'W 2 0.6 1 0.5 1 0.7 1', 'A 2 2 0', 'B 2 2 0', 'M 2 0.9 1 0.2 1'):
            nodes = ['L 0.75 1', 'L 0.5 1', 'I 2 0 1', op.split()[0] + ' ' + ' '.join(op.split()[1:]), 'I 2 0 3', 'J 2 1 3', 'N 3 0.8 1 0.1 1']
            text = 'N %d\n%s\nQ 0 %d %s\n' % (len(nodes), '\n'.join('%s %d %s' % (n.split()[0], i, ' '.join(n.split()[1:])) for i, n in enumerate(nodes)), len(nodes), ' '.join(map(str, range(len(nodes)))))
            recs = self.rm.check(BIN, text)
            self.assertTrue(recs and all(x[7] for x in recs), (op, [x for x in recs if not x[7]]))
    def test_random_mixed(self):
        bad = []; n = 0
        for seed in range(300):
            text = self.rm.gen(random.Random(10 ** 6 + seed)); recs = self.rm.check(BIN, text); n += len(recs)
            bad += [(seed, x) for x in recs if not x[7]]
        self.assertEqual(bad, []); self.assertGreater(n, 500)

@unittest.skipUnless(os.environ.get('CGB_SRC'), 'set CGB_SRC to the ChainerGame-benchmarks src (fetch_suite.py)')
class ChainerGameUnknownDependence(unittest.TestCase):
    """The suite's unknown-dependence fixture (s, seed 1; the full s/m/l x 1-3 run is run_credal.py): every kernel
    interval contains the suite's sharp interval from its checked certificates, compared exactly."""
    def test_fixture_s1(self):
        os.environ['K3_BIN'] = BIN; sys.path.insert(0, HERE)
        import credal_kernel as ck
        from probes import credal
        cfg = credal.GameConfig(size='s', seed=1); b = ck.KernelCredal(True); credal.run_game(cfg, b)
        pool = [p for p in credal.load() if p.size == 's']; chosen = random.Random(1).sample(pool, min(20, len(pool)))
        self.assertEqual(len(b.log), 20)
        for x in b.log:
            p = chosen[int(x[0][1:]) - 1]; lo, hi = credal.sharp(p); t = x[2]
            self.assertTrue(F(t[3]) <= lo and hi <= F(t[4]), (x, lo, hi))

if __name__ == '__main__':
    unittest.main()
