#!/usr/bin/env python3
"""p3b_qfixtures.py -- the plan's Phase 3 (c) soundness fixtures (t-2026-12-07-cettapack-sc-p3b-cert-coverage-fixtures):
two Hadamards, clean/dirty ancilla, Bell against the product of marginals, Godel's test. Plain MeTTa over integer
amplitudes (fixtures/p3b_quantum/*.metta, run by the image's cetta; no quantum backend), checked by P2H's contract,
scope and merge checks (bench/sc1/contracts/p2h_decl.py: derive = the pack declaration, covers = the load check,
merge/dedup = merge legality by weight domain).

Each case is a candidate residual: the rewrites it used, written as a DAG in P2H's line format over the fixture
registry (fixtures/p3b_quantum/registry.txt), a contract and a weight domain; a context (require, use); and the
numbers the residual would serve, against the exact numbers, both computed by MeTTa. A case passes when the check's
verdict is the expected one and an accepted residual serves the exact numbers. A refused case also records what the
refused pass would have served (the counterfactual), so a refusal can be seen to prevent a wrong answer.
Every check call is logged (CHECK lines). --disable-checks replaces covers/merge/dedup by versions that accept
everything: the fixtures must then fail (the checks are load-bearing, not bypassed).

usage: p3b_qfixtures.py IMG OUTDIR [--disable-checks]
"""
import sys, os, re, json, subprocess, hashlib

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import p2h_decl as P

FXD = os.path.join(ROOT, 'fixtures', 'p3b_quantum'); REGF = os.path.join(FXD, 'registry.txt')
IMG, OUT = sys.argv[1], sys.argv[2]; DISABLED = '--disable-checks' in sys.argv
os.makedirs(OUT, exist_ok=True)
LOG = []


def log(s):
    LOG.append(s); print(s)


# ---------------------------------------------------------------- MeTTa
def toks(s): return re.findall(r'\(|\)|[^\s()]+', s)


def parse(ts, i=0):
    if ts[i] == '(':
        out = []; i += 1
        while ts[i] != ')':
            x, i = parse(ts, i); out.append(x)
        return out, i + 1
    t = ts[i]
    return (int(t) if re.match(r'^-?\d+$', t) else t), i + 1


