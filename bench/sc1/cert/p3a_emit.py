#!/usr/bin/env python3
"""p3a_emit.py -- certificate emitter for PLN-kernel packs (P3A, t-2026-12-07-cettapack-sc-p3a-certificates).

The proposer side. It writes cert.json for one pack: per pack the signature (static key components and the dynamic
binders = the query forms), contract, weight, the scope of every registry row and fold the pack uses, metric and eps
(exact: 'bit-exact float64', 0), residual and dependency hashes; per answer of every query the demand sub-DAG in
evaluation order with each node's op, children in order, constants, rule ID (registry row), scope, the kernel's own
value (witness, from t_cert: the in-process kernel CeTTa serves from), the side conditions it relied on, and the fold
order witness of every P9 fold (facts in KB order, then derived MP children by strength high to low, ties by fact
index). Values are exact hex floats. A self-hash binds each record; the pack signature hash binds the answers.
The checker is p3a_replay.py, which shares no code with this file or the kernel.

usage: p3a_emit.py --tcert BIN --registry REG --tvlib TV --out CERT (--entry DIR | --dag F --map F)
                   [--override F] [--program P] [--replay F] [--served-out F] [--capture F] [--qprefix PREFIX]
                   [--name N] [--static k=v,..] [--answers all|native]
  --entry DIR     a t_cc cache entry (kb.dag, kb.map, manifest.json, decl.json): signature from the manifest
  --capture F     the router's capture output: the kernel list CeTTa printed per query (served value) and the chainer's
                  answers; with --qprefix (acc_NAME: its closedq/openq json and logs) the router's SERVE decisions
  --answers native  certify only queries the router serves natively (pln-qi in --replay); default all
prints: P3A_EMIT ok answers=N nodes=M empty_roots=E ms=T
P4A (t-2026-12-07-cettapack-sc-p4a-w2-intervals): --tcert-mode exact runs the witness binary with --exact (pln_kernel4,
the fixed kernel: no proof propagates); --p4a-kernel BIN --p4a-eps 'EPS_S EPS_C' builds interval answers from
'BIN DAG MAP --iv EPS_S EPS_C' (metric p4a-iv-1, eps {s, c}); --oracle F / --served-iv F (JSON per query: {"tv": [s, c]},
{"iv": [sl, sh, cl, ch]} or {"empty": true}) add the oracle and served references; --chainer-info F adds chainer_b100
(information only). Side conditions follow the propagate semantics (X/R over their non-empty children; an inversion's
consistency from its constants), which equals P3A's on every node without an empty child.
"""
import sys, os, json, hashlib, re, subprocess, time

CERT_VERSION = 'p3a-cert-1'


def sha_bytes(b): return hashlib.sha256(b).hexdigest()


def sha_file(p):
    if not p or not os.path.exists(p): return sha_bytes(b'')
    with open(p, 'rb') as f: return sha_bytes(f.read())


def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def H(o): return sha_bytes(canon(o).encode())


def hx(x): return float(x).hex()


def read_dag(path):
    nodes, qs, qorder = {}, {}, []
    for line in open(path):
        t = line.split()
        if not t or t[0] == 'N': continue
        if t[0] == 'Q':
            qi = int(t[1]); qs[qi] = [int(x) for x in t[3:3 + int(t[2])]]; qorder.append(qi); continue
        op, i = t[0], int(t[1])
        if op == 'L': ch, pr = [], t[2:4]
        elif op in 'MCVW': ch, pr = [int(t[2])], t[3:]
        elif op == 'U': ch, pr = [int(x) for x in t[2:5]], t[5:]
        elif op == 'P': ch, pr = [int(t[2]), int(t[3])], []
        else: ch, pr = [int(x) for x in t[3:3 + int(t[2])]], []
        nodes[i] = {'op': op, 'ch': ch, 'p': [hx(x) for x in pr]}
    return nodes, qs, qorder


