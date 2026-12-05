"""Minimal ChainerGame adapter for the unknown-dependence family (probes/credal.py), kernel path only.
Each round: the round's public statements (the suite's own rules() / premise_facts()) go into a pack file, export_kb3.py
grounds it, pln_kernel3 evaluates it. Flag on: the pack carries (cettapack-contract interval-andor), answers are Bounded.
Prediction (no evidence): the query atom's node. Diagnosis (evidence on a derived atom E): flag off, the evidence fact
is in the pack and the kernel's default answer for the query atom is used; flag on, the evidence fact is left out,
X and E are both exported and a K node (P(X|E) interval, tvi3.h) is appended to the DAG.
Suite: zariuq/ChainerGame-benchmarks at SUITE_COMMIT (fetch_suite.py), scored by its own run_game / _score."""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SUITE_COMMIT = '75f1ca9a95b6394b7fb593642796aff4729230f9'
SUITE_SRC = os.environ.get('CGB_SRC') or os.path.join(ROOT, '..', 'deps', 'cgb', 'ChainerGame-benchmarks-' + SUITE_COMMIT, 'src')
sys.path.insert(0, SUITE_SRC)
from probes import credal  # noqa: E402
from supplynet.game import Bounded  # noqa: E402
EXPORTER = os.path.join(ROOT, 'bench', 's1', 'kernel', 'export_kb3.py')
KERNEL = os.environ.get('K3_BIN', os.path.join(ROOT, 'bench', 's1', 'kernel', 'pln_kernel3'))

def kernel_answers(dag_text):
    out = subprocess.run([KERNEL], input=dag_text, capture_output=True, text=True, check=True).stdout
    res = {}
    for ln in out.split('\n'):
        t = ln.split()
        if not t or t[0] != 'Q' or t[2] == 'none' or t[3] == 'empty': continue
        res.setdefault(int(t[1]), []).append((int(t[2]),) + tuple(float(x) for x in t[3:]))
    return res

class KernelCredal:
    def __init__(self, interval=True, workdir=None):
        self.interval = interval; self.name = 'kernel-interval' if interval else 'kernel-default'
        self.workdir = workdir or tempfile.mkdtemp(prefix='cgk'); self.log = []
    def begin(self, problems, rates, history):
        self.problems = problems
    def pack(self, name, problem, queries, with_evidence):
        rules = credal.rules(credal.Problems({name: problem}))
        facts = [f for f in credal.premise_facts(problem, name) if with_evidence or not f.startswith('(: evidence-')]
        lines = ['(cettapack-contract interval-andor)'] if self.interval else []
        lines += ['!(compileadd kb %s)' % x for x in rules + facts]
        lines += ['!(query 100 kb %s)' % credal.query((*q, name)) for q in queries]
        return '\n'.join(lines) + '\n'
    def export(self, name, text):
        p = os.path.join(self.workdir, name + ('.iv' if self.interval else '.pt'))
        open(p + '.metta', 'w').write(text)
        dag = subprocess.run([sys.executable, EXPORTER, p + '.metta', p + '.map'], capture_output=True, text=True, check=True).stdout
        return dag
    def beliefs(self, observation, keys, budget):
        name = observation.period; problem = self.problems.by_name[name]; out = {}
        diag = bool(problem.evidence)
        if diag and self.interval:
            dag = self.export(name, self.pack(name, problem, [problem.query, problem.evidence[0]], False))
            head, *body = dag.rstrip('\n').split('\n'); n = int(head.split()[1])
            ops = [l for l in body if not l.startswith('Q ')]; qs = [l for l in body if l.startswith('Q ')]
            ids = [l.split()[3:] for l in qs]  # Q qi k ids..
            if len(ids) == 2 and len(ids[0]) == 1 and len(ids[1]) == 1:  # one candidate each (no revision needed)
                dag = 'N %d\n%s\nK %d 2 %s %s\nQ 0 1 %d\n' % (n + 1, '\n'.join(ops), n, ids[0][0], ids[1][0], n)
            else:
                self.log.append((name, 'diag-shape', ids)); return out
        else:
            dag = self.export(name, self.pack(name, problem, [problem.query], True))
        ans = kernel_answers(dag).get(0, [])
        if not ans: self.log.append((name, 'no-answer')); return out
        best = max(ans, key=lambda a: a[2])  # the suite keeps the highest-confidence answer
        s = best[1]
        for key in keys:
            out[key] = Bounded(s, best[3], best[4]) if len(best) >= 5 else s
        self.log.append((name, 'diag' if diag else 'pred', best))
        return out
    def resolve(self, period, observation):
        pass
