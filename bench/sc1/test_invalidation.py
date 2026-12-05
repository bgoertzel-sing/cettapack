#!/usr/bin/env python3
"""sc-p1 acceptance 5: 50 seeded single-atom KB edits (add/remove/TV change) + 1 rule edit +
1 kernel rebuild must ALL change the signature and give MISS (rebuild); 0 stale answers (no HIT).
Controls: comment/whitespace-only rewrite keeps the signature (HIT).
Usage: test_invalidation.py EXAMPLE EXPORTER KERNEL TVLIB WORKDIR [SEED]"""
import sys, os, random, shutil, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sigcache as sc
ex, exporter, kernel, tvlib, wd = sys.argv[1:6]; seed = int(sys.argv[6]) if len(sys.argv) > 6 else 1204
rng = random.Random(seed); os.makedirs(wd, exist_ok=True); cache = os.path.join(wd, 'cache')
forms = [f for f in sc.parse(sc.tok(open(ex).read())) if isinstance(f, list)]
def is_fact(f): return f[0]=='compileadd' and len(f)==3 and isinstance(f[2],list) and f[2][0]==':' and isinstance(f[2][3],list) and f[2][3][0]=='STV' and not (isinstance(f[2][2],list) and f[2][2][0]=='Implication')
def is_rule(f): return f[0]=='compileadd' and len(f)==3 and isinstance(f[2],list) and f[2][0]==':' and isinstance(f[2][2],list) and f[2][2][0]=='Implication'
def write(fs, p, noise=False):
    with open(p, 'w') as o:
        for f in fs: o.write((';; noise\n' if noise else '') + sc.S(f) + ('\n\n' if noise else '\n'))
def run(fs, tag, kern=kernel, noise=False):
    p = os.path.join(wd, tag + '.metta'); write(fs, p, noise)
    st, key, dag, mp, ms = sc.get_or_build(p, cache, exporter, kern, tvlib)
    return st, key
facts = [i for i, f in enumerate(forms) if is_fact(f)]; rules = [i for i, f in enumerate(forms) if is_rule(f)]
assert facts and rules, 'example needs facts and rules: %d facts %d rules' % (len(facts), len(rules))
st0, k0 = run(forms, 'base'); stc, kc = run(forms, 'control', noise=True)
res = {'example': ex, 'seed': seed, 'n_facts': len(facts), 'n_rules': len(rules), 'base': st0,
       'control_same_sig': kc == k0 and stc == 'HIT', 'edits': []}
seen = {k0}
picks = rng.sample(facts, 50)  # distinct facts: every edit is a different KB (with replacement, two removals of one fact are the same KB and HIT correctly)
def cp(x): return [cp(y) for y in x] if isinstance(x, list) else x
for e in range(50):
    fs = cp(forms); kind = ['add', 'remove', 'tv'][e % 3]; i = picks[e]
    if kind == 'add':
        nf = cp(fs[i]); nf[2][1] = 'sc1edit%d' % e; nf[2][2] = ['Inheritance', 'sc1x%d' % e, 'sc1y%d' % e]; fs.insert(i + 1, nf)
    elif kind == 'remove': del fs[i]
    else:
        tv = fs[i][2][3]; old = tv[1]; tv[1] = repr(round(min(1.0, max(0.0, float(old) + rng.choice([-1, 1]) * rng.uniform(0.01, 0.2))), 4))
        if tv[1] == old: tv[1] = repr(round(1.0 - float(old), 4)) if float(old) != 0.5 else '0.51'
    st, k = run(fs, 'e%02d' % e)
    res['edits'].append({'e': e, 'kind': kind, 'form': i, 'status': st, 'new_key': k not in seen}); seen.add(k)
fs = cp(forms); r = fs[rng.choice(rules)][2]; tv = r[3]
if tv[0] == 'STV': tv[1] = repr(round(1.0 - float(tv[1]), 4)) if float(tv[1]) != 0.5 else '0.51'
else: tv[1][1] = repr(round(1.0 - float(tv[1][1]), 4)) if float(tv[1][1]) != 0.5 else '0.51'
st, k = run(fs, 'rule'); res['edits'].append({'e': 'rule', 'kind': 'rule', 'status': st, 'new_key': k not in seen}); seen.add(k)
k2 = os.path.join(wd, 'kernel_rebuilt'); shutil.copy(kernel, k2); open(k2, 'ab').write(b'\n# rebuild\n')
st, k = run(forms, 'kernel', kern=k2); res['edits'].append({'e': 'kernel', 'kind': 'kernel', 'status': st, 'new_key': k not in seen}); seen.add(k)
# v3: replayed static output depends on the chainer build too. With CHAINER=<image dir>, the key includes it, and a
# one-byte edit of one chainer source must also give a new key (53 variants then).
CH = os.environ.get('CHAINER')
if CH:
    ch2 = os.path.join(wd, 'chainer_edit'); shutil.rmtree(ch2, ignore_errors=True); os.makedirs(os.path.join(ch2, 'lib'))
    for r_, _, ns in os.walk(CH):
        for f in ns:
            rel = os.path.relpath(os.path.join(r_, f), CH)
            if f.endswith('.metta') and (r_ == CH or rel.split(os.sep)[0] == 'lib'): shutil.copy(os.path.join(CH, rel), os.path.join(ch2, rel))
    open(os.path.join(ch2, 'compile.metta'), 'a').write('\n;; sc1 chainer edit\n')
    def runc(fs, tag, chainer):
        p = os.path.join(wd, tag + '.metta'); write(fs, p)
        st, key, dag, mp, ms = sc.get_or_build(p, cache, exporter, kernel, tvlib, chainer=chainer); return st, key
    st, kb = runc(forms, 'chainer_base', CH); seen.add(kb)
    st, k = runc(forms, 'chainer_edit', ch2); res['edits'].append({'e': 'chainer', 'kind': 'chainer', 'status': st, 'new_key': k not in seen})
ok = sum(1 for x in res['edits'] if x['status'] == 'MISS' and x['new_key'])
res['pass'] = ok == len(res['edits']) == (53 if CH else 52) and res['control_same_sig']
res['summary'] = '%d/%d edits MISS with new signature; stale HITs %d; control same-sig %s' % (ok, len(res['edits']), sum(1 for x in res['edits'] if x['status'] == 'HIT'), res['control_same_sig'])
json.dump(res, open(os.path.join(wd, 'invalidation.json'), 'w'), indent=1); print(res['summary'], 'PASS' if res['pass'] else 'FAIL')
