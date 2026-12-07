#!/usr/bin/env python3
"""p3a_seed.py -- seeded bad certificates (P3A acceptance 2): from real certificates, write bad ones of six kinds and
run the replayer (its CLI, the production path) on each, in the full router context of the pack it came from.
usage: p3a_seed.py LIST OUTDIR [N_PER_KIND] [SEED]
  LIST: lines 'CERT<TAB>ARGS...' (the replayer arguments of that pack: --entry/--dag/--map/--registry/--tvlib ...)
kinds (each seed re-hashes the records it changes, as an honest but wrong emitter would, except where the hash
binding itself is the defect):
  tv_ulp        one certified value 1 ulp off (an answer's s or c, or an interior node's witness)      -> TV_MISMATCH
  rule_id       one node's rule ID set to another registry row                                         -> RULE_ID_MISMATCH
  side_missing  one required side condition removed from a node                                         -> SIDE_CONDITION_MISSING
  fold_perm     the children of a fold (F, R, A, B, O, X with >= 2 distinct children) permuted;          -> FOLD_ORDER
                records whether the permuted fold's value is bit-identical to the certified one
  sig_hash      the signature changed under a stale sig_hash, an answer bound to another pack, or a     -> SIG_HASH_MISMATCH
                re-hashed signature that no longer matches the pack's key (manifest)
  scope         a rule, answer, pack or fold scope widened to 'any' (or an empty pack's 'vacuous')       -> SCOPE_VIOLATION
Also runs the null control (every unmodified certificate must be accepted).
Writes OUTDIR/seeds.tsv (kind, variant, source, target, value_identical, reason, verdict) and OUTDIR/confusion.md."""
import sys, os, json, random, subprocess, copy, math, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p3a_replay as RP   # test tooling only: to tell whether a permuted fold happens to keep its value

EXPECT = {'tv_ulp': 'TV_MISMATCH', 'rule_id': 'RULE_ID_MISMATCH', 'side_missing': 'SIDE_CONDITION_MISSING',
          'fold_perm': 'FOLD_ORDER', 'sig_hash': 'SIG_HASH_MISMATCH', 'scope': 'SCOPE_VIOLATION'}


def rehash(c, answers_changed=True):
    for a in c['answers']:
        a['self'] = RP.h(RP.without(a, 'self'))
    c['pack']['answers_hash'] = RP.h([a['self'] for a in c['answers']])
    c['self'] = RP.h(RP.without(c, 'self'))


def ulp(x, up=True):
    return math.nextafter(x, math.inf if up else -math.inf)


def replay(path, args):
    r = subprocess.run([sys.executable, os.path.join(HERE, 'p3a_replay.py'), path, '--json'] + args, capture_output=True, text=True)
    try: return json.loads(r.stdout.strip().split('\n')[-1])
    except (ValueError, IndexError): return {'verdict': 'ERROR', 'reason': 'NO_OUTPUT', 'detail': r.stderr[-200:]}


def values(a):
    val = {}
    for n in a['nodes']:
        tv, _ = RP.evaluate(n, val); val[n['id']] = tv
    return val


def m_tv_ulp(c, rng):
    a = rng.choice([a for a in c['answers'] if not a['empty']])
    v = rng.randrange(3)
    if v == 0:
        a['tv'][0] = ulp(float.fromhex(a['tv'][0]), rng.random() < 0.5).hex(); t = 'answer q%s s' % a['qi']
    elif v == 1:
        a['tv'][1] = ulp(float.fromhex(a['tv'][1]), rng.random() < 0.5).hex(); t = 'answer q%s c' % a['qi']
    else:
        ns = [n for n in a['nodes'] if not n['empty']]
        n = rng.choice([n for n in ns if n['op'] != 'L'] or ns)
        k = rng.randrange(2); n['tv'][k] = ulp(float.fromhex(n['tv'][k]), rng.random() < 0.5).hex(); t = 'q%s node %s (%s) %s' % (a['qi'], n['id'], n['op'], 'sc'[k])
    rehash(c); return ['answer' if v < 2 else 'node', t, '-']


