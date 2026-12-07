#!/usr/bin/env python3
"""p3a_order_rule.py -- every P9 fold (F node, with its fold-order witness) of the given certificates, permuted: each
adjacent swap of its members and the reversal (members carried along, every hash recomputed). Each permuted certificate
is checked twice: in its full context (as the router checks) and --standalone (no DAG: the order rule from the certified
data alone). Both must reject with FOLD_ORDER, whether or not the permuted fold keeps its value.
usage: p3a_order_rule.py LIST OUTDIR   (LIST as for p3a_seed.py)"""
import sys, os, json, copy, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import p3a_replay as RP
import p3a_seed as SD
lst, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
rows = []; k = 0
for line in open(lst):
    cp, args = line.rstrip('\n').split('\t'); args = args.split()
    c = json.load(open(cp))
    seen = set()
    for ai, a in enumerate(c['answers']):
        for ni, n in enumerate(a['nodes']):
            if n['op'] != 'F' or len(n['ch']) < 2 or (n['id'], tuple(n['ch'])) in seen: continue
            seen.add((n['id'], tuple(n['ch'])))
            m = len(n['ch']); perms = [list(range(i)) + [i + 1, i] + list(range(i + 2, m)) for i in range(m - 1)] + [list(range(m))[::-1]]
            for perm in perms:
                if perm == list(range(m)) or [n['ch'][i] for i in perm] == n['ch']: continue
                c2 = copy.deepcopy(c); n2 = c2['answers'][ai]['nodes'][ni]
                val = SD.values(c2['answers'][ai])
                n2['ch'] = [n['ch'][i] for i in perm]; n2['fold']['members'] = [n['fold']['members'][i] for i in perm]
                tv, _ = RP.evaluate(n2, val); ident = tv is not None and RP.tv_same(tv, val[n['id']])
                SD.rehash(c2); p = os.path.join(out, 'perm_%03d.cert.json' % k); k += 1
                open(p, 'w').write(RP.canonical(c2) + '\n')
                full = subprocess.run([sys.executable, os.path.join(HERE, 'p3a_replay.py'), p, '--json'] + args, capture_output=True, text=True).stdout.strip()
                alone = subprocess.run([sys.executable, os.path.join(HERE, 'p3a_replay.py'), p, '--json', '--standalone'], capture_output=True, text=True).stdout.strip()
                fj, sj = json.loads(full), json.loads(alone)
                rows.append([os.path.basename(os.path.dirname(cp)) if cp.endswith('/cert.json') else os.path.basename(cp), str(n['id']), str(perm), 'identical' if ident else 'differs',
                             fj['verdict'] + ':' + fj.get('reason', ''), sj['verdict'] + ':' + sj.get('reason', '')])
with open(os.path.join(out, 'order_rule.tsv'), 'w') as f:
    f.write('certificate\tF node\tpermutation\tpermuted value\tfull context\tstandalone (order rule only)\n')
    for r in rows: f.write('\t'.join(r) + '\n')
nf = sum(1 for r in rows if r[4] == 'REJECT:FOLD_ORDER'); ns = sum(1 for r in rows if r[5] == 'REJECT:FOLD_ORDER'); ni = sum(1 for r in rows if r[3] == 'identical')
print('ORDER_RULE permuted P9 folds=%d (value bit-identical in %d) rejected FOLD_ORDER: full context %d, standalone %d' % (len(rows), ni, nf, ns))
sys.exit(0 if rows and nf == ns == len(rows) else 1)