def read_map(path):
    lab, qmap = {}, {}
    for line in open(path):
        line = line.rstrip('\n')
        if line.startswith('Q '):
            head = line.split(' exp ', 1)[0].split(' ', 3)
            if len(head) == 4: qmap[int(head[1])] = (head[2], head[3])
            continue
        a, _, b = line.partition(' ')
        if a.isdigit(): lab[int(a)] = b
    return lab, qmap


def lclass(label):
    return 'cpu-foldall' if '= (foldall-cpu' in label else (label.split(' ', 1)[0] if label else '')


def read_registry(path):
    rules, folds = [], {}
    for line in open(path):
        t = line.split()
        if not t or t[0].startswith('#'): continue
        if t[0] == 'rule': rules.append(dict(row=len(rules), op=t[1], cls=t[2], kind=t[3], scope=t[4]))
        elif t[0] == 'fold': folds[t[1]] = dict(kind=t[2], order=t[3], order_src=t[4])
    return rules, folds


def pick_rule(rules, op, cls):
    for r in rules:
        if r['op'] == op and r['cls'] in ('*', cls): return r
    return None


def rid(r): return 'rule#%d:%s:%s:%s' % (r['row'], r['op'], r['cls'], r['kind'])


def scope_meet(xs):
    xs = list(xs)
    if not xs: return 'vacuous'
    if 'unknown' in xs: return 'unknown'
    if 'closed' in xs: return 'closed'
    return 'any' if all(x == 'any' for x in xs) else 'unknown'


def run_tcert(tcert, dag, mp, every=False, mode=None):
    out = subprocess.run([tcert, dag, mp] + (['--exact'] if mode == 'exact' else ['--all'] if every else []), capture_output=True, text=True)
    if out.returncode != 0: raise SystemExit('t_cert rc=%d %s' % (out.returncode, out.stdout[-300:] + out.stderr[-300:]))
    W, R = {}, {}
    for line in out.stdout.split('\n'):
        t = line.split()
        if not t: continue
        if t[0] == 'W': W[int(t[1])] = dict(op=t[2], empty=t[3] == '1', s=float.fromhex(t[4]), c=float.fromhex(t[5]))
        elif t[0] == 'R': R.setdefault(int(t[1]), []).append(dict(j=int(t[2]), root=int(t[3]), empty=t[4] == '1', s=float.fromhex(t[5]), c=float.fromhex(t[6])))
    return W, R


def tops(src):
    """top-level forms of a MeTTa program (for the KB order of facts)"""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == ';':
            j = src.find('\n', i); i = n if j < 0 else j; continue
        if c in '!(':
            st, k, d = i, (i + 1 if c == '!' else i), 0
            while k < n:
                ch = src[k]
                if ch == '"':
                    k += 1
                    while k < n and src[k] != '"': k += 2 if src[k] == '\\' else 1
                elif ch == '(':
                    d += 1
                elif ch == ')':
                    d -= 1
                    if d == 0: break
                k += 1
            out.append(src[st:k + 1]); i = k + 1; continue
        i += 1
    return out


def fact_order(program):
    """fact name -> its position among the program's compileadd facts (KB insertion order)"""
    idx = {}
    if not program or not os.path.exists(program): return idx
    for f in tops(open(program, errors='replace').read()):
        m = re.match(r'!?\(compileadd\s+\S+\s+\(:\s+([^\s()]+)\s', f)
        if m and m.group(1) not in idx: idx[m.group(1)] = len(idx)
    return idx


