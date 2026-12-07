#!/usr/bin/env python3
"""P2H census: does every pack carry contract, scope and weight domain (and its folds' order)?

Packs enumerated (a real walk, nothing listed by hand):
  (i)  PLN-kernel cache entries under each ROOT given: every directory holding manifest.json + kb.dag (the C t_cc ccache
       entries the router's answer path reads, and the sigcache.py entries of the router's EXPORTCMP step);
       entries moved aside by a verification DIFF (KEY.dropped-TIME) are counted separately (no longer loadable);
  (ii) the M1 packs: packs/*/manifest.json under --m1 DIR.
PLN entry checks (any failure -> the entry is listed and the census fails):
  manifest "p2h" block with contract, weight, scope, scope_by, obs, decl_sha; decl.json present, sha == decl_sha;
  decl contract/weight valid; every rule entry and fold has a scope; every fold has order and order_src; the rule counts
  cover every DAG node; one p9-fold record per F node, with its children in DAG order; a counting pack lists each answer
  node once per query (Q lines); key component "decl" ==
  decl_inputs; and decl.json == the independent re-derivation (p2h_decl.derive) from kb.dag/kb.map + registry + override.
M1 checks: x_cettapack.p2h with contract, weight, scope, rules (each with scope), folds.
usage: p2h_census.py --registry R [--m1 PACKSDIR] [--tsv OUT] ROOT...      exit 0 iff 100% pass
"""
import sys, os, json, hashlib, argparse
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p2h_decl as P

def sha(b): return hashlib.sha256(b).hexdigest()

def check_pln(e, reg):
    bad = []
    try: m = json.load(open(os.path.join(e, 'manifest.json')))
    except Exception as x: return ['manifest unreadable %s' % x], {}, None
    s = m.get('p2h')
    if not s: return ['no p2h block in manifest'], m, None
    for k in ('contract', 'weight', 'scope', 'scope_by', 'obs', 'decl_sha'):
        if k not in s: bad.append('manifest p2h lacks ' + k)
    dp = os.path.join(e, 'decl.json')
    if not os.path.exists(dp): bad.append('decl.json missing'); return bad, m, None
    raw = open(dp, 'rb').read(); d = json.loads(raw)
    if sha(raw) != s.get('decl_sha'): bad.append('decl_sha mismatch')
    if not P.valid_contract(d.get('contract', '')): bad.append('contract invalid: %r' % d.get('contract'))
    if d.get('weight') not in P.WEIGHTS: bad.append('weight invalid: %r' % d.get('weight'))
    if d.get('scope') not in ('any', 'closed', 'unknown', 'vacuous'): bad.append('pack scope missing')
    if (d.get('scope') == 'vacuous') != (not d.get('rules') and not d.get('folds')): bad.append('vacuous scope iff empty pack violated')   # p3a
    if d.get('scope') == 'unknown': bad.append('pack scope unknown (%s)' % d.get('scope_by'))
    for r in d.get('rules', []):
        if not r.get('scope') or r['scope'] == 'unknown': bad.append('rule without a registered scope: %s %s' % (r.get('op'), r.get('match')))
    for f in d.get('folds', []):
        for k in ('scope', 'order', 'order_src'):
            if not f.get(k) or f[k] in ('?', 'unknown'): bad.append('fold %s#%s lacks %s' % (f.get('kind'), f.get('node'), k))
    dag = open(os.path.join(e, 'kb.dag')).read().split('\n')
    nodes = [l.split() for l in dag if len(l.split()) >= 2 and l.split()[0] not in ('N', 'Q')]
    if sum(r.get('n', 0) for r in d.get('rules', [])) != len(nodes): bad.append('rule counts do not cover the DAG (%d vs %d nodes)' % (sum(r.get('n', 0) for r in d.get('rules', [])), len(nodes)))
    F = [p for p in nodes if p[0] == 'F']; pf = [f for f in d.get('folds', []) if f.get('kind') == 'p9-fold']
    if len(F) != len(pf): bad.append('F nodes %d != p9-fold records %d' % (len(F), len(pf)))
    for p, f in zip(F, pf):
        if [int(x) for x in p[3:3 + int(p[2])]] != f.get('children'): bad.append('fold #%s children differ from the DAG' % p[1])
    if m.get('components', {}).get('decl') != d.get('decl_inputs'): bad.append('key component decl != decl_inputs')
    # counting domain: the native join (pln-join-k against the snapshot-keyed proof-fact index) multiplies a duplicated
    # kernel answer (d copies print d*d times; fixture M), so a counting pack must list each answer node once per query
    for l in dag:
        t = l.split()
        if len(t) >= 3 and t[0] == 'Q':
            a = t[3:3 + int(t[2])]
            if len(set(a)) != len(a) and d.get('weight') == 'counting': bad.append('Q %s lists an answer node twice (counting pack)' % t[1])
    prog = m.get('program') or m.get('example') or ''
    ovr = (prog[:-6] if prog.endswith('.metta') else prog) + '.decl'
    # the override is read as it is now; an entry whose override changed since would differ in decl_inputs, reported above
    try:
        dd = P.derive_files(os.path.join(e, 'kb.dag'), os.path.join(e, 'kb.map'), reg, ovr)
        if P.canon(dd) != raw.decode(): bad.append('decl.json != independent re-derivation')
    except Exception as x: bad.append('re-derivation failed: %s' % x)
    return bad, m, d

