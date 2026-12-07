#!/usr/bin/env python3
"""p4a_oracle.py (P4A, t-2026-12-07-cettapack-sc-p4a-w2-intervals): the exact full-closure oracle and its checks.

The oracle is the fixed exact kernel (pln_kernel4 --exact: pln_kernel3's semantics with "no proof" propagating), run on
the pack's kb.dag/kb.map. It never reads a chainer value. Subcommands:
  oracle KERNEL4 DAG MAP OUT.json OUT.tsv     exact value per query root: {"tv": [s, c]} or {"empty": true}; the TSV
                                              has float.hex and decimal
  served SERVED_OUT OUT.json                  parse the served observation lines (p4a_serve.sh / pln_kernel4 --serve-*)
  chainer PLAIN_OUT NQ OUT.json               the chainer's printed answers of the last NQ query lines (information only)
  check ORACLE.json CERT                      acceptance 1: each certified answer contains the oracle value (an exact
                                              answer equals it bit for bit; a certified no-proof answer is no proof in
                                              the oracle). Prints one row per answer and a summary line.
"""
import sys, json, re, subprocess

def oracle(k4, dag, mp, outj, outt):
    r = subprocess.run([k4, dag, mp, '--exact'], capture_output=True, text=True, check=True)
    res, rows, kb = {}, [], {}
    for line in r.stdout.split('\n'):
        t = line.split()
        if t and t[0] == 'Q': kb[int(t[1])] = t[3]
        if t and t[0] == 'R':
            qi, j, root, emp, s, c = int(t[1]), int(t[2]), int(t[3]), t[4] == '1', float.fromhex(t[5]), float.fromhex(t[6])
            if j: continue
            res[qi] = {'empty': True} if emp else {'tv': [s, c]}
            rows.append((qi, root, 'empty' if emp else s.hex(), '' if emp else c.hex(), '' if emp else repr(s), '' if emp else repr(c)))
    json.dump({str(k): v for k, v in sorted(res.items())}, open(outj, 'w'), indent=1, sort_keys=True)
    with open(outt, 'w') as f:
        f.write('qi\troot\ts_hex\tc_hex\ts\tc\n')
        for x in rows: f.write('\t'.join(map(str, x)) + '\n')
    print('P4A_ORACLE queries=%d empty=%d' % (len(res), sum(1 for v in res.values() if v.get('empty'))))

LINE = re.compile(r'^\((full-closure|full-closure-interval) q(\d+) (.*) \((?:(STV|STV-interval)((?: [^ ()]+)+))?\)\)$')
def served(path, outj):
    res = {}
    for line in open(path):
        m = LINE.match(line.strip())
        if not m: continue
        qi = int(m.group(2))
        if not m.group(4): res[qi] = {'empty': True}
        elif m.group(4) == 'STV': res[qi] = {'tv': [float(x) for x in m.group(5).split()]}
        else: res[qi] = {'iv': [float(x) for x in m.group(5).split()]}
    json.dump({str(k): v for k, v in sorted(res.items())}, open(outj, 'w'), indent=1, sort_keys=True)
    print('P4A_SERVED queries=%d' % len(res))

def chainer(path, nq, outj):
    lines = [l.rstrip('\n') for l in open(path)][-int(nq):]
    res = {}
    for qi, l in enumerate(lines):
        stv = re.findall(r'\(STV ([^ ()]+) ([^ ()]+)\)', l)
        res[qi] = {'empty': True} if l.strip() == '()' else {'tv': [float(stv[-1][0]), float(stv[-1][1])], 'all': [[float(a), float(b)] for a, b in stv]}
    json.dump({str(k): v for k, v in sorted(res.items())}, open(outj, 'w'), indent=1, sort_keys=True)
    print('P4A_CHAINER queries=%d empty=%d' % (len(res), sum(1 for v in res.values() if v.get('empty'))))

def check(orj, certp):
    o = {int(k): v for k, v in json.load(open(orj)).items()}
    cert = json.load(open(certp))
    ok = n = 0
    print('qi\toracle\tcertified\tverdict')
    for a in cert['answers']:
        n += 1; v = o.get(a['qi'])
        if v is None: verdict = 'NO_ORACLE'
        elif a.get('empty') or (a.get('p4a') or {}).get('kind') == 'E':
            verdict = 'CONTAINED' if v.get('empty') else 'OUTSIDE'
        elif v.get('empty'): verdict = 'OUTSIDE'
        else:
            s, c = v['tv']
            if a.get('iv'):
                iv = [float.fromhex(x) for x in a['iv']]
                verdict = 'CONTAINED' if iv[0] <= s <= iv[1] and iv[2] <= c <= iv[3] else 'OUTSIDE'
            else:
                verdict = 'CONTAINED' if [float.fromhex(x) for x in a['tv']] == [s, c] else 'OUTSIDE'
        ok += verdict == 'CONTAINED'
        cert_s = 'empty' if a.get('empty') else (' '.join(a['iv']) if a.get('iv') else ' '.join(a['tv']))
        print('%d\t%s\t%s\t%s' % (a['qi'], 'empty' if v and v.get('empty') else (' '.join(x.hex() for x in v['tv']) if v else '-'), cert_s, verdict))
    print('P4A_ORACLE_CHECK contained=%d/%d metric=%s' % (ok, n, cert['pack']['metric']))
    return 0 if ok == n else 1

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit(2)
    if a[0] == 'oracle': oracle(*a[1:6])
    elif a[0] == 'served': served(*a[1:3])
    elif a[0] == 'chainer': chainer(*a[1:4])
    elif a[0] == 'check': sys.exit(check(*a[1:3]))
    else: print(__doc__); sys.exit(2)
