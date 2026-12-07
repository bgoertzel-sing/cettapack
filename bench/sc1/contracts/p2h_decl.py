#!/usr/bin/env python3
"""P2H (t-2026-12-07-cettapack-sc-p2h-contracts): pack declarations -- contract, validity scope, weight domain, folds.

This is the Python side, written independently of t_cc's C derivation (bench/sc1/cpx/cpx_cache.c). It is used
  - as the background verification of every PLN-kernel pack the router builds (accept_p2f.sh vcommit, before put):
    re-derive decl.json from the entry's kb.dag/kb.map + registry + override and compare byte for byte;
  - by the census (p2h_census.py) and the fixtures;
  - by mk_replay.py (merge legality: dedup only in the Bool domain; contract-dependent answer comparison).

Declaration of a PLN-kernel pack (decl.json in the cache entry, canonical: json.dumps(sort_keys=True) + newline):
  contract     ordered-stream (default) | bag | set | observation:NAME        what the pack promises to match
  weight       counting (default) | bool                                         how its answers combine
  rules        one entry per registry row used: op, match, kind, n (nodes), scope   (the rule registry, per entry)
  folds        one entry per fold: DAG F nodes (children in order), base rates folded at export, P7 ground folds;
               each with scope, order and order_src (trace-fitted where the order was fitted to a chainer trace)
  scope        pack scope = meet of its entries: any | closed | unknown;  scope_by: the first entry that makes it closed
  obs          observation a rule is restricted to ('' if none)
  decl_inputs  sha256(sha(registry) + newline + sha(override)) = the key component "decl"
CLI:
  p2h_decl.py derive DAG MAP REGISTRY [OVERRIDE]        print decl.json
  p2h_decl.py verify ENTRY REGISTRY [OVERRIDE]           P2H_VERIFY OK|MISMATCH (exit 0|1)
  p2h_decl.py check ENTRY --require R --use U            P2H_CHECK OK|REFUSED reason (exit 0|3)
  p2h_decl.py observe NAME FILE                          print the observation NAME of a program output
"""
import sys, os, json, hashlib, re, math
from collections import Counter

DECL_VERSION = 'p2h-decl-1'
CONTRACTS = ('ordered-stream', 'bag', 'set')
WEIGHTS = ('counting', 'bool', 'signed')   # p3b: signed = integer amplitudes (the soundness fixtures; no PLN pack declares it)

def sha(b): return hashlib.sha256(b).hexdigest()
def fsha(p):
    if not p or not os.path.exists(p): return sha(b'')
    return sha(open(p, 'rb').read())
def decl_inputs(reg_path, ovr_path): return sha((fsha(reg_path) + '\n' + fsha(ovr_path)).encode())

def load_registry(path):
    R = {'version': '?', 'default': {}, 'rules': [], 'folds': []}
    for l in open(path):
        p = l.split()
        if not p or p[0].startswith('#'): continue
        if p[0] == 'version': R['version'] = p[1]
        elif p[0] == 'default': R['default'][p[1]] = p[2]
        elif p[0] == 'rule': R['rules'].append(dict(op=p[1], cls=p[2], kind=p[3], scope=p[4]))
        elif p[0] == 'fold': R['folds'].append(dict(sel=p[1], kind=p[2], order=p[3], src=p[4]))
    return R

def read_override(path):
    o = {}
    if path and os.path.exists(path):
        for l in open(path):
            p = l.split()
            if len(p) >= 2 and not p[0].startswith('#') and p[0] in ('contract', 'weight', 'eps_s', 'eps_c'): o[p[0]] = p[1]
    return o

# ---- p4a (t-2026-12-07-cettapack-sc-p4a-w2-intervals): the full-closure observation contracts and their budget ----
#   contract observation:full-closure-tv         the exact full-closure TV per query (eps 0; no eps line allowed)
#   contract observation:full-closure-interval   a certified interval containing it; eps_s and eps_c required, in (0, 1]
# The eps tokens are kept verbatim in decl.json ("p4a") and the manifest summary ("p4a_eps"); the override file's sha is
# part of the key (component decl), so a budget change is a key change. Mass-based pruning needs a nonnegative weight.
FC_TV, FC_IV = 'observation:full-closure-tv', 'observation:full-closure-interval'
EPS_CHARS = re.compile(r'^[0-9a-fA-FxXpP.+-]+$')
def parse_eps(tok):
    if not tok or not EPS_CHARS.match(tok): return None
    try: x = float.fromhex(tok) if tok.lstrip('+-').lower().startswith('0x') else float(tok)
    except ValueError: return None
    return x if math.isfinite(x) else None
