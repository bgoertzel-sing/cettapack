#!/usr/bin/env python3
"""p2g item 4 (t-2026-12-07-cettapack-sc-p2g-edit-fixes): gen_lazy.py, incremental per form.

usage: gen_lazy_inc.py EXAMPLE DAG MAP PROTO2_OUT OUT_PREFIX      (the arguments of gen_lazy.py)
env:   GENINC_MEMO  memo file (pickle) of the previous version of this program; absent or invalid: full scan, memo written
       GENINC_OFF=1 run gen_lazy.py's own code paths (no memo; for the identity check of this wrapper itself)

Where gen_lazy.py spends its time (cProfile, s1_w4, 39919 forms, 7.4 s): five whole-file passes of its top-level form
splitter tops(src) (4.6 s) and p2d_state's call graph over the program text (strip_comments + tops over 7 MB, 2.4 s). The
per-form output generation itself is about 0.4 s. So the memo is per form at those two places:
  forms   the program's top-level forms (gen_lazy.tops) are kept as byte spans with the previous version's text. A new
          version is compared with it (common prefix, common suffix); forms wholly inside the common prefix are reused,
          the changed middle is re-split from the end of the last reused form, and as soon as the scan reaches, at top
          level, the start of a previous form wholly inside the common suffix, every later previous form is reused
          (shifted). From such a point the scan reads the same characters as before, so the list equals the full
          tops(src) exactly. The five calls share the one list.
  graph   p2d_state._graph(img, program): each definition form's contribution (head, symbols), memoized by the form's
          text; the fixpoint is reused when the definition forms and the image are unchanged. Taken only when it provably
          equals p2d_state's own computation (tops over the comment-stripped program): no form contains ';' and the text
          between forms is whitespace and ';' comments only. Otherwise p2d_state's own _graph runs.
Everything else is gen_lazy.py's own code, executed unchanged (its top-level def tops is renamed by an AST rewrite and the
memoized splitter bound in its place), so the per-form outputs (which depend on the export: proof facts, @qN snapshot keys)
are regenerated from the current export every time. Output files are byte-identical to gen_lazy.py's; p2g_geninc_cmp.py
checks that (the router's P2G_GENINC_CHECK=1, and evidence/p2g-2026-12-07/identity).
One stderr line: GENINC mode=inc|full forms=N reused_prefix=.. reused_suffix=.. rescanned=.. graph=memo|inc|full|none ms=..
"""
import sys, os, ast, re, time, pickle, hashlib
T0 = time.time()
H = os.path.dirname(os.path.abspath(__file__)); LAZY = os.path.normpath(os.path.join(H, '..', 'lazy'))
GL = os.path.join(LAZY, 'gen_lazy.py'); PS = os.path.join(LAZY, 'p2d_state.py')
V = 1
def sha(b): return hashlib.sha256(b).hexdigest()
GL_SRC = open(GL).read()
CODE_KEY = sha((GL_SRC + open(PS).read() + open(os.path.abspath(__file__)).read()).encode())
ex = sys.argv[1]; src = open(ex).read()
OFF = os.environ.get('GENINC_OFF') == '1'
MP = os.environ.get('GENINC_MEMO')
S = dict(mode='full', forms=0, reused_prefix=0, reused_suffix=0, rescanned=0, graph='none')

def scan(s, i, n, sync=None):
    """gen_lazy.tops from position i (top level), as (start, end) spans; stops at a sync position (returns its value)"""
    out = []
    while i < n:
        if sync is not None and i in sync: return out, sync[i]
        if s[i] == ';':
            j = s.find('\n', i); j = n if j < 0 else j; i = j; continue
        if s[i] == '!' or s[i] == '(':
            st = i; k = i + 1 if s[i] == '!' else i; d = 0
            while k < n:
                c = s[k]
                if c == '"':
                    k += 1
                    while k < n and s[k] != '"': k += 2 if s[k] == '\\' else 1
                elif c == '(': d += 1
                elif c == ')':
                    d -= 1
                    if d == 0: break
                k += 1
            out.append((st, k + 1)); i = k + 1; continue
        i += 1
    return out, None

def common_prefix(a, b):
    lo, hi = 0, min(len(a), len(b))
    while lo < hi:   # largest m with a[:m] == b[:m]
        m = (lo + hi + 1) // 2
        if a[:m] == b[:m]: lo = m
        else: hi = m - 1
    return lo
def common_suffix(a, b, cap):
    lo, hi = 0, min(len(a), len(b), cap)
    while lo < hi:
        m = (lo + hi + 1) // 2
        if a[len(a) - m:] == b[len(b) - m:]: lo = m
        else: hi = m - 1
    return lo

M = None
if MP and not OFF and os.path.exists(MP):
    try:
        M = pickle.load(open(MP, 'rb'))
        if M.get('v') != V or M.get('code') != CODE_KEY: M = None
    except Exception: M = None

