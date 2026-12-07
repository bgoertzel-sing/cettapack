#!/usr/bin/env python3
"""p3b_ref_seeds.py -- reference-drop certificates (P3B acceptance 2; P3A review finding 2). Each seed removes the 'served'
or the 'chainer' reference of one non-empty answer of a genuine certificate and re-hashes the record, answers_hash and
the certificate (a self-consistent emitter that forgot a reference). Expected: REJECT reason=REFERENCE_MISSING.
usage: p3b_ref_seeds.py LIST OUTDIR N SEED     (LIST as for p3b_coverage_seeds.py)"""
import sys, os, json, hashlib, random, subprocess, shlex
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
def H(o): return hashlib.sha256(canon(o).encode()).hexdigest()
lst, out, n, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); os.makedirs(out, exist_ok=True)
rows = [l.rstrip('\n').split('\t') for l in open(lst) if l.strip()]
pool = []
for cp, args in rows:
    c = json.load(open(cp))
    for i, a in enumerate(c['answers']):
        if not a['empty']: pool.append((cp, args, i))
rnd = random.Random(seed); ok = 0; f = open(os.path.join(out, 'seeds.tsv'), 'w'); f.write('seed\tpack\tanswer\tdropped\tverdict\n')
for k in range(n):
    cp, args, i = rnd.choice(pool); kind = ('served', 'chainer')[k % 2]
    c = json.load(open(cp)); a = c['answers'][i]; a.pop(kind, None); a['self'] = H({x: v for x, v in a.items() if x != 'self'})
    c['pack']['answers_hash'] = H([x['self'] for x in c['answers']]); c['self'] = H({x: v for x, v in c.items() if x != 'self'})
    sp = os.path.join(out, 'ref_%02d.cert.json' % k); open(sp, 'w').write(canon(c) + '\n')
    p = subprocess.run([sys.executable, os.path.join(HERE, 'p3a_replay.py'), sp] + shlex.split(args), capture_output=True, text=True)
    v = p.stdout.strip(); good = 'reason=REFERENCE_MISSING' in v; ok += good
    f.write('%d\t%s\tq%s/%s\t%s\t%s\n' % (k, c['pack']['name'], a['qi'], a['j'], kind, v)); print('REFSEED %d %s q%s/%s -%s | %s' % (k, c['pack']['name'], a['qi'], a['j'], kind, v[:150]))
print('REFSEED_VERDICT seeds=%d rejected_reference_missing=%d' % (n, ok)); sys.exit(0 if ok == n else 1)
