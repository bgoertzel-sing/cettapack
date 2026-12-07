#!/usr/bin/env python3
"""p3b_w2.py -- can the chainer-only w2 pack's answers be certified? (P3B order item 5, P3A open item)

The router serves no w2 query natively (its chainer reference is budget-dependent, S2 4.2), so these are certificates of
the kernel's full-closure values, not of served answers: served = the in-process kernel's own answer list, no chainer
reference (--refs served), coverage = every DAG query (--coverage all). P3A's emitter stopped with a missing witness:
the kernel never evaluates the premise of an inversion it finds inconsistent. Here t_cert --all evaluates every node,
and the replayer runs twice: strict (the router's semantics: any empty child of an interior node is EMPTY_CHILD) and with
--empty-proofs skip (an inconsistent inversion yields no proof: X and R skip it, and the inversion needs no premise).
Per answer (standalone, skip semantics) it reports where the reference semantics and the kernel part.

usage: p3b_w2.py OUTDIR ENTRY TCERT_ALL TVLIB
"""
import sys, os, json, copy, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import p3a_replay as R
OUT, ENTRY, TCERT, TV = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
REG = os.path.join(ROOT, 'bench/sc1/contracts/registry.txt'); cp = os.path.join(OUT, 'w2.cert.json')
e = subprocess.run([sys.executable, os.path.join(HERE, 'p3a_emit.py'), '--tcert', TCERT, '--tcert-all', '1', '--empty-proofs', 'skip',
                    '--served-witness', '1', '--registry', REG, '--tvlib', TV, '--entry', ENTRY, '--name', 's0_w2_wmtm', '--out', cp], capture_output=True, text=True)
print('EMIT', (e.stdout + e.stderr).strip().split('\n')[-1])
base = [sys.executable, os.path.join(HERE, 'p3a_replay.py'), cp, '--entry', ENTRY, '--registry', REG, '--tvlib', TV, '--coverage', 'all', '--refs', 'served']
for mode, extra in (('strict', []), ('skip', ['--empty-proofs', 'skip'])):
    print('REPLAY_%s' % mode, subprocess.run(base + extra, capture_output=True, text=True).stdout.strip())
c = json.load(open(cp)); rows = []
for a in c['answers']:
    d = copy.deepcopy(c); d['answers'] = [a]; d['pack']['answers_hash'] = R.h([a['self']]); d['self'] = R.h(R.without(d, 'self'))
    try:
        R.check(d, {'standalone': True, 'empty_proofs': 'skip'}); v, where, why = 'ACCEPT', '', ''
    except R.Reject as ex:
        v, where, why = ex.reason, ex.where, ex.detail
    byid = {n['id']: n for n in a['nodes']}
    k = None
    if where.startswith('node '):
        k = byid.get(int(where.split()[1]))
    elif ' node ' in where:
        k = byid.get(int(where.split(' node ')[1]))
    kern = '' if k is None else 'kernel computed op %s = (%s, %s) over empty child(ren) %s' % (
        k['op'], float.fromhex(k['tv'][0]), float.fromhex(k['tv'][1]), [ch for ch in k['ch'] if byid.get(ch, {}).get('empty')])
    rows.append((a['qi'], a['stmt'], '%.6g %.6g' % (float.fromhex(a['tv'][0]), float.fromhex(a['tv'][1])), sum(1 for n in a['nodes'] if n['empty']), v, where, why[:90], kern))
with open(os.path.join(OUT, 'w2_answers.tsv'), 'w') as f:
    f.write('qi\tstatement\tkernel value\tempty nodes in sub-DAG\tverdict (standalone, skip)\twhere\tdetail\tkernel at that node\n')
    for r in rows: f.write('\t'.join(map(str, r)) + '\n')
for r in rows: print('W2 q%d %s | %s | empty=%d | %s %s %s | %s' % r)
ok = sum(1 for r in rows if r[4] == 'ACCEPT')
print('P3B_W2 answers=%d certifiable_with_skip_semantics=%d not=%d' % (len(rows), ok, len(rows) - ok))
