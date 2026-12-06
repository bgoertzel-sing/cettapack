#!/usr/bin/env python3
"""sc-p1 acceptance 5: cache invalidation. From PROG make 50 seeded single-atom KB edits (add a fact, remove a fact,
change a fact's TV; cycled), 1 rule edit (rule TV changed) and 1 kernel rebuild (kernel binary with a different build
id). Every variant must give a static signature different from the base and from every other variant, and a
`sigcache.py build` of it must give a DAG/map byte-equal to a direct export (0 stale answers). Controls: a comment +
whitespace edit keeps sig and qsig; a query edit keeps sig and changes qsig.
  inval_test.py PROG WORKDIR --exporter E --kernel CETTA [--deny F]... [--seed N]
"""
import sys, os, random, argparse, subprocess, filecmp, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sigcache import tok, parse, S, is_query, signature, qkb, get_or_build
tops = parse   # p1a review 3 item 5: sigcache has no tops; parse(tok(src)) gives the same top-level list ('!' tokens kept)
def sig3(p, exporter, kernel, deny):
    # sigcache.signature now returns a dict and takes one deny file; adapt to the (sig, query-sig, info) triple
    d = [x for x in deny if x]; assert len(d) <= 1, 'one --deny file (sigcache.signature takes one)'
    r = signature(p, exporter, kernel, deny=d[0] if d else None); return r['sig'], r['dyn'], r
def emit(fs): return ''.join(('!' if f == '!' else S(f) + '\n') for f in fs)
def body(f): return f[2] if isinstance(f, list) and len(f) == 3 and f[0] == 'compileadd' and isinstance(f[2], list) and f[2][:1] == [':'] else None
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('prog'); ap.add_argument('work'); ap.add_argument('--exporter', required=True)
    ap.add_argument('--kernel', required=True); ap.add_argument('--deny', action='append', default=[]); ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args(); R = random.Random(a.seed); os.makedirs(a.work, exist_ok=True)
    src = open(a.prog).read(); fs = tops(tok(src))
    facts = [i for i, f in enumerate(fs) if body(f) and body(f)[3][:1] == ['STV'] and not (isinstance(body(f)[2], list) and body(f)[2][:1] == ['Implication'])]
    rules = [i for i, f in enumerate(fs) if body(f) and isinstance(body(f)[2], list) and body(f)[2][:1] == ['Implication']]
    assert facts, 'no ground STV facts in ' + a.prog
    V = []                                   # (label, program text, kernel path)
    for n in range(50):
        g = [list(map(lambda x: x, f)) if isinstance(f, list) else f for f in fs]; kind = ('add', 'remove', 'tv')[n % 3]
        i = R.choice(facts); b = [list(x) if isinstance(x, list) else x for x in body(g[i])]
        if kind == 'tv':
            b[3] = ['STV', b[3][1], '%.6f' % R.uniform(0.05, 0.85)]; g[i] = [g[i][0], g[i][1], b]
        elif kind == 'remove':
            g = [x for j, x in enumerate(g) if not (j == i or (j == i - 1 and x == '!'))]
        else:
            nb = [':', 'scInvalAdd%d' % n, ['Inheritance', 'scInvalAtom%d' % n, 'scInvalConcept'], ['STV', '0.9', '0.9']]
            g = g + ['!', ['compileadd', g[i][1], nb]]
        V.append(('%s#%d@%d' % (kind, n, i), emit(g), a.kernel))
    if rules:
        g = list(fs); i = rules[0]; b = list(body(g[i])); tv = b[3]
        b[3] = [tv[0]] + [(['STV', '0.5', '0.5'] if isinstance(t, list) else t) for t in tv[1:]] if tv[0] == 'CTV' else ['STV', '0.123', '0.9']
        g[i] = [g[i][0], g[i][1], b]; V.append(('rule@%d' % i, emit(g), a.kernel))
    k2 = os.path.join(a.work, 'cetta.rebuilt'); shutil.copyfile(a.kernel, k2)
    with open(k2, 'ab') as o: o.write(b'\0sc-p1 rebuilt kernel build id\n')
    V.append(('kernel-rebuild', emit(fs), k2))
    base_p = os.path.join(a.work, 'base.metta'); open(base_p, 'w').write(emit(fs))
    s0, q0, _ = sig3(base_p, a.exporter, a.kernel, a.deny)
    ctl = os.path.join(a.work, 'ctl_ws.metta'); open(ctl, 'w').write('; comment\n' + emit(fs).replace('\n', '\n\n'))
    s1, q1, _ = sig3(ctl, a.exporter, a.kernel, a.deny); print('control ws/comment: sig_same=%s qsig_same=%s' % (s1 == s0, q1 == q0))
    qi = [i for i, f in enumerate(fs) if is_query(f)]
    if qi:
        # the static signature keys each query by its KB (QUERY@kb), so the control edit keeps the query's KB
        kq = qkb(fs[qi[0]]); g = list(fs); g[qi[0]] = ['collapse', ['query', '1', kq, [':', '$p', 'scInvalQ', '$tv']]] ; qc = os.path.join(a.work, 'ctl_q.metta'); open(qc, 'w').write(emit(g))
        s2, q2, _ = sig3(qc, a.exporter, a.kernel, a.deny); print('control query edit: sig_same=%s qsig_changed=%s' % (s2 == s0, q2 != q0))
    seen = {s0: 'base'}; ok = stale = 0; cache = os.path.join(a.work, 'cache')
    for lab, text, kern in V:
        p = os.path.join(a.work, 'v.metta'); open(p, 'w').write(text); s, q, _ = sig3(p, a.exporter, kern, a.deny)
        fresh = s not in seen; seen.setdefault(s, lab)
        # sigcache has no 'build' subcommand any more: build in-process, then copy the cached dag/map
        _, _, cdag, cmap, _ = get_or_build(p, cache, a.exporter, kern, None, ([d for d in a.deny if d] or [None])[0])
        shutil.copyfile(cdag, os.path.join(a.work, 'c.dag')); shutil.copyfile(cmap, os.path.join(a.work, 'c.map'))
        with open(os.path.join(a.work, 'd.dag'), 'w') as o:
            subprocess.run([sys.executable, a.exporter, p, os.path.join(a.work, 'd.map')], stdout=o, check=True, env=dict(os.environ, PYTHONHASHSEED='0'))
        same = filecmp.cmp(os.path.join(a.work, 'c.dag'), os.path.join(a.work, 'd.dag'), False) and filecmp.cmp(os.path.join(a.work, 'c.map'), os.path.join(a.work, 'd.map'), False)
        ok += fresh; stale += not same; print('%-22s sig=%s new=%s cache==direct=%s' % (lab, s[:12], fresh, same))
    print('RESULT variants=%d new_sig=%d stale=%d' % (len(V), ok, stale)); return 0 if ok == len(V) and stale == 0 else 1
if __name__ == '__main__': sys.exit(main())
