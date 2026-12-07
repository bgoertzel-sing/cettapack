#!/usr/bin/env python3
"""p3b_brag.py -- P3B version of p3a_brag.py: the same certificate, now with both references (served = pln_kernel3's
printed value k3.txt, the kernel; chainer = ch.txt) and checked with --coverage all (every query of r1u.dag) and the
references required. P3A's text follows.
p3a_brag.py -- the certificate of brag's 6 accepted? answers (P3A acceptance 1), where the fold order is load-bearing.
brag (base_rate_acceptance_game_pettachainer) has no production pack (its queries sit inside a definition, so its export
is empty); its native path is the S2 artifact bench/s2/eq/f2/r1u.dag, whose six V nodes carry the base rates folded at
export as constants. This builds the certificate through p3a_emit.py (kernel witness by t_cert on r1u.dag) and adds, for
each V node, the two folds that produced its constants, as certified nodes the replayer recomputes from leaves:
  a = base rate of (XGood $s): the 10 XGood observation facts in KB order (kb-order fold),
  b = base rate of (XProbePaysOff $s): the signal fact, then one modus-ponens child per observation through signalRule_X
      (CTV (0.8 0.9) (0.1 0.9)), by strength high to low, ties by fact index (p9-fitted: the order fitted to the chainer
      trace, P2H's record evidence/p2h-2026-12-07/brag/brag_fold_order.json).
The V node names them in param_src; the replayer checks that each fold reproduces the constant bit for bit.
References: the chainer's printed accept-tv values (bench/s2/eq/f2/ch.txt) and pln_kernel3's (k3.txt).
usage: p3a_brag.py OUTDIR IMG TCERT"""
import sys, os, re, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import p3a_emit as E
OUT, IMG, TCERT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
F2 = os.path.join(ROOT, 'bench/s2/eq/f2'); DAG = os.path.join(F2, 'r1u.dag'); MAP = os.path.join(F2, 'r1u.map'); PROG = os.path.join(F2, 'brag_q.metta')
REG = os.path.join(ROOT, 'bench/sc1/contracts/registry.txt'); TV = os.path.join(IMG, 'tv_formulas.metta')
REC = json.load(open(os.path.join(ROOT, 'evidence/p2h-2026-12-07/brag/brag_fold_order.json')))
st = dict(kb=E.sha_file(PROG), exporter=E.sha_file(os.path.join(F2, 'export_kb3s2_R1U.py')), kernel=E.sha_file(os.path.join(IMG, 'cetta')),
          tvlib=E.sha_file(TV), decl=E.sha_bytes((E.sha_file(REG) + '\n' + E.sha_bytes(b'')).encode()))
st['dyn'] = E.sha_bytes(''.join(l for l in open(MAP) if l.startswith('Q ')).encode()); st['sig'] = E.sha_bytes(E.canon(st).encode())
cp = os.path.join(OUT, 'brag.cert.json')
# brag has no t_cc entry (an S2 artifact), so its key record is written here, as t_cc writes manifest.json for a pack
open(os.path.join(OUT, 'manifest.json'), 'w').write(json.dumps(dict(components={k: v for k, v in st.items() if k not in ('dyn', 'sig')}, dyn=st['dyn'], sig=st['sig'],
     program=PROG, exporter_impl='export_kb3s2_R1U.py (S2 f2 artifact r1u.dag)'), sort_keys=True, indent=1) + '\n')
print(E.emit(dict(tcert=TCERT, registry=REG, tvlib=TV, dag=DAG, map=MAP, program=PROG, name='brag_r1u', out=cp,
                  static=','.join('%s=%s' % kv for kv in st.items()))))
c = json.load(open(cp))
# the program's facts and rules, in KB order
src = open(PROG).read(); order = E.fact_order(PROG)
facts = {m.group(1): (float(m.group(3)), float(m.group(4))) for m in re.finditer(r'\(: (\S+) \((\S+) \S+\) \(STV ([0-9.]+) ([0-9.]+)\)\)', src)}
rule_ctv = {}
for m in re.finditer(r'\(: signalRule_(\w+)\s+\(Implication\s+\((\w+)Good \$supplier\)\s+\(\w+ProbePaysOff \$supplier\)\)\s+\(CTV \(STV ([0-9.]+) ([0-9.]+)\) \(STV ([0-9.]+) ([0-9.]+)\)\)\)', src):
    rule_ctv[m.group(1)] = [float(x) for x in m.groups()[2:]]
