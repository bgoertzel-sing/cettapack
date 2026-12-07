#!/usr/bin/env python3
"""p4a_seeds.py (P4A, t-2026-12-07-cettapack-sc-p4a-w2-intervals): seeded bad bounds from a real interval certificate.

Each seed changes one thing in a copy of an accepted interval certificate (cert.json, metric p4a-iv-1) and then
re-hashes everything it changed (answer self hashes, answers_hash, the certificate's self hash), as a wrong but
self-consistent emitter would. Every seed is replayed with the replayer's own check (p3a_replay.check, full context:
kb.dag, kb.map, decl.json, manifest, registry, override, tv library, --coverage all) and must be rejected with a reason of
its kind. Null controls: the certificate as is, and the certificate re-hashed without a change.
usage: p4a_seeds.py CERT ENTRY REGISTRY OVERRIDE TVLIB OUTDIR SEED
"""
import sys, os, json, copy, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'cert'))
import p3a_replay as R

KINDS = {   # kind: (what it does, the reasons that count as a match)
    'narrow_1ulp': ('one end of an answer interval moved 1 ulp inward past the recomputed end', {'IV_NOT_CONTAINED'}),
    'lower_raised': ('the confidence lower bound raised 1 ulp above the recomputed one', {'IV_NOT_CONTAINED'}),
    'swap_s_c': ('strength and confidence bounds swapped', {'IV_NOT_CONTAINED'}),
    'node_box_narrowed': ('an inner box (a node over a pruned sub-DAG) narrowed 1 ulp', {'IV_NOT_CONTAINED'}),
    'forgery_point': ('the interval replaced by the oracle point (still contains the oracle), re-hashed', {'IV_NOT_CONTAINED'}),
    'mass_over_budget': ('the certified pruned mass set above the budget eps_s', {'MASS_OVER_BUDGET'}),
    'mass_understated': ('the certified pruned mass set below the recomputed mass', {'MASS_UNDERSTATED'}),
    'iota_understated': ('a pruned node\'s influence lowered below its recomputation', {'MASS_UNDERSTATED'}),
    'pruned_above_threshold': ('a node above the threshold claimed pruned (its sub-DAG dropped)', {'PRUNE_RULE'}),
    'tau_lowered': ('tau lowered to the ladder value just below the largest pruned influence, pruned set kept', {'PRUNE_RULE'}),
    'tau_off_ladder': ('tau not the ladder value 2^-k', {'PRUNE_RULE'}),
    'dropped_pruned_record': ('a pruned node\'s record removed', {'PRUNE_RULE'}),
    'sigma_width_understated': ('the composed bound E_s set below sum mass + sum hull excess + rounding slack', {'COMPOSED_BOUND'}),
    'C_changed': ('the second-order constant C claimed nonzero (C n^2 w^2 used to pad or to excuse a width)', {'COMPOSED_BOUND'}),
    'eps_understated': ('the certificate\'s eps_s smaller than the declared budget', {'EPS_MISMATCH'}),
    'width_over_eps': ('the interval widened beyond eps_s (it still contains the recomputation)', {'EPS_EXCEEDED'}),
    'oracle_outside': ('the oracle reference moved outside the certified interval', {'ORACLE_OUTSIDE'}),
    'empty_flip': ('a no-proof answer certified with a value interval', {'ANSWER_LIST_MISMATCH', 'IV_NOT_CONTAINED', 'SIDE_CONDITION_FALSE'}),
}

def rehash(c):
    for a in c['answers']: a['self'] = R.h(R.without(a, 'self'))
    c['pack']['answers_hash'] = R.h([a['self'] for a in c['answers']])
    c['self'] = R.h(R.without(c, 'self'))
    return c

def up1(x): return math.nextafter(float.fromhex(x), math.inf).hex()
def dn1(x): return math.nextafter(float.fromhex(x), -math.inf).hex()

def recomputed_root(c, ctx, a):
    """the replayer's own root box for answer a (from a run on a one-answer copy with a sentinel interval)"""
    return None