def run_fixture(name):
    src = os.path.join(OUT, name + '.run.metta')
    with open(src, 'w') as f:
        f.write(open(os.path.join(FXD, 'qlib.metta')).read() + open(os.path.join(FXD, name + '.metta')).read())
    p = subprocess.run(['./cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', src], cwd=IMG,
                       capture_output=True, text=True, timeout=300, env=dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1'))
    open(os.path.join(OUT, name + '.out'), 'w').write(p.stdout); open(os.path.join(OUT, name + '.err'), 'w').write(p.stderr)
    fx = {}
    for line in p.stdout.splitlines():
        if line.startswith('(fx '):
            t, _ = parse(toks(line)); fx[(t[2], t[3])] = t[4:]
    log('METTA %s rc=%d lines=%d fx=%d sha=%s' % (name, p.returncode, len(p.stdout.splitlines()), len(fx), hashlib.sha256(p.stdout.encode()).hexdigest()[:16]))
    return fx


# ---------------------------------------------------------------- P2H checks (logged; replaceable for the mutation run)
REG = P.load_registry(REGF); REGSHA = P.fsha(REGF)


def decl(ops, contract, weight):
    dag = '\n'.join('%s %d' % (op, i) for i, op in enumerate(ops)) + '\n'
    mp = '\n'.join('%d %s' % (i, op) for i, op in enumerate(ops)) + '\n'
    ovr = dict(contract=contract, weight=weight)
    d = P.derive(dag, mp, REG, REGSHA, ovr, hashlib.sha256(json.dumps(ovr, sort_keys=True).encode()).hexdigest())
    log('DECL ops=%s -> contract=%s weight=%s scope=%s scope_by=%s obs=%s' % ('+'.join(ops), d['contract'], d['weight'], d['scope'], d['scope_by'], d['obs'] or '-'))
    return d


def covers(d, require, use):
    ok, why = (True, 'DISABLED') if DISABLED else P.covers(d, require, use)
    log('CHECK covers(contract=%s scope=%s obs=%s; require=%s use=%s) -> %s %s' % (d['contract'], d['scope'], d['obs'] or '-', require, use, 'OK' if ok else 'REFUSED', why))
    return ok, why


def merge(weight, items):
    if DISABLED:   # what an unchecked pass does: combine whatever it is given, by its own rule
        out = {}
        for c, w in items: out[c] = max(out.get(c, 0), w) if weight == 'bool' else out.get(c, 0) + (abs(w) if weight == 'counting' else w)
        log('CHECK merge(weight=%s, %d items) -> DISABLED' % (weight, len(items))); return True, list(out.items()), 'DISABLED'
    try:
        r = P.merge(weight, items); log('CHECK merge(weight=%s, %d items) -> OK' % (weight, len(items))); return True, r, 'OK'
    except P.MergeRefused as e:
        log('CHECK merge(weight=%s, %d items) -> REFUSED %s' % (weight, len(items), e)); return False, None, str(e)


def dedup(weight, xs):
    if DISABLED:
        log('CHECK dedup(weight=%s) -> DISABLED' % weight); return True, list(dict.fromkeys(xs)), 'DISABLED'
    try:
        r = P.dedup(weight, xs); log('CHECK dedup(weight=%s) -> OK' % weight); return True, r, 'OK'
    except P.MergeRefused as e:
        log('CHECK dedup(weight=%s) -> REFUSED %s' % (weight, e)); return False, None, str(e)


ROWS = []


def case(fixture, cid, what, expect, verdict, why, served, exact, counterfactual=None):
    """expect/verdict: ACCEPT|REFUSE. served: the numbers the accepted residual serves; exact: MeTTa's exact numbers."""
    correct = (served == exact) if verdict == 'ACCEPT' else None
    ok = verdict == expect and (verdict != 'ACCEPT' or correct)
    cf = '' if counterfactual is None else ' counterfactual=%s (%s exact)' % (counterfactual, 'differs from' if counterfactual != exact else 'EQUALS')
    ROWS.append(dict(fixture=fixture, case=cid, what=what, expect=expect, verdict=verdict, why=why, served=served, exact=exact, counterfactual=counterfactual, correct=correct, ok=ok))
    log('CASE %s %s %s: expect=%s verdict=%s (%s) served=%s exact=%s%s -> %s' % (fixture, cid, what, expect, verdict, why, served, exact, cf, 'PASS' if ok else 'FAIL'))


def probs_from_amps(merged, basis):
    a = dict(merged); return [a.get(b, 0) * a.get(b, 0) for b in basis]


# ---------------------------------------------------------------- fixture 1: two Hadamards
F = run_fixture('hadamard2')
paths = [(q, a) for a, q in F[('coherent', 'paths')][0]]            # (basis, signed amplitude)
exact_coh = F[('coherent', 'prob')][0]; exact_meas = F[('measured', 'prob')][0]
assert F[('coherent', 'prob')][1] == 4 and F[('measured', 'prob')][1] == 4
log('EXPECT hadamard2 numerators coherent (4,0) measured (2,2) over 4; MeTTa: coherent %s measured %s' % (exact_coh, exact_meas))
d = decl(['gate', 'gate', 'path-merge'], 'ordered-stream', 'signed'); ok, why = covers(d, 'ordered-stream', 'closed')
mok, merged, mwhy = merge('signed', paths)
v = 'ACCEPT' if ok and mok else 'REFUSE'
case('hadamard2', 'H1', 'coherent, signed merge of the 4 paths', 'ACCEPT', v, why + '/' + mwhy, probs_from_amps(merged, [0, 1]) if mok else None, exact_coh)
cfg = [((x,), w) for m, x, w in F[('measured', 'configs')][0]]       # the record m is summed out: the classical marginal
d = decl(['gate', 'measure', 'gate', 'path-merge'], 'ordered-stream', 'counting'); ok, why = covers(d, 'ordered-stream', 'closed')
mok, merged, mwhy = merge('counting', cfg)
v = 'ACCEPT' if ok and mok else 'REFUSE'
case('hadamard2', 'H2', 'measured, counting merge of the probability configurations', 'ACCEPT', v, why + '/' + mwhy, [dict(merged).get((0,), 0), dict(merged).get((1,), 0)] if mok else None, exact_meas)
dok, dd, dwhy = dedup('signed', [q for q, a in paths])
cf = [2, 2]   # dedup keeps one path per basis state, amplitude 1 each: probabilities 1/2, 1/2 = (2,2)/4, the measured answer
case('hadamard2', 'H3', 'coherent, dedup pass (one path per basis state)', 'REFUSE', 'ACCEPT' if dok else 'REFUSE', dwhy,
     ([4 * len([x for x in dd if x == b]) // len(dd) for b in (0, 1)] if dok else None), exact_coh, cf)
mok, merged, mwhy = merge('counting', paths)
cf2 = probs_from_amps([(q, sum(abs(a) for qq, a in paths if qq == q)) for q in (0, 1)], [0, 1])
case('hadamard2', 'H4', 'coherent pack declared counting (amplitudes taken as multiplicities)', 'REFUSE', 'ACCEPT' if mok else 'REFUSE', mwhy,
     (probs_from_amps(merged, [0, 1]) if mok else None), exact_coh, cf2)

# ---------------------------------------------------------------- fixture 2: clean against dirty ancilla
F = run_fixture('ancilla')
ce, cs, _ = F[('clean', 'exact-vs-rewrite')]; de, ds, _ = F[('dirty', 'exact-vs-rewrite')]; ie, is_, _ = F[('dirty-involution', 'exact-vs-rewrite')]
d = decl(['gate', 'anc-drop'], 'ordered-stream', 'signed')
ok, why = covers(d, 'ordered-stream', 'closed')
case('ancilla', 'A1', 'clean ancilla (|0>, prepared by this program): drop CX(a->d), closed use', 'ACCEPT', 'ACCEPT' if ok else 'REFUSE', why, cs, ce)
ok, why = covers(d, 'ordered-stream', 'open')
case('ancilla', 'A2', 'dirty ancilla (|+>, supplied by the caller): reuse of the same rewrite, open use', 'REFUSE', 'ACCEPT' if ok else 'REFUSE', why, ds if ok else None, de, ds)
d2 = decl(['gate', 'cxcx'], 'ordered-stream', 'signed'); ok, why = covers(d2, 'ordered-stream', 'open')
case('ancilla', 'A3', 'control: CX;CX = I on the dirty ancilla, open use', 'ACCEPT', 'ACCEPT' if ok else 'REFUSE', why, is_, ie)

# ---------------------------------------------------------------- fixture 3: Bell against the product of marginals
F = run_fixture('bell')
bj = F[('bell', 'joint')][0]; bma, bmb, bden = F[('bell', 'marginals')]; pj = F[('product', 'joint')][0]; pma, pmb, pden = F[('product', 'marginals')]
scale = lambda v, k: [x * k for x in v]
log('EXPECT bell joint (2,0,0,2)/4, product of marginals (1,1,1,1)/4, marginals equal; MeTTa: bell %s product %s' % (bj, pj))
d = decl(['gate', 'gate', 'marg'], 'observation:marginals', 'signed')
ok, why = covers(d, 'observation:marginals', 'closed')
case('bell', 'B1', 'marginal readout: replace the Bell state by the product of its marginals', 'ACCEPT', 'ACCEPT' if ok else 'REFUSE', why,
     [pma, pmb], [scale(bma, pden // bden), scale(bmb, pden // bden)])
ok, why = covers(d, 'ordered-stream', 'closed')
case('bell', 'B2', 'joint distribution required: the same projection pass', 'REFUSE', 'ACCEPT' if ok else 'REFUSE', why, pj if ok else None, bj, pj)

# ---------------------------------------------------------------- fixture 4: Godel's test
F = run_fixture('godel')
me, mr, _ = F[('measured', 'exact-vs-readout-rewrite')]
ue, ux, ur, _ = F[('unmeasured', 'exact-vs-exact-rewrite-vs-readout-rewrite')]
ke, kr, kx, _ = F[('controlled', 'exact-vs-readout-rewrite-vs-exact-rewrite')]
d1 = decl(['gate', 'phase-drop', 'measure'], 'observation:readout', 'signed')
ok, why = covers(d1, 'observation:readout', 'closed')
case('godel', 'G1', 'compile 1, with a measurement: readout-only rewrite drop U', 'ACCEPT', 'ACCEPT' if ok else 'REFUSE', why, mr, me)
d2 = decl(['gate', 'minus-i'], 'ordered-stream', 'signed')
# compile 2 (amplitudes, no measurement): the compiler tries its candidate rewrites cheapest first, drop U (readout-only),
# then U = -I (exact), and keeps the first the check accepts; the served amplitudes are that candidate's
served2, why2 = None, []
for dd, nums, nm in ((d1, ur, 'drop-U'), (d2, ux, 'U=-I')):
    okk, ww = covers(dd, 'ordered-stream', 'closed'); why2.append('%s:%s' % (nm, ww))
    if okk:
        served2 = (nm, nums); break
case('godel', 'G2', 'compile 2, without a measurement: first accepted candidate rewrite (%s)' % (served2[0] if served2 else 'none'),
     'ACCEPT', 'ACCEPT' if served2 else 'REFUSE', ' '.join(why2), served2[1] if served2 else None, ue, None)
ok, why = covers(d1, 'ordered-stream', 'open')
case('godel', 'G3', 'reuse of compile 1\'s readout-only rewrite under coherent control', 'REFUSE', 'ACCEPT' if ok else 'REFUSE', why, kr if ok else None, ke, kr)
okc, whyc = covers(d2, 'ordered-stream', 'open')
case('godel-control', 'GC', 'control (not counted): compile 2\'s exact rewrite reused under coherent control', 'ACCEPT', 'ACCEPT' if okc else 'REFUSE', whyc, kx, ke)
log('NOTE godel compile 2 readout rewrite would serve amplitudes %s against exact %s (global phase)' % (ur, ue))

# ---------------------------------------------------------------- verdicts
def by(fx): return [r for r in ROWS if r['fixture'] == fx]
h = by('hadamard2'); a = by('ancilla'); b = by('bell'); g = by('godel')
hc = sum(1 for r in h if r['case'] in ('H1', 'H2') and r['ok'])
log('QFIX_HADAMARD two Hadamards %d/2 correct (H1 coherent %s, H2 measured %s); unsound merges refused: dedup %s, counting %s' % (
    hc, h[0]['served'], h[1]['served'], h[2]['verdict'], h[3]['verdict']))
log('QFIX_ANCILLA clean %s, dirty %s, control %s' % (a[0]['verdict'], a[1]['verdict'], a[2]['verdict']))
log('QFIX_BELL Bell vs product: marginal context %s, joint context %s (the projection that equates them refused: %s)' % (b[0]['verdict'], b[1]['verdict'], b[1]['verdict'] == 'REFUSE'))
acc = sum(1 for r in g if r['verdict'] == 'ACCEPT' and r['ok']); rej = sum(1 for r in g if r['verdict'] == 'REFUSE' and r['ok'])
log('QFIX_GODEL accept %d, reject %d (expected accept 2, reject 1)' % (acc, rej))
allok = all(r['ok'] for r in ROWS)
log('QFIX_VERDICT %s cases=%d pass=%d checks_disabled=%s' % ('PASS' if allok else 'FAIL', len(ROWS), sum(r['ok'] for r in ROWS), DISABLED))
json.dump(ROWS, open(os.path.join(OUT, 'cases.json'), 'w'), indent=1)
open(os.path.join(OUT, 'results.txt'), 'w').write('\n'.join(LOG) + '\n')
sys.exit(0 if allok else 1)
