#!/usr/bin/env python3
"""p2d (t-2026-12-06-cettapack-sc-p2d-cold-side-effects): static analysis of the PeTTaChainer image for the side-effect
aware router. Both results are derived from the chainer sources in the image directory, never from a test outcome.

1. state_model(IMG): the chainer's cross-query state, i.e. what a query can leave behind for a later query or statement.
   - spaces: every literal &space token in the image's top-level .metta files (except &self, whose program atoms the
     chainer never writes), plus the symbol-named KB index spaces written through kb-add-atom / remove-atom (rules, ...);
   - counters: every key given to change-state! or next-search-id.
   Minus the per-query scratch state: chainer-run-many clears a fixed list of spaces (foreach-flat remove-all-atoms (...))
   and resets a fixed list of counters (change-state! $key 0 over (...)) at the start of every chainer run, and assigns
   bwd_root_count before the search reads it. That state cannot carry anything from one query to the next.
   id_counters: next-search-id keys plus ctxid/particleid (fresh-name generators).
2. touches_state(text, IMG, program_text): the first token of a directive (routed queries removed) that can read or write
   chainer state: a &space, a state primitive (match, get-atoms, add-atom, get-state, callPredicate, ...), or a function
   defined in the image or the program whose definition touches state, transitively over the call graph (fixpoint).
   gen_lazy.py ingests the deferred compileadds before such a directive.
usage: p2d_state.py IMG [PROGRAM]   -> prints the model as JSON (for the design doc)
"""
import os, re, sys, json, glob, hashlib
TOK = re.compile(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+')
PRIMS = {'match', 'get-atoms', 'add-atom', 'remove-atom', 'get-state', 'change-state!', 'callPredicate', 'import!',
         'bind!', 'new-space', 'add-atoms', 'remove-all-atoms', 'add-space-atom!', 'assert-space-atom-ref', 'compileadd',
         'unify', 'new-state', 'get-type', 'get-metatype', 'transfer!', 'pragma!', 'register-module!'}
# unify is listed because (unify &space pattern ...) can read a space; get-type/get-metatype read the type space
KB_INDEX = ('rules', 'prem_index', 'rule_expected', 'ccls_index', 'rule_name_index')

def files(img):
    return sorted(glob.glob(os.path.join(img, '*.metta')) + glob.glob(os.path.join(img, 'lib', '*.metta')))

def tops(s):
    out = []; i = 0; n = len(s)
    while i < n:
        c = s[i]
        if c == ';':
            j = s.find('\n', i); i = n if j < 0 else j; continue
        if c == '!' or c == '(':
            st = i; k = i + 1 if c == '!' else i; d = 0
            while k < n:
                ch = s[k]
                if ch == '"':
                    k += 1
                    while k < n and s[k] != '"': k += 2 if s[k] == '\\' else 1
                elif ch == '(': d += 1
                elif ch == ')':
                    d -= 1
                    if d == 0: break
                k += 1
            out.append(s[st:k + 1]); i = k + 1; continue
        i += 1
    return out

def strip_comments(s):
    o = []; i = 0; n = len(s)
    while i < n:
        c = s[i]
        if c == '"':
            j = i + 1
            while j < n and s[j] != '"': j += 2 if s[j] == '\\' else 1
            o.append(s[i:j + 1]); i = j + 1; continue
        if c == ';':
            j = s.find('\n', i); i = n if j < 0 else j; continue
        o.append(c); i += 1
    return ''.join(o)

def symbols(text):
    return [t for t in TOK.findall(text) if t not in '()' and not t.startswith('"') and not t.startswith('$')]

def head_of(form):
    m = re.match(r'\(=\s*\(\s*([^\s()"]+)', form)
    if m: return m.group(1)
    m = re.match(r'\(=\s*([^\s()"]+)', form)
    return m.group(1) if m else None

_CACHE = {}
def _img_body(img):
    # parsing the image (~650 KB of MeTTa) is the slow part; the per-image call graph is cached next to the image, keyed by
    # every source file's path, size and mtime (P2D_STATE_CACHE overrides the location)
    fl = files(img)
    sig = hashlib.sha256(repr([(f, os.stat(f).st_mtime_ns, os.stat(f).st_size) for f in fl]).encode()).hexdigest()
    cp = os.environ.get('P2D_STATE_CACHE') or os.path.join(img, '.p2d_state_cache.json')
    try:
        d = json.load(open(cp))
        if d.get('sig') == sig: return {h: set(t) for h, t in d['body'].items()}
    except Exception: pass
    body = {}
    for f in fl:
        for x in tops(strip_comments(open(f, errors='replace').read())):
            if x.startswith('(='):
                h = head_of(x)
                if h: body.setdefault(h, set()).update(symbols(x[2:]))
    try:
        tmp = cp + '.%d' % os.getpid(); json.dump({'sig': sig, 'body': {h: sorted(t) for h, t in body.items()}}, open(tmp, 'w')); os.replace(tmp, cp)
    except Exception: pass
    return body
def _graph(img, program_text=''):
    key = (img, program_text)
    if key in _CACHE: return _CACHE[key]
    body = {h: set(t) for h, t in _img_body(img).items()}
    for x in tops(strip_comments(program_text)):
        if x.startswith('(='):
            h = head_of(x)
            if h: body.setdefault(h, set()).update(symbols(x[2:]))
    touch = {h for h, toks in body.items() if any(t.startswith('&') or t in PRIMS for t in toks)}
    ch = True
    while ch:
        ch = False
        for h, toks in body.items():
            if h not in touch and any(t in touch for t in toks if t != h):
                touch.add(h); ch = True
    _CACHE[key] = (body, touch)
    return body, touch

def touches_state(text, img, program_text=''):
    body, touch = _graph(img, program_text)
    for t in symbols(strip_comments(text)):
        if t.startswith('&') or t in PRIMS or t in touch: return t
    return None

def state_model(img):
    fl = files(img)
    sig = hashlib.sha256(repr([(f, os.stat(f).st_mtime_ns, os.stat(f).st_size) for f in fl]).encode()).hexdigest()
    cp = (os.environ.get('P2D_STATE_CACHE') or os.path.join(img, '.p2d_state_cache.json')) + '.model'
    try:
        d = json.load(open(cp))
        if d.get('sig') == sig: return d['model']
    except Exception: pass
    m = _state_model(img)
    try:
        tmp = cp + '.%d' % os.getpid(); json.dump({'sig': sig, 'model': m}, open(tmp, 'w')); os.replace(tmp, cp)
    except Exception: pass
    return m

def _state_model(img):
    src = '\n'.join(strip_comments(open(f, errors='replace').read()) for f in sorted(glob.glob(os.path.join(img, '*.metta'))))
    spaces = sorted(set(re.findall(r'&[A-Za-z_][A-Za-z0-9_]*', src)) - {'&self'})
    for s in KB_INDEX:
        if re.search(r'(kb-add-atom \$backend|remove-atom) ' + s + r'\b', src): spaces.append(s)
    m = re.search(r'foreach-flat\s+remove-all-atoms\s*\(([^()]*)\)', src)
    scratch_sp = m.group(1).split() if m else []
    m = re.search(r'change-state!\s+\$key\s+0\)\)\s*\(([^()]*)\)', src)
    scratch_ct = m.group(1).split() if m else []
    if re.search(r'\(\$_root-count\s*\(change-state! bwd_root_count', src): scratch_ct.append('bwd_root_count')
    idc = set(re.findall(r'next-search-id\s+([A-Za-z_][A-Za-z0-9_]*)', src)) | {k for k in ('ctxid', 'particleid') if re.search(r'change-state! ' + k + r'\b', src)}
    cts = sorted((set(re.findall(r'change-state!\s+([A-Za-z_][A-Za-z0-9_]*)', src)) | idc) - set(scratch_ct))
    return {'spaces': [s for s in spaces if s not in scratch_sp], 'scratch_spaces': scratch_sp,
            'counters': cts, 'id_counters': sorted(c for c in idc if c not in scratch_ct), 'scratch_counters': scratch_ct}

def capw_metta(img):
    """pln-wsnap: the cross-query state as a list of (KIND NAME VALUE), VALUE = variant_sha1 of a space's atoms or a
    counter's value; pln-capw prints (capw RQ space NAME - CONTENT-AFTER) or (capw RQ counter NAME BEFORE AFTER) for each
    item that changed, then (capw-end RQ), and returns the query's answer list unchanged."""
    M = state_model(img)
    items = [('space', s) for s in M['spaces']] + [('counter', c) for c in M['counters']]
    # Each space is snapshotted as SWI-Prolog's variant_sha1 of its atom list (variant-invariant: variable names do not
    # matter), not as the list itself: holding a full copy of a large space (&kb, 3957 facts in s0_w3_benchgen) across the
    # query made that capture take 96 s instead of 58 s. A changed space is printed with its content after the query.
    return '\n'.join([
        ';; p2d writer detection, generated by bench/sc1/lazy/p2d_state.py from the chainer image (docs/p2d-cold-side-effects.md)',
        '(= (pln-wval space $x) (let $l (collapse (get-atoms $x)) (let $r (callPredicate (Predicate (variant_sha1 $l $H))) $H)))',
        '(= (pln-wval counter $k) (let $l (collapse (catch (get-state $k))) (if (== $l ()) unset (if-error-number (car-atom $l) unset))))',
        '(= (pln-wsnap-l $L) (if (== $L ()) () (let ($k $x) (car-atom $L) (let $v (pln-wval $k $x) (cons-atom ($k $x $v) (pln-wsnap-l (cdr-atom $L)))))))',
        '(= (pln-wsnap) (pln-wsnap-l (%s)))' % ' '.join('(%s %s)' % kx for kx in items),
        '(= (pln-wcmp $rq $L0 $L1)',
        '   (if (== $L0 ()) done',
        '       (let ($k $n $a) (car-atom $L0) (let ($k2 $n2 $b) (car-atom $L1)',
        '           (let $_ (if (== $a $b) done (if (== $k space) (let $c (collapse (get-atoms $n)) (println! (capw $rq space $n - $c))) (println! (capw $rq $k $n $a $b))))',
        '             (pln-wcmp $rq (cdr-atom $L0) (cdr-atom $L1)))))))',
        '(= (pln-capw $rq $w0 $r) (let $_ (pln-wcmp $rq $w0 (pln-wsnap)) (let $_2 (println! (capw-end $rq)) $r)))',
    ])

if __name__ == '__main__':
    img = sys.argv[1]; prog = open(sys.argv[2]).read() if len(sys.argv) > 2 else ''
    body, touch = _graph(img, prog)
    print(json.dumps({'model': state_model(img), 'n_defined': len(body), 'n_touch': len(touch)}, indent=1))
