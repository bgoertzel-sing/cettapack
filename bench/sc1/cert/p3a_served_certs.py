#!/usr/bin/env python3
"""p3a_served_certs.py -- P3A acceptance 1 for the suite: is every natively served suite id certified, accepted by the
replayer and bit-exact? usage: p3a_served_certs.py RUN_DIR SERVED_TSV REFDIR REGISTRY TVLIB IMG OUT_TSV
For each id the router served natively (SERVED_TSV, from p2e_served.py; served = yes), the exporter query index is the
id's row in REFDIR/STEM.ids (p2e_served's mapping); the certificate is the one the router wrote at verification
(RUN_DIR/STEM/o/e2e_STEM.cert.json, also in the cache entry). The replayer is run again here on it, in the full context
of its cache entry, and the id's certified answers must exist, be marked native, have the kernel's served value (the
capture's kernel list) and the chainer's printed value attached, and be bit-exact to both."""
import sys, os, json, subprocess, collections
RUN, STSV, REF, REG, TV, IMG, OUT = sys.argv[1:8]
CERTDIR = sys.argv[8] if len(sys.argv) > 8 else None   # optional: certificates re-emitted elsewhere (CERTDIR/e2e_STEM.cert.json)
HERE = os.path.dirname(os.path.abspath(__file__))
served = [l.rstrip('\n').split('\t') for l in open(STSV) if l.strip()]
served = [r for r in served if len(r) > 3 and r[3] == 'yes']
verdicts = {}; rows = []; tot = collections.Counter()
for r in served:
    sid = r[0]; stem = sid.split('#')[0]
    ids = [l.split('\t')[0] for l in open(os.path.join(REF, stem + '.ids'))]
    qi = ids.index(sid)
    n = 'e2e_' + stem; d = os.path.join(RUN, stem)
    key = open(os.path.join(d, 'o', n + '.key')).read().strip(); entry = os.path.join(d, 'ccache', key)
    cp = os.path.join(CERTDIR, n + '.cert.json') if CERTDIR else os.path.join(entry, 'cert.json')
    if stem not in verdicts:
        p = subprocess.run([sys.executable, os.path.join(HERE, 'p3a_replay.py'), cp, '--entry', entry, '--registry', REG, '--tvlib', TV,
                            '--override', os.path.join(IMG, 'examples', n + '.decl')], capture_output=True, text=True)
        verdicts[stem] = p.stdout.strip()
    v = verdicts[stem]
    c = json.load(open(cp)) if os.path.exists(cp) else {'answers': []}
    ans = [a for a in c['answers'] if a['qi'] == qi and not a['empty']]
    ok = bool(ans) and v.startswith('P3A_REPLAY ACCEPT') and all(a.get('native') for a in ans)
    kern = all('served' in a and a['served']['tv'] == a['tv'] for a in ans)
    chain = all('chainer' in a and a['chainer']['tv'] == a['tv'] for a in ans)
    tvs = ' '.join('(%r %r)' % (float.fromhex(a['tv'][0]), float.fromhex(a['tv'][1])) for a in ans)
    st = 'OK' if ok and kern and chain else 'FAIL'
    tot[st] += 1; tot['answers'] += len(ans)
    rows.append([sid, r[1], str(qi), str(len(ans)), tvs, 'yes' if kern else 'no', 'yes' if chain else 'no', v.split()[1] if v else '-', st])
with open(OUT, 'w') as f:
    f.write('id\tgap\tqi\tanswers\tcertified TV\tkernel served value attached and equal\tchainer value attached and equal\treplay\tstatus\n')
    for r in rows: f.write('\t'.join(r) + '\n')
print('P3A_SERVED ids=%d ok=%d fail=%d certified_answers=%d packs_replayed=%d packs_accepted=%d' % (len(rows), tot['OK'], tot['FAIL'], tot['answers'], len(verdicts), sum(1 for v in verdicts.values() if v.startswith('P3A_REPLAY ACCEPT'))))
for r in rows:
    if r[-1] != 'OK': print('FAIL', '\t'.join(r))
sys.exit(0 if tot['FAIL'] == 0 and rows else 1)