def side_of(n, W, i, skip_empty=False):
    """side conditions, derived from the kernel's own values (comparisons only): the branches the node relied on"""
    op, ch, p = n['op'], n['ch'], [float.fromhex(x) for x in n['p']]
    s = {}
    if op != 'L': s['children.nonempty'] = [not W[c]['empty'] for c in ch]
    cs = [W[c]['c'] for c in ch]
    if op in ('X', 'R'): cs = [W[c]['c'] for c in ch if not W[c]['empty']]   # p3b skip / p4a propagate: empty children are no proofs (identical without one)
    if op in ('A', 'B'): s['fold.zero_conf_step'] = [any(x <= 0.0 for x in cs[:j + 1]) for j in range(1, len(ch))]
    if op == 'O': s['fold.zero_conf_step'] = [any(x <= 0.0 for x in cs[:j + 1]) for j in range(len(ch))]
    if op == 'R': s['rev.zero_count_step'] = [all(x <= 0.0 for x in cs[:j + 1]) for j in range(1, len(cs))]
    if op == 'X' and cs:
        b, k = cs[0], 0
        for j in range(1, len(cs)):
            if cs[j] > b: b, k = cs[j], j
        s['max.choice'] = k
    elif op == 'X': s['max.choice'] = -1          # p4a: every proof empty, no choice
    if op in ('C', 'W'): s['hneg.a_full'] = p[0] >= 1.0
    if op in ('V', 'W', 'U'):
        if op == 'U': a_s, b_s = W[ch[1]]['s'], W[ch[2]]['s']
        else: a_s, b_s = p[0], p[2]
        deg = b_s <= 0.0 or b_s >= 1.0
        s['inv.b_degenerate'] = deg; s['inv.a_positive'] = a_s > 0.0
        if op == 'U': s['inv.consistent'] = True if (deg or a_s <= 0.0) else (not W[i]['empty'])
        else:   # p4a: from the constants (the node may be empty because its premise is), InversionConsistency
            sab = p[4]
            if op == 'W': sab = p[4]                  # the implication's strength is the CTV's positive strength
            s['inv.consistent'] = True if (deg or a_s <= 0.0) else (max(0.0, ((a_s + b_s) - 1.0) / a_s) <= sab and sab <= min(1.0, b_s / a_s))
    if op == 'F':
        s['fold.csum_positive'] = sum(cs) > 0.0
        s['fold.order_free'] = True      # proven at export (P9 refuses a fold whose sums depend on the order)
    if op == 'P':
        d = W[ch[1]]; e = W[ch[0]]
        s['orproj.d_full'] = d['s'] >= 1.0
        s['orproj.zero_conf'] = (not s['orproj.d_full']) and (e['c'] <= 0.0 or d['c'] <= 0.0)
    return s


def sexp(s, i):
    """parse one s-expression from s[i:] -> (tree, next index); atoms and strings as str"""
    while s[i].isspace(): i += 1
    if s[i] == '(':
        out = []; i += 1
        while True:
            while s[i].isspace(): i += 1
            if s[i] == ')': return out, i + 1
            x, i = sexp(s, i); out.append(x)
    if s[i] == '"':
        k = i + 1
        while s[k] != '"': k += 2 if s[k] == '\\' else 1
        return s[i:k + 1], k + 1
    k = i
    while k < len(s) and not s[k].isspace() and s[k] not in '()': k += 1
    return s[i:k], k


def stvs(tree, head):
    """every (HEAD s c) in a tree, in order"""
    out = []
    def walk(t):
        if isinstance(t, list):
            if len(t) == 3 and t[0] == head and all(isinstance(x, str) for x in t[1:]):
                try: out.append((float(t[1]), float(t[2]))); return
                except ValueError: pass
            for x in t: walk(x)
    walk(tree); return out


