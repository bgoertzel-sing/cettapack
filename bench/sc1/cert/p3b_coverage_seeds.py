#!/usr/bin/env python3
"""p3b_coverage_seeds.py -- coverage-drop certificates (P3B acceptance 1; P3A review finding 1).

Each seed removes the records of one or more natively served queries from a genuine certificate and re-hashes what it
changed (answers_hash, the certificate's self; for the binder variants also the signature, sig_hash and every pack_sig),
as a wrong but self-consistent emitter would. The replayer runs in the full router context (--replay = the residual
replay file the router stores). Expected verdict: REJECT reason=COVERAGE_MISSING. Every unmodified certificate (null
control) must be ACCEPT.

usage: p3b_coverage_seeds.py LIST OUTDIR [--checker CMD]
  LIST    lines 'CERT<TAB>replayer arguments' (the router context of that certificate)
Writes OUTDIR/seeds.tsv and prints COVSEED lines and a COVSEED_VERDICT line.
"""
import sys, os, json, hashlib, random, subprocess, shlex

HERE = os.path.dirname(os.path.abspath(__file__))


def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
def H(o): return hashlib.sha256(canon(o).encode()).hexdigest()


def rehash(c, sig_changed=False):
    if sig_changed:
        c['pack']['sig_hash'] = H(c['pack']['signature'])
        for a in c['answers']:
            a['pack_sig'] = c['pack']['sig_hash']
            a['self'] = H({k: v for k, v in a.items() if k != 'self'})
    c['pack']['answers_hash'] = H([a['self'] for a in c['answers']])
    c['self'] = H({k: v for k, v in c.items() if k != 'self'})
    return c


def queries(c):
    out = []
    for a in c['answers']:
        if a['qi'] not in out: out.append(a['qi'])
    return out


def drop(c, qis, binder=False, dup=False):
    c = json.loads(json.dumps(c))
    gone = [a for a in c['answers'] if a['qi'] in qis]
    c['answers'] = [a for a in c['answers'] if a['qi'] not in qis]
    if dup and c['answers']:   # keep the record count: repeat another query's records in place of the dropped ones
        c['answers'] += [json.loads(json.dumps(c['answers'][0])) for _ in gone]
    if binder:                 # a self-consistent emitter that also forgets the query in the signature's binders
        c['pack']['signature']['binders'] = [b for b in c['pack']['signature']['binders'] if b[0] not in qis]
    return rehash(c, sig_changed=binder), len(gone)


def replay(cp, args, checker):
    cmd = (shlex.split(checker) if checker else [sys.executable, os.path.join(HERE, 'p3a_replay.py')]) + [cp] + shlex.split(args)
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.stdout.strip().split('\n')[-1] if p.stdout.strip() else 'NO_OUTPUT ' + p.stderr.strip()[-200:]


def replay_file(args):
    a = shlex.split(args)
    return a[a.index('--replay') + 1] if '--replay' in a else None


def main():
    lst, out = sys.argv[1], sys.argv[2]
    checker = sys.argv[sys.argv.index('--checker') + 1] if '--checker' in sys.argv else None
    os.makedirs(out, exist_ok=True)
    rows = [l.rstrip('\n').split('\t') for l in open(lst) if l.strip()]
    certs = {}
    for cp, args in rows:
        c = json.load(open(cp)); certs[c['pack']['name']] = (cp, args, c)
    seeds = []   # (id, pack, description, cert)
    # the three drops of the P3A review
    for name, qis, what in (('e2e_direct', 'q0', 'review: e2e_direct query 0'),
                            ('e2e_existential_residual', 'q1', 'review: e2e_existential_residual query 1'),
                            ('e2e_direct', 'all', 'review: every answer of e2e_direct')):
        cp, args, c = certs[name]
        qs = queries(c) if qis == 'all' else [int(qis[1:])]
        d, n = drop(c, qs); seeds.append(('review_%d' % len(seeds), name, '%s (%d records dropped)' % (what, n), d))
    # ten more of our own, chosen by a fixed seed among the packs with native answers
    rnd = random.Random(20261208)
    pool = sorted(k for k, v in certs.items() if v[2]['answers'] and k != 'e2e_direct')
    kinds = ['one', 'last', 'all', 'binder', 'dup', 'one', 'eff', 'binder_all', 'two', 'first']
    for i, kind in enumerate(kinds):
        if kind == 'eff':      # a pack whose native calls are pln-qi-eff (effects replayed)
            cand = [k for k in pool if replay_file(certs[k][1]) and 'pln-qi-eff ' in open(replay_file(certs[k][1])).read().split('(= (pln-qi-eff')[0] + open(replay_file(certs[k][1])).read().split('(= (pln-qi-eff')[-1]]
        elif kind == 'two':
            cand = [k for k in pool if len(queries(certs[k][2])) >= 3]
        else:
            cand = [k for k in pool if len(queries(certs[k][2])) >= (2 if kind in ('one', 'last', 'first', 'dup', 'binder') else 1)]
        name = rnd.choice(cand); cp, args, c = certs[name]; qs = queries(c)
        if kind in ('one', 'binder', 'eff', 'dup'): pick = [rnd.choice(qs)]
        elif kind == 'last': pick = [qs[-1]]
        elif kind == 'first': pick = [qs[0]]
        elif kind == 'two': pick = rnd.sample(qs, 2)
        else: pick = list(qs)
        d, n = drop(c, pick, binder=kind.startswith('binder'), dup=(kind == 'dup'))
        seeds.append(('own_%02d_%s' % (i, kind), name, 'drop q%s (%d records)%s' % (','.join(map(str, pick)), n,
                      {'binder': ', binder removed and signature re-hashed', 'binder_all': ', binders removed and signature re-hashed',
                       'dup': ', record count kept by repeating another query'}.get(kind, '')), d))
    res = []
    with open(os.path.join(out, 'seeds.tsv'), 'w') as f:
        f.write('seed\tpack\tdrop\texpected\tverdict\n')
        for sid, name, what, d in seeds:
            sp = os.path.join(out, sid + '.cert.json'); open(sp, 'w').write(canon(d) + '\n')
            v = replay(sp, certs[name][1], checker); ok = 'REJECT reason=COVERAGE_MISSING' in v
            res.append(ok); f.write('\t'.join([sid, name, what, 'REJECT COVERAGE_MISSING', v]) + '\n')
            print('COVSEED %s %s | %s | %s' % (sid, name, what, v))
        nulls = []
        for name, (cp, args, c) in sorted(certs.items()):
            v = replay(cp, args, checker); nulls.append(v.startswith('P3A_REPLAY ACCEPT '))
            f.write('\t'.join(['null', name, 'unmodified', 'ACCEPT', v]) + '\n')
    print('COVSEED_VERDICT seeds=%d rejected_coverage=%d review=%d/3 own=%d/%d null_accept=%d/%d' % (
        len(res), sum(res), sum(res[:3]), sum(res[3:]), len(res) - 3, sum(nulls), len(nulls)))
    return 0 if all(res) and all(nulls) else 1


if __name__ == '__main__':
    sys.exit(main())