lab, _ = E.read_map(MAP)
rules, freg = E.read_registry(REG)
def rnode(i, op, ch, p, tv, cls, side=None, fold=None):
    r = E.pick_rule(rules, op, cls)
    d = dict(id=i, op=op, ch=ch, p=[x.hex() for x in p], tv=[tv[0].hex(), tv[1].hex()], empty=False, label_class=cls,
             rule_id=E.rid(r), scope=r['scope'], side=side or {})
    if op != 'L': d['side'].setdefault('children.nonempty', [True] * len(ch))
    if fold: d['fold'] = fold
    return d
added = []
for a in c['answers']:
    vn = next(n for n in a['nodes'] if n['op'] == 'V')
    X = re.match(r'inverted signalRule_(\w+)', lab[vn['id']]).group(1)
    rec = next(f for f in REC['folds'] if f['fold'] == '%sProbePaysOff' % X)
    obs = sorted([n for n in facts if re.match(r'%sObs\d+$' % (X[0].lower() + X[1:]), n)], key=lambda n: order[n])
    pre = 'brag:%s:' % X; new = []
    # fold a: (XGood $s) base rate over the observation facts, KB order
    for nm in obs: new.append(rnode(pre + nm, 'L', [], list(facts[nm]), facts[nm], nm))
    mem = [dict(node=pre + nm, kind='fact', name=nm, kb_index=order[nm]) for nm in obs]
    fa = [float.fromhex(vn['p'][0]), float.fromhex(vn['p'][1])]
    new.append(rnode(pre + 'fold_a', 'F', [pre + nm for nm in obs], [], fa, 'fold', side={'fold.csum_positive': True, 'fold.order_free': True},
                     fold=dict(kind=freg['label:(foldall-proof']['kind'], order='kb-order', order_src='export', scope='closed', members=mem)))
    # fold b: signal fact, then derived MP children by strength high to low, ties by fact index
    sig = 'signal_' + X; new.append(rnode(pre + sig, 'L', [], list(facts[sig]), facts[sig], sig))
    ctv = rule_ctv[X]; tvs = dict(zip(rec['children'], rec['child_tvs']))
    der = sorted(obs, key=lambda nm: (-facts[nm][0], order[nm]))
    t = sum(1 for nm in obs if facts[nm][0] == 1.0); names = ['mp_true_%d' % i for i in range(t)] + ['mp_false_%d' % i for i in range(len(obs) - t)]
    assert rec['children'] == [sig] + names, (X, rec['children'])
    for nm, rn in zip(der, names):
        new.append(rnode(pre + 'mp_' + nm, 'M', [pre + nm], ctv, tuple(tvs[rn]), 'by'))
    mem = [dict(node=pre + sig, kind='fact', name=sig, kb_index=order[sig])] + [dict(node=pre + 'mp_' + nm, kind='derived', name=nm, kb_index=order[nm]) for nm in der]
    fb = [float.fromhex(vn['p'][2]), float.fromhex(vn['p'][3])]
    # not order-free: P2H replayed other orders and 5 of 6 folds change (brag_fold_order.json); the certified order carries it
    of = all(rec.get('other_orders_bit_exact', [False]))
    new.append(rnode(pre + 'fold_b', 'F', [pre + sig] + [pre + 'mp_' + nm for nm in der], [], fb, 'fold', side={'fold.csum_positive': True, 'fold.order_free': of},
                     fold=dict(kind=freg['op:F']['kind'], order='p9-fitted', order_src=freg['op:F']['order_src'] + ' (bench/s2/eq/f2/ordtest3.out)', scope='closed', members=mem)))
    vn['param_src'] = {'a': pre + 'fold_a', 'b': pre + 'fold_b'}
    k = a['nodes'].index(vn); a['nodes'][k:k] = new; added += new
    a['scope'] = E.scope_meet([x['scope'] for x in a['nodes']] + [x['fold']['scope'] for x in a['nodes'] if x.get('fold') and 'scope' in x['fold']])
    # the chainer's printed accept-tv and pln_kernel3's value, as references
    q = a['qi']; ch = re.findall(r'\(STV ([-0-9.e]+) ([-0-9.e]+)\)', open(os.path.join(F2, 'ch.txt')).read())[q]
    a['chainer'] = dict(src='bench/s2/eq/f2/ch.txt (the chainer printed accept-tv)', tv=[float(ch[0]).hex(), float(ch[1]).hex()])
    k3 = [l.split() for l in open(os.path.join(F2, 'k3.txt')) if l.startswith('Q ')][q]
    a['kernel_k3'] = dict(src='bench/s2/eq/f2/k3.txt (pln_kernel3 %.17g)', tv=[float(k3[3]).hex(), float(k3[4]).hex()])
    a['served'] = dict(src='bench/s2/eq/f2/k3.txt (pln_kernel3, the kernel\'s printed accept-tv, %.17g)', tv=a['kernel_k3']['tv'])
    a['self'] = E.H({k2: v for k2, v in a.items() if k2 != 'self'})