def capture_values(capture, qprefix):
    """per DAG query N: (kernel list printed by CeTTa, chainer answers, router decision) from the capture"""
    res = {}
    if not capture or not os.path.exists(capture) or not qprefix: return res
    qx = {}
    for kind in ('closedq', 'openq'):
        p = '%s.%s.json' % (qprefix, kind)
        if os.path.exists(p):
            for r in json.load(open(p)):
                qx[(kind, r['qx'])] = r
        lg = '%s.%s.log' % (qprefix, kind)
        if os.path.exists(lg):
            # a record starts with CLOSEDQ/OPENQ; a statement printed over several lines continues it (joined first)
            recs = []
            for line in open(lg):
                if re.match(r'^(?:CLOSEDQ|OPENQ) ', line) or not recs: recs.append(line.rstrip('\n'))
                else: recs[-1] += ' ' + line.strip()
            for line in recs:
                m = re.match(r'^(?:CLOSEDQ|OPENQ) (\d+) rq=\d+ (\S+) .*? (SERVE|FALLBACK)', line)
                if m and (kind, int(m.group(1))) in qx: qx[(kind, int(m.group(1)))]['decision'] = m.group(3)
    for line in open(capture, errors='replace'):
        if not (line.startswith('(capq ') or line.startswith('(capqc ')): continue
        try: t, _ = sexp(line, 0)
        except (IndexError, ValueError): continue
        kind = 'closedq' if t[0] == 'capqc' else 'openq'
        r = qx.get((kind, int(t[1])))
        if not r or '@q' not in r['nk']: continue
        qn = int(r['nk'].rsplit('@q', 1)[1])
        if kind == 'openq': klist, chain = stvs(t[2], 'stv'), stvs(t[3], 'STV')
        else: klist, chain = stvs(t[4], 'STV'), stvs(t[5], 'STV')
        res[qn] = dict(kernel=klist, chainer=chain, decision=r.get('decision'), kind=kind, nk=r['nk'])
    return res


def native_queries(replay):
    if not replay or not os.path.exists(replay): return None
    return set(int(m.group(1)) for m in re.finditer(r'\(pln-qi(?:-eff)? [^\n]*?@q(\d+) ', open(replay, errors='replace').read()))


P4A_METRIC = 'full-closure interval float64 outward-rounded p4a-iv-1'


def p4a_load_refs(path):
    return {int(k): v for k, v in json.load(open(path)).items()} if path else {}


def p4a_ref(r, src):
    if r is None: return None
    if r.get('empty'): return dict(src=src, empty=True)
    if 'iv' in r: return dict(src=src, iv=[float(x).hex() for x in r['iv']])
    return dict(src=src, tv=[float(x).hex() for x in r['tv']])


def p4a_refs(a, ans, qi):
    """p4a: the oracle (exact full-closure value) and served references, and the chainer's budgeted value as information"""
    if a.get('oracle'):
        o = p4a_ref(p4a_load_refs(a['oracle']).get(qi), 'full-closure oracle (pln_kernel4 --exact, bench/sc1/p4a/p4a_oracle.py)')
        if o: ans['oracle'] = o
    if a.get('served_iv'):
        s = p4a_ref(p4a_load_refs(a['served_iv']).get(qi), 'served output (bench/sc1/p4a/p4a_serve.sh)')
        if s: ans['served'] = s
    if a.get('chainer_info'):
        c = p4a_ref(p4a_load_refs(a['chainer_info']).get(qi), 'chainer at budget 100 (information only, never compared)')
        if c: ans['chainer_b100'] = c


def run_p4a(kernel, dag, mp, eps):
    out = subprocess.run([kernel, dag, mp, '--iv'] + eps.split(), capture_output=True, text=True)
    if out.returncode != 0: raise SystemExit('p4a kernel rc=%d %s' % (out.returncode, out.stderr[-300:]))
    head, ans = None, []
    for line in out.stdout.split('\n'):
        t = line.split()
        if not t: continue
        if t[0] == 'P4A': head = t
        elif t[0] == 'A':
            ans.append(dict(qi=int(t[1]), j=int(t[2]), root=int(t[3]), kind=t[4], k=int(t[5]), tau=t[6], mass=t[7], E_s=t[8], nprune=int(t[9]), nbox=int(t[10]), nodes=[]))
        elif t[0] == 'R': ans[-1]['iv'] = t[5:9]
        elif t[0] == 'N': ans[-1]['nodes'].append(dict(id=int(t[1]), op=t[2], kind=t[3], iota=t[4], box=t[5:9], wxs=t[9], wxc=t[10]))
    return head, ans