def p4a_check(contract, weight, p4a_eps):
    """the P4A part of the load check: (ok, reason)"""
    toks = (p4a_eps or '').split(' ') if p4a_eps else []
    if contract == FC_IV:
        es = [parse_eps(t) for t in toks] if len(toks) == 2 else [None]
        if any(x is None or not (0.0 < x <= 1.0) for x in es): return False, 'p4a:eps-invalid'
        if weight not in ('counting', 'bool'): return False, 'p4a:mass-pruning-needs-nonnegative-weight'
    elif p4a_eps:
        return False, 'p4a:eps-on-exact-contract' if contract == FC_TV else 'p4a:eps-without-full-closure-contract'
    return True, 'OK'

def valid_contract(c): return c in CONTRACTS or (c.startswith('observation:') and len(c) > 12)
def sanitize(s): return re.sub(r'[^A-Za-z0-9_:+.\-]', '_', s)
def lclass(label):
    if '= (foldall-cpu' in label: return 'cpu-foldall'
    return label.split(' ', 1)[0]

def derive(dag_text, map_text, reg, reg_sha_hex, ovr, ovr_sha_hex):
    lab = {}
    for l in map_text.split('\n'):
        p = l.split(' ', 1)
        if p[0].isdigit(): lab[int(p[0])] = p[1] if len(p) > 1 else ''
    fold_row = {f['sel']: f for f in reg['folds']}
    cnt = Counter(); folds = []
    for l in dag_text.split('\n'):
        p = l.split()
        if len(p) < 2 or p[0] in ('N', 'Q'): continue
        op = p[0]; i = int(p[1]); label = lab.get(i, ''); cls = lclass(label)
        row = None
        for k, r in enumerate(reg['rules']):
            if r['op'] == op and (r['cls'] == '*' or r['cls'] == cls): row = (k, r); break
        if row: cnt[(op, row[1]['cls'], row[1]['kind'], row[1]['scope'])] += 1
        else: cnt[(op, '?' + sanitize(cls), 'unregistered', 'unknown')] += 1
        if op == 'F':
            f = fold_row.get('op:F'); n = int(p[2])
            d = dict(node=i, n=n, children=[int(x) for x in p[3:3 + n]])
            if f: d.update(kind=f['kind'], order=f['order'], order_src=f['src'], scope='closed')
            else: d.update(kind='unregistered', order='?', order_src='?', scope='unknown')
            folds.append(d)
        if cls == 'cpu-foldall':
            f = fold_row.get('class:cpu-foldall')
            d = dict(node=i)
            if f: d.update(kind=f['kind'], order=f['order'], order_src=f['src'], scope='closed')
            else: d.update(kind='unregistered', order='?', order_src='?', scope='unknown')
            folds.append(d)
        c = label.count('(foldall-proof')
        if c:
            f = fold_row.get('label:(foldall-proof')
            d = dict(node=i, count=c)
            if f: d.update(kind=f['kind'], order=f['order'], order_src=f['src'], scope='closed')
            else: d.update(kind='unregistered', order='?', order_src='?', scope='unknown')
            folds.append(d)
    rules = [dict(op=o, match=m, kind=k, n=n, scope=s) for (o, m, k, s), n in sorted(cnt.items(), key=lambda kv: (kv[0][0], kv[0][1]))]
    contract = ovr.get('contract', reg['default'].get('contract', 'ordered-stream'))
    weight = ovr.get('weight', reg['default'].get('weight', 'counting'))
    if not valid_contract(contract): contract = 'invalid'
    if weight not in WEIGHTS: weight = 'invalid'
    scopes = [f['scope'] for f in folds] + [r['scope'] for r in rules]
    obs = sorted(set(s[len('observation:'):] for s in scopes if s.startswith('observation:')))
    scope_by = ''
    if 'unknown' in scopes or len(obs) > 1:
        scope = 'unknown'
        for f in folds:
            if f['scope'] == 'unknown': scope_by = 'fold:%s#%d' % (f['kind'], f['node']); break
        if not scope_by:
            for r in rules:
                if r['scope'] == 'unknown': scope_by = 'rule:%s:%s' % (r['op'], r['match']); break
    elif 'closed' in scopes:
        scope = 'closed'
        for f in folds:
            if f['scope'] == 'closed': scope_by = 'fold:%s#%d:%s:%s' % (f['kind'], f['node'], f['order'], f['order_src']); break
        if not scope_by:
            for r in rules:
                if r['scope'] == 'closed': scope_by = 'rule:%s:%s:%s' % (r['op'], r['match'], r['kind']); break
    elif rules or folds: scope = 'any'
    else: scope = 'vacuous'; scope_by = 'empty-pack'   # p3a: an empty pack proves nothing; vacuous does not cover open reuse
    di = sha((reg_sha_hex + '\n' + ovr_sha_hex).encode())
    d = dict(p2h=DECL_VERSION, registry=reg['version'], contract=contract, weight=weight, scope=scope, scope_by=scope_by,
             obs=obs[0] if len(obs) == 1 else '', rules=rules, folds=folds, decl_inputs=di)
    if 'eps_s' in ovr or 'eps_c' in ovr:   # p4a: only when the override declares a budget (every other pack: unchanged)
        d['p4a'] = dict(eps_s=sanitize(ovr.get('eps_s', '')), eps_c=sanitize(ovr.get('eps_c', '')))
    return d

