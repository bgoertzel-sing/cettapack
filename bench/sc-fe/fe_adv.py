#!/usr/bin/env python3
"""sc-fe Do 5: adversarial fixtures for the fast coverage check. Writes base/edited pairs into the image's examples
dir (imports resolve there), runs fe_check record + fe_base on the base and fe_check check on the edit; for a
COVERED edit also fe_rebuild + fe_verify (the background gate must agree). -> OUT.jsonl
usage: fe_adv.py WORKDIR OUT.jsonl [--no-gate]
Cases (expect): imported specializing predicate (not_covered), imported file that only mentions one in a
definition (not_covered), added spec directive (not_covered), added import (not_covered), changed set-base-rate
(not_covered), inversion-only functor fact TV (covered, gate agree), Exists-body rule CTV (covered, gate agree),
Exists-body atom change (covered, gate agree), fact on an Exists-body functor (covered, gate agree)."""
import sys, os, json, subprocess, re, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'sc-inc'))
from forms import X
from capdiff import IMG
FC = os.environ.get('FE_CHECK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fe_check'))
def rd(w): return open(X + w + '.metta').read()
def sub1(t, a, b):
    assert t.count(a) >= 1, a; return t.replace(a, b, 1)
IMP = '!(import! &self ../petta_chainer)'
S, E, M, R = rd('smokes'), rd('existential_residual'), rd('machine_failure_inversion'), rd('raveninduction')
BASES = {'smokes': S, 'existential_residual': E, 'machine_failure_inversion': M, 'raveninduction': R}
FAB = '!(compileadd smokesKb (: friendAnnaBob'
ERK = '(query 300 existentialExampleKb\n   (: $proof (KnownWitnessDisjunction fido) $tv))'
ERO = '(query 300 existentialExampleKb\n   (: $proof (OtherWitnessEstimate fido) $tv))'
VARR = '\n!(compileadd smokesKb (: fxaVarRule (Implication ($r $x) (Inheritance $x (IntSet cancerous))) (STV 0.5 0.5)))\n'
DUPR = '!(compileadd smokesKb (: fxaRule (Implication (Inheritance $x (IntSet smokes)) (Inheritance $x (IntSet cancerous))) (STV 0.5771 0.4388)))\n'
LIBS = {'sci_fxa_speclib': '!(set-specializing-predicate Symmetric)\n',
        'sci_fxa_specdef': '(= (fxa-helper $p) (set-specializing-predicate $p))\n',
        'sci_fxa_plainlib': '(= (fxa-plain) 1)\n'}
def ED(w, i):   # sc-inc edit script i of workload w, as text
    import edits, tempfile; f = tempfile.NamedTemporaryFile('r', suffix='.metta', delete=False); edits.apply(w, i, f.name); t = open(f.name).read(); os.unlink(f.name); return t
def tv(t, name, old, new): return sub1(t, re.search(r'\(: %s\b[^!]*?%s' % (name, re.escape(old)), t).group(0), re.search(r'\(: %s\b[^!]*?%s' % (name, re.escape(old)), t).group(0).replace(old, new))
CASES = [  # name, base text, edited text, expected verdict
 ('imported_spec', sub1(S, IMP, IMP + '\n!(import! &self sci_fxa_speclib)'), None, 'not_covered'),
 ('imported_spec_definition_only', sub1(S, IMP, IMP + '\n!(import! &self sci_fxa_specdef)'), None, 'not_covered'),
 ('added_spec_directive', S, sub1(S, IMP, IMP + '\n!(set-specializing-predicate Symmetric)'), 'not_covered'),
 ('added_import', S, sub1(S, IMP, IMP + '\n!(import! &self sci_fxa_plainlib)'), 'not_covered'),
 ('changed_base_rate', M, None, 'not_covered'),
 ('inversion_only_functor_tv', M, None, 'covered'),
 ('exists_rule_ctv', E, sub1(E, '(CTV (STV 0.95 0.9) (STV 0.0 1.0))', '(CTV (STV 0.85 0.9) (STV 0.0 1.0))'), 'covered'),
 ('exists_body_atom', E, sub1(E, '(Chases $dog $cat))))', '(Chases $dog $cat) (Cat $cat))))'), 'not_covered'),   # r2: body change = new derivation
 # review-1 r2 fixtures
 ('drop_bang_fact', S, sub1(S, FAB, FAB[1:]), 'not_covered'),                       # F4: form no longer executed
 ('var_head_base_tv', S + VARR, sub1(S + VARR, '(Product Anna Bob) friend) (STV 1.0 0.9)', '(Product Anna Bob) friend) (STV 0.9 0.9)'), 'not_covered'),   # F5 reason path
 ('parallel_rule_add', S, sub1(S, FAB, DUPR + FAB), 'not_covered'),                 # F1: second derivation of a concluded atom
 ('query_budget_change', S, sub1(S, '(query 500 smokesKb', '(query 5 smokesKb'), 'not_covered'),   # review-1 F9: budget changes the search
 ('tv_at_merge', R, None, 'not_covered'),                                           # F1: raveninduction e1 (base has merge/revision)
 # sc-fe-followups Do 1 (review finding 1): any budget change on an existing query is refused; reuse rule for new queries only
 ('er_query_budget_300_to_200', E, sub1(E, ERK, ERK.replace('300', '200')), 'not_covered'),   # 200 is used by another query
 ('er_query_budget_300_to_301', E, sub1(E, ERK, ERK.replace('300', '301')), 'not_covered'),   # unused value (refused in v2 too)
 ('er_query_pattern_and_budget', E, sub1(E, ERK, ERK.replace('300', '200').replace('KnownWitnessDisjunction', 'OtherWitnessEstimate')), 'not_covered'),
 ('er_new_query_reused_budget', E, sub1(E, ERO, ERO + '\n!(query 300 existentialExampleKb\n   (: $proof (KnownWitnessDisjunction luna) $tv))'), 'covered'),
 ('exists_body_functor_fact', E, sub1(E, '(Chases fido luna) (STV 0.03 0.9)', '(Chases fido luna) (STV 0.3 0.9)'), 'not_covered'),   # v3: Chases feeds the
     # KnownWitness OrFormula fold (tv_in_or_fold); covered in v2, the class of P2F's existential_residual e4
 # sc-fe-v3 Do 1: P2F result s2, the 6 covered verdicts that did not hold for the kernel route, and controls
 ('p2f_er_e1_tv_or_witness', E, ED('existential_residual', 1), 'not_covered'),    # tv_in_or_fold:Cat (lunaCat)
 ('p2f_er_e4_tv_or_witness', E, ED('existential_residual', 4), 'not_covered'),    # tv_in_or_fold:Chases (fidoRarelyChasesMilo)
 ('p2f_mfi_e19_query_add_or', M, ED('machine_failure_inversion', 19), 'not_covered'),   # query_add_connective:Or
 ('p2f_mfi_e20_query_add_or', M, ED('machine_failure_inversion', 20), 'not_covered'),
 ('p2f_raven_e19_query_add_ctx', R, ED('raveninduction', 19), 'not_covered'),    # query_add_ctx_ids
 ('p2f_raven_e20_query_add_ctx', R, ED('raveninduction', 20), 'not_covered'),
 ('ctl_er_e2_tv_rule_premise', E, ED('existential_residual', 2), 'covered'),     # Dog: premise of an ExistentialClaim rule, not a witness
 ('ctl_mfi_query_add_atom', M, M + '\n!(collapse (query 300 machineInverseKb (: $proof (Defective feeder) $tv)))\n', 'covered'),   # atom goal, no ctx ids
]
def fill(c):
    n, b, e, x = c
    if n.startswith('imported_spec'): e = sub1(b, '(STV 0.4 0.9)', '(STV 0.45 0.9)')
    if n == 'changed_base_rate':
        m = re.search(r'!\(set-base-rate machineInverseKb[^!]*?(\d\.\d+)', b); e = b[:m.start(1)] + '0.33' + b[m.end(1):]
    if n == 'inversion_only_functor_tv':
        m = re.search(r'\(: observedPressStopped[^!]*?\(STV ([0-9.]+)', b); e = b[:m.start(1)] + '0.85' + b[m.end(1):]
    if n == 'tv_at_merge':
        m = re.search(r'\(: rv1RavenObserved[^!]*?\(STV [0-9.]+ ([0-9.]+)', b); e = b[:m.start(1)] + '0.781' + b[m.end(1):]
    return n, b, e, x
