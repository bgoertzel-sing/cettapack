"""Unit tests for the opt-in interval ops of pln_kernel3.c (tvi3.h): I (And), J (Or), N (MP), K (conditional).
Stdlib unittest: python3 -m unittest bench/iv/test_interval_ops.py. Builds the kernel with $CC (default cc/gcc)."""
import os, random, shutil, subprocess, tempfile, unittest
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
    """Random joints over 4 atoms: marginals from the joint, the chained ops' interval must contain the joint's value."""
    def test_random_joints(self):
        rnd = random.Random(1)
        for t in range(150):
            w = [rnd.random() ** 3 for _ in range(16)]; z = sum(w); w = [x / z for x in w]
            P = lambda f: sum(p for k, p in enumerate(w) if f([(k >> i) & 1 for i in range(4)]))
            m = [P(lambda v, i=i: v[i]) for i in range(4)]
            nodes = ['L %r 1' % x for x in m] + ['J 2 0 1', 'I 2 4 2', 'J 2 5 3', 'I 2 0 4', 'K 2 1 4']
            r = run(nodes, [4, 5, 6, 7, 8])
            exact = {4: P(lambda v: v[0] or v[1]), 5: P(lambda v: (v[0] or v[1]) and v[2]),
                     6: P(lambda v: ((v[0] or v[1]) and v[2]) or v[3]), 7: P(lambda v: v[0] and (v[0] or v[1])),
                     8: P(lambda v: v[1] and (v[0] or v[1])) / P(lambda v: v[0] or v[1])}
            for k, e in exact.items():
                self.assertTrue(r[k][2] - 1e-12 <= e <= r[k][3] + 1e-12, (t, k, e, r[k]))
                self.assertTrue(r[k][2] <= r[k][0] <= r[k][3])

if __name__ == '__main__':
    unittest.main()