def p4a_eps_of(d):
    p = d.get('p4a')
    return ('%s %s' % (p['eps_s'], p['eps_c'])) if p else ''

def canon(d): return json.dumps(d, sort_keys=True) + '\n'

def derive_files(dag, mp, regp, ovrp=None):
    reg = load_registry(regp)
    return derive(open(dag).read(), open(mp).read(), reg, fsha(regp), read_override(ovrp), fsha(ovrp))

# ---- load check (mirrors cpx_cache.c p2h_covers; used by the census and the fixtures) ----
def covers(summary, require, use):
    c, w, s, ob = summary.get('contract'), summary.get('weight'), summary.get('scope'), summary.get('obs', '')
    if c == 'invalid' or w == 'invalid' or c is None or w is None: return False, 'decl-invalid'
    if s == 'unknown' or s is None: return False, 'scope-unknown:%s' % summary.get('scope_by', '')
    if ob and require != 'observation:' + ob: return False, 'scope-observation:%s' % ob
    if ob and c != 'observation:' + ob: return False, 'decl-inconsistent:obs=%s,contract=%s' % (ob, c)
    if not (c == require or c == 'ordered-stream' or (c == 'bag' and require == 'set')):
        return False, 'contract:%s<%s' % (c, require)
    if require.startswith('observation:full-closure') and c != require:   # p4a: not a projection of the ordered stream
        return False, 'contract:%s<%s' % (c, require)
    if use == 'open' and s != 'any': return False, 'scope:%s:%s' % (s, summary.get('scope_by', ''))
    if use not in ('open', 'closed'): return False, 'use-unknown:%s' % use
    return p4a_check(c, w, summary.get('p4a_eps', ''))

# ---- merge legality (weight domain) ----
class MergeRefused(Exception): pass
def dedup(weight, xs):
    """remove duplicate answers: legal only in an idempotent domain (Bool: a+a=a). In counting a+a=2a, so refused."""
    if weight != 'bool': raise MergeRefused('dedup on a %s-domain pack (a+a != a)' % weight)
    return list(dict.fromkeys(xs))
def merge(weight, items):
    """p3b: combine weighted configurations [(config, w)] that share a config (plan section 2 #5: merging duplicate
    configurations only when the weight domain allows it). bool: w in {0, 1}, combine = or (idempotent, the dedup pass);
    counting: w >= 0, combine = + (multiplicities kept); signed: integer amplitudes, combine = + (paths interfere and may
    cancel). A negative weight in a counting pack is refused: a signed amplitude is not a multiplicity, and summing its
    absolute value would add paths that cancel. Returns [(config, w)] in first-seen order."""
    if weight not in WEIGHTS: raise MergeRefused('merge on an unknown weight domain %r' % (weight,))
    if weight == 'bool' and any(w not in (0, 1) for _, w in items): raise MergeRefused('bool-domain merge with a weight outside {0,1}')
    if weight == 'counting' and any(w < 0 for _, w in items): raise MergeRefused('negative weight in a counting-domain pack (signed amplitudes are not multiplicities)')
    out = {}
    for c, w in items:
        out[c] = max(out.get(c, 0), w) if weight == 'bool' else out.get(c, 0) + w
    return list(out.items())
def bag_equal(xs, ys):
    """multiset equality: multiplicity-preserving, legal in counting and Bool"""
    return Counter(xs) == Counter(ys)
def set_equal(weight, xs, ys):
    return set(dedup(weight, xs)) == set(dedup(weight, ys))