n = len(src)
if M is not None:
    old, osp = M['text'], M['spans']; no = len(old)
    p = common_prefix(old, src); sfx = common_suffix(old, src, min(no, n) - p)
    kp = 0
    while kp < len(osp) and osp[kp][1] <= p: kp += 1
    a = osp[kp - 1][1] if kp else 0
    sh = n - no; sync = {}
    for j in range(kp, len(osp)):
        if osp[j][0] >= no - sfx and osp[j][0] + sh >= a: sync[osp[j][0] + sh] = j
    mid, js = scan(src, a, n, sync)
    tail = [(x + sh, y + sh) for x, y in osp[js:]] if js is not None else []
    spans = list(osp[:kp]) + mid + tail
    S.update(mode='inc', reused_prefix=kp, reused_suffix=len(tail), rescanned=len(mid))
else:
    spans, _ = scan(src, 0, n)
    S.update(rescanned=len(spans))
FORMS = [src[x:y] for x, y in spans]; S['forms'] = len(FORMS)
_tops_full_ref = [None]
def inc_tops(s):
    if s is src or (len(s) == n and s == src): return list(FORMS)
    return _tops_full_ref[0](s)

# ---- p2d_state call graph, per definition form ----
sys.path.insert(0, LAZY)
import p2d_state
_orig_graph = p2d_state._graph
GR = {}
GAP = re.compile(r'(?:\s|;[^\n]*)*')
def provable():
    for f in FORMS:
        if ';' in f: return False
    prev = 0
    for x, y in spans + [(n, n)]:
        m = GAP.match(src, prev, x)
        if m is None or m.end() != x: return False
        prev = y
    return True
def inc_graph(img, program_text=''):
    if OFF or not (program_text is src or (len(program_text) == n and program_text == src)): return _orig_graph(img, program_text)
    key = (img, program_text)
    if key in p2d_state._CACHE: return p2d_state._CACHE[key]
    if not provable(): S['graph'] = 'full'; return _orig_graph(img, program_text)
    fl = p2d_state.files(img)
    isig = sha(repr([(f, os.stat(f).st_mtime_ns, os.stat(f).st_size) for f in fl]).encode())
    defs = [f for f in FORMS if f.startswith('(=')]
    dkey = sha((isig + '\0' + '\0'.join(defs)).encode())
    fs = M.get('formsyms', {}) if M is not None else {}
    for f in defs:
        k = sha(f.encode())
        if k not in GR: GR[k] = fs.get(k) or (p2d_state.head_of(f), p2d_state.symbols(f[2:]))
    if M is not None and M.get('graph_key') == dkey and 'graph' in M:
        body, touch = M['graph']; S['graph'] = 'memo'
    else:
        body = {h: set(t) for h, t in p2d_state._img_body(img).items()}
        for f in defs:
            hs = GR[sha(f.encode())]
            if hs[0]: body.setdefault(hs[0], set()).update(hs[1])
        touch = {h for h, toks in body.items() if any(t.startswith('&') or t in p2d_state.PRIMS for t in toks)}
        ch = True
        while ch:
            ch = False
            for h, toks in body.items():
                if h not in touch and any(t in touch for t in toks if t != h):
                    touch.add(h); ch = True
        S['graph'] = 'inc'
    G_OUT['key'] = dkey; G_OUT['val'] = (body, touch)
    p2d_state._CACHE[key] = (body, touch)
    return body, touch
G_OUT = {}
p2d_state._graph = inc_graph

# ---- run gen_lazy.py's own code with the memoized splitter ----
tree = ast.parse(GL_SRC, GL)
for i, node in enumerate(tree.body):
    if isinstance(node, ast.FunctionDef) and node.name == 'tops':
        node.name = '_tops_full'
        tree.body.insert(i + 1, ast.parse('tops = _GENINC_BIND(_tops_full)').body[0]); break
else: raise SystemExit('gen_lazy_inc: gen_lazy.py has no top-level def tops')
ast.fix_missing_locations(tree)
def _bind(full):
    _tops_full_ref[0] = full
    return full if OFF else inc_tops
g = {'__name__': '__main__', '__file__': GL, '__builtins__': __builtins__, '_GENINC_BIND': _bind}
sys.argv = [GL] + sys.argv[1:]
exec(compile(tree, GL, 'exec'), g)

# ---- memo for the next version ----
if MP and not OFF:
    m = {'v': V, 'code': CODE_KEY, 'text': src, 'spans': spans}
    if G_OUT: m['graph_key'] = G_OUT['key']; m['graph'] = G_OUT['val']; m['formsyms'] = GR
    try:
        tmp = MP + '.%d' % os.getpid(); pickle.dump(m, open(tmp, 'wb'), protocol=pickle.HIGHEST_PROTOCOL); os.replace(tmp, MP)
    except Exception as e: print('GENINC memo write failed: %s' % e, file=sys.stderr)
print('GENINC ' + ' '.join('%s=%s' % kv for kv in S.items()) + ' ms=%d' % round((time.time() - T0) * 1000), file=sys.stderr)