def check_m1(path):
    bad = []; m = json.load(open(path)); s = m.get('x_cettapack', {}).get('p2h')
    if not s: return ['no x_cettapack.p2h'], None
    if s.get('contract') not in ('ordered-stream', 'bag', 'set') and not str(s.get('contract', '')).startswith('observation:'): bad.append('contract invalid')
    if s.get('weight') not in P.WEIGHTS: bad.append('weight invalid')
    if s.get('scope') not in ('any', 'closed'): bad.append('scope missing')
    if not s.get('rules'): bad.append('no rule entries')
    for r in s.get('rules', []):
        if r.get('scope') not in ('any', 'closed') and not str(r.get('scope', '')).startswith('observation:'): bad.append('rule without scope')
    if 'folds' not in s: bad.append('folds missing')
    return bad, s

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--registry', required=True); a.add_argument('--m1'); a.add_argument('--tsv'); a.add_argument('roots', nargs='*')
    o = a.parse_args(); rows = []; fails = 0; dropped = 0; seen = set(); C = Counter()
    for root in o.roots:
        for dp, dns, fns in os.walk(root):
            if 'manifest.json' in fns and 'kb.dag' in fns:
                real = os.path.realpath(dp)
                if real in seen: continue
                seen.add(real)
                kind = 'sigcache' if os.path.basename(os.path.dirname(dp)) == 'cache' else 'tcc'
                if '.dropped-' in os.path.basename(dp): dropped += 1; kind += '-dropped'
                bad, m, d = check_pln(dp, o.registry)
                C['pln-' + kind] += 1
                if d: C['contract=' + d['contract']] += 1; C['weight=' + d['weight']] += 1; C['scope=' + d['scope']] += 1
                if d and any(f.get('order_src') == 'trace-fitted' for f in d.get('folds', [])): C['with_trace_fitted_fold'] += 1
                if d and d.get('folds'): C['with_folds'] += 1
                if bad: fails += 1
                rows.append((kind, dp, 'FAIL' if bad else 'OK', d['contract'] if d else '-', d['weight'] if d else '-', d['scope'] if d else '-',
                             len(d['rules']) if d else 0, len(d['folds']) if d else 0, '|'.join(bad)))
    if o.m1:
        for n in sorted(os.listdir(o.m1)):
            p = os.path.join(o.m1, n, 'manifest.json')
            if not os.path.exists(p): continue
            bad, s = check_m1(p); C['m1'] += 1
            if bad: fails += 1
            rows.append(('m1', p, 'FAIL' if bad else 'OK', s.get('contract') if s else '-', s.get('weight') if s else '-', s.get('scope') if s else '-',
                         len(s.get('rules', [])) if s else 0, len(s.get('folds', [])) if s else 0, '|'.join(bad)))
    if o.tsv:
        with open(o.tsv, 'w') as f:
            f.write('kind\tentry\tstatus\tcontract\tweight\tscope\trules\tfolds\tproblems\n')
            for r in rows: f.write('\t'.join(map(str, r)) + '\n')
    for r in rows:
        if r[2] == 'FAIL': print('CENSUS_FAIL %s %s %s' % (r[0], r[1], r[8]))
    n = len(rows)
    print('CENSUS packs=%d pass=%d fail=%d (%s) dropped_entries=%d -> %s' % (n, n - fails, fails, ' '.join('%s=%d' % kv for kv in sorted(C.items())), dropped,
          '100% carry contract, scope and weight domain' if n and not fails else 'NOT 100%'))
    sys.exit(0 if n and not fails else 1)