def load_decl():
    """mk_replay hook: the router passes P2H_DECL=<entry>/decl.json when the checks are on; unset -> None (no change)"""
    p = os.environ.get('P2H_DECL')
    if not p: return None
    return json.load(open(p))

# ---- observations (projections of a program's printed output) ----
def _toks(s):
    return re.findall(r'"(?:[^"\\]|\\.)*"|[()\[\]]|[^\s()\[\]"]+', s)
def _parse(ts, i):
    if ts[i] in ('(', '['):
        close = ')' if ts[i] == '(' else ']'; o = [ts[i]]; i += 1
        while i < len(ts) and ts[i] != close:
            x, i = _parse(ts, i); o.append(x)
        if i >= len(ts): raise ValueError('unbalanced')
        o.append(close); return o, i + 1
    if ts[i] in (')', ']'): raise ValueError('unbalanced')
    return ts[i], i + 1
def _final_stv(x):
    if isinstance(x, list):
        inner = x[1:-1]
        if x[0] == '(' and len(inner) == 4 and inner[0] == ':':
            return ['(', _final_stv(inner[2]), _final_stv(inner[3]), ')']
        return [x[0]] + [_final_stv(y) for y in inner] + [x[-1]]
    return x
def _S(x):
    if isinstance(x, list): return x[0] + ' '.join(_S(y) for y in x[1:-1]) + x[-1]
    return x
def observe(name, text):
    if name != 'final-stv': raise ValueError('unknown observation ' + name)
    out = []
    for line in text.split('\n'):
        try:
            ts = _toks(line); i = 0; parts = []
            while i < len(ts):
                x, i = _parse(ts, i); parts.append(_S(_final_stv(x)))
            out.append(' '.join(parts))
        except (ValueError, IndexError):
            out.append(line)
    return '\n'.join(out)

def manifest_summary(entry):
    m = json.load(open(os.path.join(entry, 'manifest.json')))
    return m, m.get('p2h')

def verify(entry, regp, ovrp=None):
    """background verification: re-derive decl.json independently and compare with what t_cc wrote at load time"""
    bad = []
    d = derive_files(os.path.join(entry, 'kb.dag'), os.path.join(entry, 'kb.map'), regp, ovrp); txt = canon(d)
    dp = os.path.join(entry, 'decl.json')
    if not os.path.exists(dp): bad.append('decl.json missing')
    else:
        got = open(dp).read()
        if got != txt: bad.append('decl.json differs from the re-derivation')
    m, s = manifest_summary(entry)
    if not s: bad.append('manifest has no p2h block')
    else:
        for k in ('contract', 'weight', 'scope', 'scope_by', 'obs'):
            if s.get(k) != d[k]: bad.append('manifest %s=%r != %r' % (k, s.get(k), d[k]))
        if s.get('p4a_eps', '') != p4a_eps_of(d): bad.append('manifest p4a_eps=%r != %r' % (s.get('p4a_eps', ''), p4a_eps_of(d)))
        if os.path.exists(dp) and s.get('decl_sha') != sha(open(dp, 'rb').read()): bad.append('manifest decl_sha != sha(decl.json)')
    if m.get('components', {}).get('decl') != d['decl_inputs']: bad.append('key component decl != decl_inputs')
    return (not bad), bad, d

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit(2)
    if a[0] == 'derive':
        sys.stdout.write(canon(derive_files(a[1], a[2], a[3], a[4] if len(a) > 4 else None)))
    elif a[0] == 'verify':
        ok, bad, d = verify(a[1], a[2], a[3] if len(a) > 3 else None)
        print('P2H_VERIFY %s entry=%s contract=%s weight=%s scope=%s folds=%d rules=%d%s' % ('OK' if ok else 'MISMATCH', os.path.basename(a[1].rstrip('/')),
              d['contract'], d['weight'], d['scope'], len(d['folds']), len(d['rules']), '' if ok else ' why=' + '|'.join(b.replace(' ', '_') for b in bad)))
        sys.exit(0 if ok else 1)
    elif a[0] == 'check':
        req = a[a.index('--require') + 1]; use = a[a.index('--use') + 1]
        m, s = manifest_summary(a[1]); ok, why = covers(s or {}, req, use)
        print('P2H_CHECK %s %s' % ('OK' if ok else 'REFUSED', why)); sys.exit(0 if ok else 3)
    elif a[0] == 'observe':
        sys.stdout.write(observe(a[1], open(a[2]).read()))
    else: print(__doc__); sys.exit(2)