def m_rule_id(c, rng, rows):
    a = rng.choice(c['answers']); n = rng.choice(a['nodes'])
    others = [r for r in rows if r != n['rule_id']]
    same_op = [r for r in others if r.split(':')[1] == n['op']]
    new = rng.choice(same_op or others)
    old = n['rule_id']; n['rule_id'] = new
    rehash(c); return ['same-op' if same_op else 'other-op', 'q%s node %s %s -> %s' % (a['qi'], n['id'], old, new), '-']


def m_side_missing(c, rng):
    cands = [(a, n) for a in c['answers'] for n in a['nodes'] if RP.required_side(n['op'])]
    if not cands: return None
    a, n = rng.choice(cands)
    k = rng.choice(RP.required_side(n['op']))
    del n['side'][k]
    rehash(c); return [k, 'q%s node %s (%s) without %s' % (a['qi'], n['id'], n['op'], k), '-']


def m_fold_perm(c, rng):
    cands = [(a, n) for a in c['answers'] for n in a['nodes'] if n['op'] in 'FRABOX' and len(n['ch']) >= 2 and len(set(n['ch'])) >= 2 and not n['empty']]
    if not cands: return None
    a, n = rng.choice(cands)
    val = values(a)
    old = list(n['ch'])
    perm = list(range(len(old)))
    while [old[i] for i in perm] == old: rng.shuffle(perm)
    n['ch'] = [old[i] for i in perm]
    if n.get('fold') and n['fold'].get('members'):
        n['fold']['members'] = [n['fold']['members'][i] for i in perm]
    try:
        tv, _ = RP.evaluate(n, val); ident = 'identical' if tv is not None and RP.tv_same(tv, val[n['id']]) else 'differs'
    except RP.Reject: ident = 'n/a'
    rehash(c); return [n['op'], 'q%s node %s %s -> %s' % (a['qi'], n['id'], old, n['ch']), ident]


def m_sig_hash(c, rng):
    v = rng.randrange(3); p = c['pack']
    if v == 0:
        k = rng.choice(sorted(p['signature']['static'])); p['signature']['static'][k] = 'f' * 64
        c['self'] = RP.h(RP.without(c, 'self')); return ['stale sig_hash', 'static.%s changed, sig_hash kept' % k, '-']
    if v == 1:
        a = rng.choice(c['answers']); a['pack_sig'] = RP.h({'other': a['pack_sig']})
        rehash(c); return ['answer to another pack', 'answer q%s pack_sig' % a['qi'], '-']
    p['signature']['dyn'] = RP.h({'other-binding': p['signature']['dyn']}); p['sig_hash'] = RP.h(p['signature'])
    for a in c['answers']: a['pack_sig'] = p['sig_hash']
    rehash(c); return ['re-hashed, key differs', 'dyn changed and every hash recomputed', '-']


def m_scope(c, rng):
    p = c['pack']; v = rng.randrange(4)
    if v == 0:
        cands = [(a, n) for a in c['answers'] for n in a['nodes'] if n['scope'] != 'any']
        if cands:
            a, n = rng.choice(cands); n['scope'] = 'any'; rehash(c); return ['node rule scope', 'q%s node %s %s -> any' % (a['qi'], n['id'], n['rule_id']), '-']
        v = 1
    if v == 1:
        cands = [a for a in c['answers'] if a['scope'] != 'any']
        if cands:
            a = rng.choice(cands); a['scope'] = 'any'; rehash(c); return ['answer scope', 'answer q%s -> any' % a['qi'], '-']
        v = 2
    if v == 2:
        cands = [r for r in p['rules'] if r['scope'] != 'any']
        if cands:
            r = rng.choice(cands); r['scope'] = 'any'; rehash(c); return ['pack rule scope', '%s -> any' % r['rule_id'], '-']
    p['scope'] = 'any'; rehash(c); return ['pack scope', 'pack %s -> any' % p.get('name'), '-']