def emit_p4a(a, t0, nodes, qs, qorder, lab, qmap, info, prules, pfolds, pscope, rec, subdag, W, R):
    """p4a: an interval certificate (metric p4a-iv-1) from pln_kernel4 --iv; exact nodes carry the kernel's exact witness"""
    eps = a['p4a_eps']
    head, ivs = run_p4a(a['p4a_kernel'], a['dag'], a['map'], eps)
    es, ec = [float.fromhex(x) if x.startswith(('0x', '-0x')) else float(x) for x in eps.split()]
    man = json.load(open(a['manifest'])) if a.get('manifest') and os.path.exists(a['manifest']) else None
    sig = dict(static=man['components'], dyn=man['dyn'], sig=man['sig']) if man else dict(static={}, dyn='', sig='')
    sig['binders'] = [[q, qmap[q][0], qmap[q][1]] for q in sorted(qmap)]
    sig_hash = H(sig)
    byq = {}
    for x in ivs: byq.setdefault(x['qi'], []).append(x)
    answers, nn, emp = [], 0, 0
    for qi in qorder:
        if qi not in qmap: continue
        roots = R.get(qi, [])
        flags = [[r['root'], r['empty']] for r in roots]
        j = 0
        for r, x in zip(roots, byq.get(qi, [])):
            if x['root'] != r['root']: raise SystemExit('p4a: root order differs for q%d' % qi)
            recs = []
            for nd in x['nodes']:
                i = nd['id']; base = rec(i)
                base['p4a_kind'] = nd['kind']; base['iota'] = nd['iota']
                if nd['kind'] == 'B': base['box'] = nd['box']; base['tv'] = None; base['side'] = {}
                elif nd['kind'] == 'P': base['tv'] = None; base['side'] = {}; base['empty'] = False
                elif nd['kind'] == 'E': base['empty'] = True
                recs.append(base)
            nn += len(recs)
            kind = x['kind']
            ans = dict(qi=qi, kb=qmap[qi][0], stmt=qmap[qi][1], root=r['root'], j=j, empty=(kind == 'E'), query_roots=flags, nodes=recs,
                       tv=[r['s'].hex(), r['c'].hex()] if kind == 'X' else None, iv=x.get('iv') if kind != 'E' else None,
                       p4a=dict(kind=kind, k=x['k'], tau=x['tau'], mass=x['mass'], E_s=x['E_s'], C='0x0p+0', rho0=(2.0 ** -48).hex(), nprune=x['nprune'], nbox=x['nbox']),
                       scope=scope_meet([y['scope'] for y in recs] + [y['fold']['scope'] for y in recs if y.get('fold') and 'scope' in y['fold']]),
                       pack_sig=sig_hash, native=True, bound=None)
            p4a_refs(a, ans, qi)
            ans['self'] = H(ans)
            answers.append(ans)
            if kind == 'E': emp += 1
            else: j += 1
    ovr = a.get('override')
    deps = {'kb.dag': sha_file(a['dag']), 'kb.map': sha_file(a['map']), 'registry': sha_file(a['registry']),
            'override': sha_file(ovr), 'tv_formulas.metta': sha_file(a['tvlib'])}
    if a.get('decl'): deps['decl.json'] = sha_file(a['decl'])
    if a.get('manifest'): deps['manifest.json'] = sha_file(a['manifest'])
    decl = json.load(open(a['decl'])) if a.get('decl') and os.path.exists(a['decl']) else {}
    pack = dict(name=a.get('name') or 'pack', signature=sig, sig_hash=sig_hash, contract=decl.get('contract', 'observation:full-closure-interval'),
                weight=decl.get('weight', 'counting'), context=dict(require=decl.get('contract', 'observation:full-closure-interval'), use='closed'),
                scope=pscope, rules=prules, folds=pfolds, metric=P4A_METRIC, eps=dict(s=es.hex(), c=ec.hex()),
                p4a=dict(spec='p4a-iv-1', K=32, ladder='tau = 2^-k, k = 1..60, first k whose answer meets the budget; k = 0: no pruning',
                         semantics='empty-propagate', kernel_head=' '.join(head or [])),
                residual=dict(replay=sha_file(a['replay']) if a.get('replay') else None, served_out=sha_file(a['served_out']) if a.get('served_out') else None),
                deps=deps, tvlib_ref='PeTTaChainer tv_formulas.metta sha256 %s' % deps['tv_formulas.metta'], answers_hash=H([x['self'] for x in answers]))
    cert = dict(cert=CERT_VERSION, pack=pack, answers=answers)
    cert['self'] = H(cert)
    with open(a['out'], 'w') as f: f.write(canon(cert) + '\n')
    return 'P3A_EMIT ok answers=%d nodes=%d empty_roots=%d ms=%.1f metric=p4a-iv-1' % (len(answers), nn, emp, (time.time() - t0) * 1000)