def main():
    wd, out = sys.argv[1], sys.argv[2]; gate = '--no-gate' not in sys.argv; os.makedirs(wd, exist_ok=True)
    for k, v in LIBS.items(): open(X + k + '.metta', 'w').write(v)
    for c in CASES:
        n, b, e, x = fill(c); bp, ep, pref = X + 'sci_fxa_%s_base.metta' % n, X + 'sci_fxa_%s.src.metta' % n, X + 'sci_fxa_%s' % n
        assert b != e, n; open(bp, 'w').write(b); open(ep, 'w').write(e); rec = os.path.join(wd, 'rec', n); os.makedirs(rec, exist_ok=True)
        w = next((k for k, v in BASES.items() if v == b), None)   # unchanged workload base: its 1a capture gives the merge flag
        cap = ['--capture', os.path.join(os.environ['BASECAP_DIR'], w + '.capture.out')] if w and os.environ.get('BASECAP_DIR') else []
        subprocess.run([sys.executable, os.path.join(H, 'fe_base.py'), bp, rec, '--img', IMG, '--routed', '1', '--fe-check', FC] + cap, check=True, stdout=subprocess.DEVNULL)
        r = subprocess.run([FC, 'check', rec, ep], capture_output=True, text=True, errors='replace').stdout.split(); kv = dict(z.split('=', 1) for z in r[2:] if '=' in z)
        R = dict(case=n, expect=x, verdict=r[1], reason=kv.get('reason'), check_ms=float(kv.get('ms', 'nan')), flags=open(os.path.join(rec, 'flags.txt')).read().strip()[:120])
        R['pass_verdict'] = R['verdict'] == x
        if gate and R['verdict'] == 'covered':
            q = subprocess.run([sys.executable, os.path.join(H, 'fe_rebuild.py'), ep, pref, '--memo', os.path.join(wd, 'memo')], capture_output=True, text=True, errors='replace')
            try: j = json.loads(q.stdout.strip().split('\n')[-1])
            except ValueError: j = dict(ok=False); R['rebuild_err'] = q.stderr.strip()[-200:]   # fast rebuild failed -> full path
            R.update(rebuild_ok=j.get('ok'), memo_miss=j.get('memo_miss'))
            if j.get('ok'):
                v = subprocess.run([sys.executable, os.path.join(H, 'fe_verify.py'), ep, pref, '--memo', os.path.join(wd, 'memo'), '--ledger', os.path.join(wd, 'ledger.tsv')], capture_output=True, text=True, errors='replace')
                try: vj = json.loads(v.stdout.strip().split('\n')[-1]); R.update(agree=vj['agree'], mode=vj.get('mode'), gate_ms=vj['gate_ms'])
                except ValueError: R['verify_err'] = v.stderr[-300:]
        open(out, 'a').write(json.dumps(R) + '\n'); print(json.dumps(R), flush=True)
if __name__ == '__main__': main()
