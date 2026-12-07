#!/usr/bin/env python3
"""p4a_zero_change.py -- the emptiness fix (P4A order item 4) changes no existing native answer.

For every pack that has a certificate from P3B (the 52 suite/1a router certificates, w1/w3/w4, brag) and for w2:
runs the old in-process kernel witness (t_cert, P3A's build) and pln_kernel3 (the CLI kernel) and pln_kernel4 --exact /
--plain on the same kb.dag/kb.map, and compares
  (a) every certified answer (qi, root) of the P3B certificate with pln_kernel4's value: must be bit-identical;
  (b) every query root of the pack (all queries, served or not), old kernels vs pln_kernel4: same emptiness and bits.
A difference in (b) is listed with whether the old kernel evaluated an op over an empty child below that root (the case
the fix changes). Output: one TSV row per pack and a summary line.
usage: p4a_zero_change.py OUT.tsv TCERT KERNEL3 KERNEL4 CTXLIST W134DIR BRAGDIR W2ENTRY
"""
import sys, os, json, glob, hashlib, subprocess

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0: raise SystemExit('%s rc=%d %s' % (cmd[0], r.returncode, r.stderr[-300:]))
    return r.stdout

def roots_tcert(out):
    R, W = {}, {}
    for line in out.split('\n'):
        t = line.split()
        if t and t[0] == 'R': R[(int(t[1]), int(t[3]))] = (t[4] == '1', float.fromhex(t[5]), float.fromhex(t[6]))
        if t and t[0] == 'W': W[int(t[1])] = (t[2], t[3] == '1')
    return R, W

def roots_plain(out):
    R = {}
    for line in out.split('\n'):
        t = line.split()
        if len(t) >= 3 and t[0] == 'Q' and t[2] != 'none':
            R[(int(t[1]), int(t[2]))] = (True, 0.0, 0.0) if t[3] == 'empty' else (False, float(t[3]), float(t[4]))
    return R

def dag_children(dag):
    ch = {}
    for line in open(dag):
        t = line.split()
        if not t or t[0] in ('N', 'Q'): continue
        op, i = t[0], int(t[1])
        if op == 'L': c = []
        elif op in 'MCVW': c = [int(t[2])]
        elif op == 'U': c = [int(x) for x in t[2:5]]
        elif op == 'P': c = [int(t[2]), int(t[3])]
        else: c = [int(x) for x in t[3:3 + int(t[2])]]
        ch[i] = (op, c)
    return ch

def empty_child_below(root, ch, W):
    """did the old kernel evaluate an interior node over an empty child somewhere below root?"""
    seen, st = set(), [root]
    while st:
        v = st.pop()
        if v in seen or v not in ch: continue
        seen.add(v); op, cs = ch[v]
        if v in W and not W[v][1] and any(c in W and W[c][1] for c in cs): return True
        st += cs
    return False

def same(a, b):
    return a[0] == b[0] and (a[0] or (a[1].hex() == b[1].hex() and a[2].hex() == b[2].hex()))

def main():
    out, tcert, k3, k4, ctxl, w134, bragd, w2e = sys.argv[1:9]
    packs = []
    for line in open(ctxl):
        cert, ctx = line.rstrip('\n').split('\t')[:2]
        ent = ctx.split('--entry ')[1].split()[0]
        packs.append((os.path.basename(os.path.dirname(os.path.dirname(ent.rstrip('/')))) or ent, cert, os.path.join(ent, 'kb.dag'), os.path.join(ent, 'kb.map')))
    bysha = {}
    for d in glob.glob(os.path.join(w134, 'ccache', '*', 'kb.dag')): bysha[sha(d)] = d
    for cp in sorted(glob.glob(os.path.join(w134, '*.cert.json'))):
        c = json.load(open(cp)); d = bysha.get(c['pack']['deps']['kb.dag'])
        if d: packs.append(('w134:' + os.path.basename(cp)[:-10], cp, d, os.path.join(os.path.dirname(d), 'kb.map')))
        else: print('NO_DAG', cp)
    root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
    f2 = os.path.join(root, 'bench/s2/eq/f2')
    packs.append(('brag', os.path.join(bragd, 'brag.cert.json'), os.path.join(f2, 'r1u.dag'), os.path.join(f2, 'r1u.map')))
    packs.append(('w2', None, os.path.join(w2e, 'kb.dag'), os.path.join(w2e, 'kb.map')))
    rows = []; tot = dict(packs=0, cert_answers=0, cert_same=0, roots=0, same_tcert=0, same_k3=0, diff=0, diff_empty_child=0)
    for name, cert, dag, mp in packs:
        old, W = roots_tcert(run([tcert, dag, mp, '--all']))
        new, _ = roots_tcert(run([k4, dag, mp, '--exact']))
        k3o = roots_plain(run([k3, dag]))
        k4p = roots_plain(run([k4, dag, mp, '--plain']))
        ch = dag_children(dag)
        ca = cs = 0; bad = []
        if cert:
            c = json.load(open(cert))
            for a in c['answers']:
                ca += 1; v = new.get((a['qi'], a['root']))
                want = (bool(a['empty']), float.fromhex(a['tv'][0]), float.fromhex(a['tv'][1]))
                if v is not None and same(v, want): cs += 1
                else: bad.append('q%s/%s' % (a['qi'], a['root']))
        nr = len(new); st = sum(1 for k in new if k in old and same(old[k], new[k]))
        s3 = sum(1 for k in k4p if k in k3o and same(k3o[k], k4p[k]))
        diffs = [k for k in new if not (k in old and same(old[k], new[k]))]
        dec = [k for k in diffs if empty_child_below(k[1], ch, W)]
        tot['packs'] += 1; tot['cert_answers'] += ca; tot['cert_same'] += cs; tot['roots'] += nr; tot['same_tcert'] += st; tot['same_k3'] += s3
        tot['diff'] += len(diffs); tot['diff_empty_child'] += len(dec)
        rows.append((name, ca, cs, ','.join(bad) or '-', nr, st, s3, len(diffs), len(dec), ' '.join('q%d/%d:%s->%s' % (k[0], k[1], 'empty' if old.get(k, (1,))[0] else '%.6g,%.6g' % old[k][1:], 'empty' if new[k][0] else '%.6g,%.6g' % new[k][1:]) for k in diffs) or '-'))
    with open(out, 'w') as f:
        f.write('pack\tcert_answers\tcert_answers_bit_identical\tcert_mismatches\tquery_roots\troots_same_as_tcert\troots_same_as_kernel3\troots_changed\tchanged_with_empty_child_below\tchanges\n')
        for r in rows: f.write('\t'.join(map(str, r)) + '\n')
    print('P4A_ZERO_CHANGE ' + ' '.join('%s=%d' % kv for kv in tot.items()))

main()