def emit(a):
    t0 = time.time()
    if a.get('entry'):
        a.setdefault('dag', os.path.join(a['entry'], 'kb.dag')); a.setdefault('map', os.path.join(a['entry'], 'kb.map'))
        a.setdefault('manifest', os.path.join(a['entry'], 'manifest.json')); a.setdefault('decl', os.path.join(a['entry'], 'decl.json'))
    nodes, qs, qorder = read_dag(a['dag'])
    lab, qmap = read_map(a['map'])
    rules, freg = read_registry(a['registry'])
    t1 = time.time()
    W, R = run_tcert(a['tcert'], a['dag'], a['map'], every=a.get('tcert_all') == '1', mode=a.get('tcert_mode'))   # p3b: --tcert-all 1 = a witness for every node
    t_tcert = (time.time() - t1) * 1000
    # the KB order of facts is needed only for P9 fold members; scanning the program is the emitter's slowest step
    # (0.99 s of 1.07 s on w4, which has no P9 fold), so it is done only for a pack with an F node
    forder = fact_order(a.get('program')) if any(n['op'] == 'F' for n in nodes.values()) else {}
    # per node: rule, scope (registry), label class
    info = {}
    for i, n in nodes.items():
        cls = lclass(lab.get(i, '')); r = pick_rule(rules, n['op'], cls)
        info[i] = dict(cls=cls, rule_id=rid(r) if r else 'unregistered:%s:%s' % (n['op'], cls), scope=r['scope'] if r else 'unknown',
                       kind=r['kind'] if r else 'unregistered', rcls=r['cls'] if r else '?' + cls)
    agg = {}
    for i in nodes:
        k = (info[i]['rule_id'], nodes[i]['op'], info[i]['rcls'], info[i]['kind'], info[i]['scope'])
        agg[k] = agg.get(k, 0) + 1
    prules = [dict(rule_id=k[0], op=k[1], cls=k[2], kind=k[3], scope=k[4], n=v) for k, v in sorted(agg.items())]
    pfolds = []
    for i in sorted(nodes):
        lb = lab.get(i, '')
        if nodes[i]['op'] == 'F':
            f = freg.get('op:F', {}); pfolds.append(dict(node=i, select='op:F', kind=f.get('kind', 'unregistered'), order=f.get('order', '?'), order_src=f.get('order_src', '?'), scope='closed' if f else 'unknown', children=nodes[i]['ch']))
        if info[i]['cls'] == 'cpu-foldall':
            f = freg.get('class:cpu-foldall', {}); pfolds.append(dict(node=i, select='class:cpu-foldall', kind=f.get('kind', 'unregistered'), order=f.get('order', '?'), order_src=f.get('order_src', '?'), scope='closed' if f else 'unknown'))
        if '(foldall-proof' in lb:
            f = freg.get('label:(foldall-proof', {}); pfolds.append(dict(node=i, select='label:(foldall-proof', kind=f.get('kind', 'unregistered'), order=f.get('order', '?'), order_src=f.get('order_src', '?'), scope='closed' if f else 'unknown', count=lb.count('(foldall-proof')))
    pscope = scope_meet([r['scope'] for r in prules] + [f['scope'] for f in pfolds])
    # node records (shared definitions; each answer embeds its own sub-DAG)
    def rec(i):
        n = nodes[i]; w = W[i]
        r = dict(id=i, op=n['op'], ch=list(n['ch']), p=list(n['p']), tv=[w['s'].hex(), w['c'].hex()], empty=w['empty'],
                 label_class=info[i]['cls'], rule_id=info[i]['rule_id'], scope=info[i]['scope'], side=side_of(n, W, i, a.get('empty_proofs') == 'skip'))
        if n['op'] == 'F':
            f = freg.get('op:F', {}); mem = []
            for c in n['ch']:
                cn = nodes[c]
                if cn['op'] == 'L': kind, leaf = 'fact', c
                else: kind, leaf = 'derived', (cn['ch'][0] if cn['ch'] else None)
                nm = lab.get(leaf, '').split(' ', 1)[0] if leaf is not None else ''
                mem.append(dict(node=c, kind=kind, name=nm, kb_index=forder.get(nm)))
            r['fold'] = dict(kind=f.get('kind', 'unregistered'), order=f.get('order', '?'), order_src=f.get('order_src', '?'), scope='closed' if f else 'unknown', members=mem)
        elif n['op'] in 'ABORX' and len(n['ch']) > 1:
            r['fold'] = dict(order='dag-order', order_src='export')
        return r
    def subdag(root):
        seen, order, st = set(), [], [(root, 0)]
        while st:
            i, k = st.pop()
            if k == 0:
                if i in seen: continue
                seen.add(i); st.append((i, 1))
                for c in reversed(nodes[i]['ch']): st.append((c, 0))
            else: order.append(i)
        return order
    if a.get('p4a_kernel'):
        return emit_p4a(a, t0, nodes, qs, qorder, lab, qmap, info, prules, pfolds, pscope, rec, subdag, W, R)
    cap = capture_values(a.get('capture'), a.get('qprefix'))
    nat = native_queries(a.get('replay'))
    man = json.load(open(a['manifest'])) if a.get('manifest') and os.path.exists(a['manifest']) else None
    if man:
        sig = dict(static=man['components'], dyn=man['dyn'], sig=man['sig'])
    else:
        st = {}
        for kv in (a.get('static') or '').split(','):
            if '=' in kv: k, v = kv.split('=', 1); st[k] = v
        sig = dict(static=st, dyn=st.pop('dyn', ''), sig=st.pop('sig', ''))
    sig['binders'] = [[q, qmap[q][0], qmap[q][1]] for q in sorted(qmap)]
    sig_hash = H(sig)
    answers = []; nn = 0; emp = 0
    for qi in qorder:
        if qi not in qmap: continue
        if a.get('answers') == 'native' and nat is not None and qi not in nat: continue
        roots = R.get(qi, [])
        flags = [[r['root'], r['empty']] for r in roots]
        j = 0
        for r in roots:
            order = subdag(r['root']); recs = [rec(i) for i in order]; nn += len(recs)
            ans = dict(qi=qi, kb=qmap[qi][0], stmt=qmap[qi][1], root=r['root'], j=j, empty=r['empty'], query_roots=flags,
                       nodes=recs, tv=[r['s'].hex(), r['c'].hex()], scope=scope_meet([x['scope'] for x in recs] + [x['fold']['scope'] for x in recs if x.get('fold') and 'scope' in x['fold']]),
                       pack_sig=sig_hash, native=(nat is None or qi in nat), bound=(lab.get(r['root'], '').split(' = ', 1)[1] if ' = ' in lab.get(r['root'], '') else None))
            c = cap.get(qi)
            if c and not r['empty']:
                ans['router'] = dict(kind=c['kind'], decision=c.get('decision'), nk=c['nk'])
                if j < len(c['kernel']):
                    ans['served'] = dict(src='capture kernel list (CeTTa print, shortest round-trip)', tv=[c['kernel'][j][0].hex(), c['kernel'][j][1].hex()])
                if c.get('decision') == 'SERVE' and len(c['chainer']) == len([x for x in roots if not x['empty']]) and j < len(c['chainer']):
                    ans['chainer'] = dict(src='capture chainer answers (the router served this query natively)', tv=[c['chainer'][j][0].hex(), c['chainer'][j][1].hex()])
            if a.get('served_witness') and 'served' not in ans and not r['empty']:
                # p3b: a pack served without a router capture (w1/w3/w4, brag): the in-process kernel's own answer list
                ans['served'] = dict(src='in-process kernel answer list (t_cert, cettapack_pln answers)', tv=[r['s'].hex(), r['c'].hex()])
            if a.get('refs') and qi in a['refs'] and not r['empty']:
                rs = a['refs'][qi]
                if j < len(rs): ans['chainer'] = dict(src=rs[j][2], tv=[float(rs[j][0]).hex(), float(rs[j][1]).hex()])
            p4a_refs(a, ans, qi)
            ans['self'] = H(ans)
            answers.append(ans)
            if r['empty']: emp += 1
            else: j += 1
    ovr = a.get('override')
    deps = {'kb.dag': sha_file(a['dag']), 'kb.map': sha_file(a['map']), 'registry': sha_file(a['registry']),
            'override': sha_file(ovr), 'tv_formulas.metta': sha_file(a['tvlib'])}
    if a.get('decl'): deps['decl.json'] = sha_file(a['decl'])
    if a.get('manifest'): deps['manifest.json'] = sha_file(a['manifest'])
    decl = json.load(open(a['decl'])) if a.get('decl') and os.path.exists(a['decl']) else {}
    pack = dict(name=a.get('name') or os.path.basename(os.path.dirname(a['dag'].rstrip('/'))), signature=sig, sig_hash=sig_hash,
                contract=decl.get('contract', 'ordered-stream'), weight=decl.get('weight', 'counting'),
                context=dict(require=decl.get('contract', 'ordered-stream') if decl.get('contract', '').startswith('observation:full-closure') else 'ordered-stream', use='closed'), scope=pscope, rules=prules, folds=pfolds,
                metric='bit-exact float64', eps=0,
                residual=dict(replay=sha_file(a['replay']) if a.get('replay') else None, served_out=sha_file(a['served_out']) if a.get('served_out') else None),
                deps=deps, tvlib_ref='PeTTaChainer tv_formulas.metta sha256 %s' % deps['tv_formulas.metta'],
                answers_hash=H([x['self'] for x in answers]))
    cert = dict(cert=CERT_VERSION, pack=pack, answers=answers)
    t2 = time.time()
    cert['self'] = H(cert)
    with open(a['out'], 'w') as f: f.write(canon(cert) + '\n')
    if os.environ.get('P3A_PROFILE'):   # phase times (ms) to stderr; answers' self hashes are inside 'build'
        sys.stderr.write('P3A_PROFILE emit tcert_ms=%.2f build_ms=%.2f write_hash_ms=%.2f\n' % (t_tcert, (t2 - t0) * 1000 - t_tcert, (time.time() - t2) * 1000))
    return 'P3A_EMIT ok answers=%d nodes=%d empty_roots=%d ms=%.1f' % (len(answers), nn, emp, (time.time() - t0) * 1000)


def parse_args(argv):
    a = {}; i = 0
    while i < len(argv):
        k = argv[i]
        if not k.startswith('--') or i + 1 >= len(argv): raise SystemExit('bad argument %s' % k)
        a[k[2:].replace('-', '_')] = argv[i + 1]; i += 2
    for k in ('tcert', 'registry', 'tvlib', 'out'):
        if k not in a: raise SystemExit('missing --%s' % k)
    if a.get('refs'):   # p3b: --refs FILE = JSON {qi: [[s, c, src], ...]}, the chainer's values per query, in answer order
        a['refs'] = {int(k): v for k, v in json.load(open(a['refs'])).items()}
    if a.get('served_witness') in ('0', None): a.pop('served_witness', None)
    return a


if __name__ == '__main__':
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    print(emit(parse_args(sys.argv[1:])))