def main():
    lst, out = sys.argv[1], sys.argv[2]; nper = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 20261207)
    os.makedirs(out, exist_ok=True)
    srcs = []
    for line in open(lst):
        t = line.rstrip('\n').split('\t')
        if t and t[0]: srcs.append((t[0], t[1].split() if len(t) > 1 else []))
    rows = []; tot = collections.Counter()
    # null control
    for path, args in srcs:
        r = replay(path, args); rows.append(['null', '-', path, '-', '-', r.get('reason', '-'), r['verdict']])
        tot[('null', r['verdict'])] += 1
    for kind in EXPECT:
        made = 0; tries = 0
        while made < nper and tries < nper * 20:
            tries += 1
            path, args = srcs[rng.randrange(len(srcs))]
            c = json.load(open(path))
            if kind != 'scope' and not c['answers']: continue
            c2 = copy.deepcopy(c)
            if kind == 'scope' and not c['answers']:
                c2['pack']['scope'] = 'any'; rehash(c2); info = ['empty pack vacuous -> any', 'pack %s' % c['pack'].get('name'), '-']
            elif kind == 'tv_ulp': info = m_tv_ulp(c2, rng)
            elif kind == 'rule_id':
                reg = [a for a in args if a]
                regp = args[args.index('--registry') + 1] if '--registry' in args else None
                ids = [RP.rule_id(r) for r in RP.parse_registry(regp)[0]] if regp else []
                info = m_rule_id(c2, rng, ids)
            elif kind == 'side_missing': info = m_side_missing(c2, rng)
            elif kind == 'fold_perm': info = m_fold_perm(c2, rng)
            elif kind == 'sig_hash': info = m_sig_hash(c2, rng)
            else: info = m_scope(c2, rng)
            if info is None: continue
            sp = os.path.join(out, '%s_%02d.cert.json' % (kind, made))
            with open(sp, 'w') as f: f.write(RP.canonical(c2) + '\n')
            r = replay(sp, args)
            rows.append([kind, info[0], path, info[1], info[2], r.get('reason', '-'), r['verdict']])
            made += 1
    with open(os.path.join(out, 'seeds.tsv'), 'w') as f:
        f.write('kind\tvariant\tsource\ttarget\tpermuted_value\treason\tverdict\n')
        for r in rows: f.write('\t'.join(map(str, r)) + '\n')
    kinds = list(EXPECT); reasons = sorted(set(r[5] for r in rows if r[0] != 'null'))
    lines = ['| kind (expected reason) | n | rejected | ' + ' | '.join(reasons) + ' |', '|---|---|---|' + '---|' * len(reasons)]
    allok = True
    for k in kinds:
        rs = [r for r in rows if r[0] == k]
        rej = sum(1 for r in rs if r[6] == 'REJECT'); match = sum(1 for r in rs if r[5] == EXPECT[k])
        allok &= rej == len(rs) and match == len(rs) and len(rs) >= 5
        lines.append('| %s (%s) | %d | %d | ' % (k, EXPECT[k], len(rs), rej) + ' | '.join(str(sum(1 for r in rs if r[5] == x)) for x in reasons) + ' |')
    nl = [r for r in rows if r[0] == 'null']; nacc = sum(1 for r in nl if r[6] == 'ACCEPT')
    seeded = [r for r in rows if r[0] != 'null']
    fp = [r for r in rows if r[0] == 'fold_perm']
    summary = ['SEEDS total=%d rejected=%d (%.1f%%) matching_reason=%d' % (len(seeded), sum(1 for r in seeded if r[6] == 'REJECT'), 100.0 * sum(1 for r in seeded if r[6] == 'REJECT') / max(1, len(seeded)), sum(1 for r in seeded if r[5] == EXPECT[r[0]])),
               'NULL control: %d/%d unmodified certificates accepted' % (nacc, len(nl)),
               'fold_perm: %d seeds, permuted value bit-identical in %d, rejected %d' % (len(fp), sum(1 for r in fp if r[4] == 'identical'), sum(1 for r in fp if r[6] == 'REJECT')),
               'SEED_VERDICT %s' % ('PASS' if allok and nacc == len(nl) else 'FAIL')]
    with open(os.path.join(out, 'confusion.md'), 'w') as f: f.write('\n'.join(lines + [''] + summary) + '\n')
    print('\n'.join(lines + [''] + summary))
    sys.exit(0 if allok and nacc == len(nl) else 1)


if __name__ == '__main__':
    main()