p = c['pack']
agg = {}
for n in added:
    key = (n['rule_id'], n['op'], E.pick_rule(rules, n['op'], n['label_class'])['cls'], E.pick_rule(rules, n['op'], n['label_class'])['kind'], n['scope'])
    agg[key] = agg.get(key, 0) + 1
for r in p['rules']:
    key = (r['rule_id'], r['op'], r['cls'], r['kind'], r['scope'])
    agg[key] = agg.get(key, 0) + r['n']
p['rules'] = [dict(rule_id=k[0], op=k[1], cls=k[2], kind=k[3], scope=k[4], n=v) for k, v in sorted(agg.items())]
p['folds'] = [dict(node=n['id'], select='op:F' if n['fold']['order'] == 'p9-fitted' else 'label:(foldall-proof', kind=n['fold']['kind'], order=n['fold']['order'],
                   order_src=n['fold']['order_src'], scope='closed', baked_into=n['id'].rsplit(':', 1)[0]) for n in added if n['op'] == 'F']
p['scope'] = E.scope_meet([r['scope'] for r in p['rules']] + [f['scope'] for f in p['folds']])
p['deps']['manifest.json'] = E.sha_file(os.path.join(OUT, 'manifest.json'))
p['answers_hash'] = E.H([a['self'] for a in c['answers']])
c['self'] = E.H({k: v for k, v in c.items() if k != 'self'})
open(cp, 'w').write(E.canon(c) + '\n')
r = subprocess.run([sys.executable, os.path.join(HERE, 'p3a_replay.py'), cp, '--dag', DAG, '--map', MAP, '--registry', REG, '--tvlib', TV, '--manifest', os.path.join(OUT, 'manifest.json'), '--coverage', 'all'], capture_output=True, text=True)
print(r.stdout.strip())
rows = []
for a in c['answers']:
    tv = a['tv']; ok = tv == a['chainer']['tv'] == a['kernel_k3']['tv']
    rows.append('%d\t%s\t%s %s\t%s\t%s' % (a['qi'], a['stmt'], float.fromhex(tv[0]), float.fromhex(tv[1]), 'EQ' if ok else 'DIFF', r.stdout.split()[1]))
open(os.path.join(OUT, 'brag_answers.tsv'), 'w').write('qi\tstatement\tcertified (s c)\tvs chainer and pln_kernel3\treplay\n' + '\n'.join(rows) + '\n')
print('\n'.join(rows))
ok = sum(1 for x in rows if '\tEQ\t' in x and x.endswith('ACCEPT'))
print('P3B_BRAG answers=%d accepted_bit_exact=%d' % (len(rows), ok)); sys.exit(0 if ok == 6 else 1)