def main():
    certp, entry, reg, ovr, tv, out, seed = sys.argv[1:8]
    os.makedirs(out, exist_ok=True)
    rng = random.Random(int(seed))
    base = json.load(open(certp))
    ctx0 = dict(dag=os.path.join(entry, 'kb.dag'), map=os.path.join(entry, 'kb.map'), decl=os.path.join(entry, 'decl.json'),
                manifest=os.path.join(entry, 'manifest.json'), registry=reg, override=ovr, tvlib=tv, coverage='all')
    def run(c):
        try:
            R.check(copy.deepcopy(c), dict(ctx0)); return 'ACCEPT', '', ''
        except R.Reject as e:
            return e.reason, e.where, e.detail
    ivs = [i for i, a in enumerate(base['answers']) if (a.get('p4a') or {}).get('kind') == 'I']
    exact = [i for i, a in enumerate(base['answers']) if (a.get('p4a') or {}).get('kind') == 'X']
    empt = [i for i, a in enumerate(base['answers']) if (a.get('p4a') or {}).get('kind') == 'E']
    rows = []
    rows.append(('null', 'unmodified certificate', '-', 'ACCEPT') + run(base))
    rows.append(('null_rehash', 're-hashed without a change', '-', 'ACCEPT') + run(rehash(copy.deepcopy(base))))
    def seedone(kind, i, f):
        c = copy.deepcopy(base); a = c['answers'][i]
        note = f(c, a)
        if note is None: return
        rehash(c)
        res = run(c)
        rows.append((kind, KINDS[kind][0] + ('; ' + note if note else ''), 'q%d' % a['qi'], '|'.join(sorted(KINDS[kind][1]))) + res)
        with open(os.path.join(out, '%s_q%d.cert.json' % (kind, a['qi'])), 'w') as fo: json.dump(c, fo, sort_keys=True)
    def pick(lst, n=2): return sorted(rng.sample(lst, min(n, len(lst))))
    for i in pick(ivs + exact, 3):
        def f(c, a):   # the interval's upper strength end moved below its lower end of the recomputed box is overkill: 1 ulp inward
            iv = a['iv']; iv[1] = dn1(iv[1]); a['served']['iv'] = list(iv); return 's_hi 1 ulp down'
        seedone('narrow_1ulp', i, f)
    for i in pick(ivs + exact):
        def f(c, a): a['iv'][2] = up1(a['iv'][2]); a['served']['iv'] = list(a['iv']); return 'c_lo 1 ulp up'
        seedone('lower_raised', i, f)
    for i in pick(ivs + exact):
        def f(c, a): iv = a['iv']; a['iv'] = [iv[2], iv[3], iv[0], iv[1]]; a['served']['iv'] = list(a['iv']); return None if iv[0] == iv[2] else ''
        seedone('swap_s_c', i, f)
    for i in pick(ivs):
        def f(c, a):
            bs = [n for n in a['nodes'] if n.get('p4a_kind') == 'B' and n['id'] != a['root'] and float.fromhex(n['box'][1]) > float.fromhex(n['box'][0])]
            if not bs: return None
            n = rng.choice(bs); n['box'][1] = dn1(n['box'][1]); return 'node %d s_hi 1 ulp down' % n['id']
        seedone('node_box_narrowed', i, f)
    for i in pick(ivs, 3):
        def f(c, a): s, cc = a['oracle']['tv']; a['iv'] = [s, s, cc, cc]; a['served']['iv'] = list(a['iv']); return 'iv = oracle point'
        seedone('forgery_point', i, f)
    for i in pick(ivs):
        def f(c, a): a['p4a']['mass'] = (2.0 * float.fromhex(c['pack']['eps']['s'])).hex(); return 'mass = 2 eps_s'
        seedone('mass_over_budget', i, f)
    for i in pick(ivs):
        def f(c, a): a['p4a']['mass'] = (float.fromhex(a['p4a']['mass']) / 2).hex(); return 'mass / 2'
        seedone('mass_understated', i, f)
    for i in pick(ivs):
        def f(c, a):
            ps = [n for n in a['nodes'] if n.get('p4a_kind') == 'P']
            n = rng.choice(ps); n['iota'] = (float.fromhex(n['iota']) / 2).hex(); return 'node %d iota / 2' % n['id']
        seedone('iota_understated', i, f)
    for i in pick(ivs + exact):
        def f(c, a):
            byid = {n['id']: n for n in a['nodes']}
            cand = [n for n in a['nodes'] if n['op'] in 'MCVW' and n.get('p4a_kind') in ('X', 'B') and n['id'] != a['root']
                    and float.fromhex(n['iota']) > float.fromhex(a['p4a']['tau'] if a['p4a']['k'] else '0x1p-60')]
            if not cand: return None
            n = rng.choice(cand)
            # drop its descendants that only it reaches (approximation: drop all its strict descendants not referenced elsewhere)
            keep = set(byid); st = list(n['ch']); desc = set()
            while st:
                v = st.pop()
                if v in desc or v not in byid: continue
                desc.add(v); st += byid[v]['ch']
            others = set()
            for m in a['nodes']:
                if m['id'] not in desc and m['id'] != n['id']: others.update(m['ch'])
            drop = {v for v in desc if v not in others}
            a['nodes'] = [m for m in a['nodes'] if m['id'] not in drop]
            n['p4a_kind'] = 'P'; n['tv'] = None; n['side'] = {}; n.pop('box', None)
            a['p4a']['nprune'] += 1
            return 'node %d (iota %s) claimed pruned' % (n['id'], n['iota'])
        seedone('pruned_above_threshold', i, f)
    for i in pick(ivs):
        def f(c, a):
            k = a['p4a']['k']; mx = max(float.fromhex(n['iota']) for n in a['nodes'] if n.get('p4a_kind') == 'P')
            k2 = k
            while math.ldexp(1.0, -k2) >= mx: k2 += 1
            a['p4a']['k'] = k2; a['p4a']['tau'] = math.ldexp(1.0, -k2).hex(); return 'k %d -> %d (largest pruned iota %.3g)' % (k, k2, mx)
        seedone('tau_lowered', i, f)
    for i in pick(ivs):
        def f(c, a): a['p4a']['tau'] = (1.5 * float.fromhex(a['p4a']['tau'])).hex(); return 'tau * 1.5'
        seedone('tau_off_ladder', i, f)
    for i in pick(ivs):
        def f(c, a):
            ps = [n for n in a['nodes'] if n.get('p4a_kind') == 'P']
            n = rng.choice(ps); a['nodes'] = [m for m in a['nodes'] if m['id'] != n['id']]; return 'node %d record removed' % n['id']
        seedone('dropped_pruned_record', i, f)
    for i in pick(ivs):
        def f(c, a): a['p4a']['E_s'] = float.fromhex(a['p4a']['mass']).hex(); return 'E_s = mass (hull excess and slack dropped)'
        seedone('sigma_width_understated', i, f)
    for i in pick(ivs, 1):
        def f(c, a): a['p4a']['C'] = (math.e / 2).hex(); return 'C = e/2'
        seedone('C_changed', i, f)
    for i in pick(ivs, 1):
        def f(c, a): c['pack']['eps']['s'] = (float.fromhex(c['pack']['eps']['s']) / 2).hex(); return 'pack eps_s / 2'
        seedone('eps_understated', i, f)
    for i in pick(ivs):
        def f(c, a):
            es = float.fromhex(c['pack']['eps']['s']); iv = a['iv']
            iv[0] = max(0.0, float.fromhex(iv[1]) - 2 * es).hex(); a['served']['iv'] = list(iv); return 's_lo = s_hi - 2 eps_s'
        seedone('width_over_eps', i, f)
    for i in pick(ivs + exact):
        def f(c, a): s = float.fromhex(a['iv'][1]); a['oracle']['tv'][0] = math.nextafter(s, math.inf).hex(); return 'oracle s 1 ulp above the interval'
        seedone('oracle_outside', i, f)
    for i in pick(empt):
        def f(c, a):
            a['empty'] = False; a['iv'] = ['0x0p+0', '0x1p+0', '0x0p+0', '0x1p+0']; a['p4a']['kind'] = 'I'
            for q in c['answers']:
                for fl in q['query_roots']:
                    if fl[0] == a['root']: fl[1] = False
            return 'no-proof answer given [0,1]x[0,1]'
        seedone('empty_flip', i, f)
    ok = 0; n = 0; conf = {}
    with open(os.path.join(out, 'seeds.tsv'), 'w') as fo:
        fo.write('kind\tchange\tanswer\texpected\tverdict\twhere\tdetail\tmatch\n')
        for r in rows:
            kind, exp, got = r[0], set(r[3].split('|')), r[4]
            m = got in exp
            if not kind.startswith('null'):
                n += 1; ok += m; conf.setdefault(kind, {}).setdefault(got, 0); conf[kind][got] += 1
            fo.write('\t'.join([r[0], r[1], r[2], r[3], r[4], r[5], r[6][:160], 'yes' if m else 'NO']) + '\n')
    reasons = sorted({g for v in conf.values() for g in v})
    with open(os.path.join(out, 'confusion.tsv'), 'w') as fo:
        fo.write('kind\t' + '\t'.join(reasons) + '\n')
        for k in KINDS:
            if k in conf: fo.write(k + '\t' + '\t'.join(str(conf[k].get(g, 0)) for g in reasons) + '\n')
    nulls = [r for r in rows if r[0].startswith('null')]
    print('P4A_SEEDS seeds=%d rejected_with_matching_reason=%d kinds=%d null_accept=%d/%d' % (n, ok, len(conf), sum(1 for r in nulls if r[4] == 'ACCEPT'), len(nulls)))

main()
