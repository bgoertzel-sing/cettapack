#!/usr/bin/env python3
"""sc-fe fe_base.py: fast edit check, base side (offline, once per routed base): the coverage signature of a base program.
usage: fe_base.py PROGRAM OUTDIR --img IMG --capture BASE_CAPTURE_OUT --entry BASE_CACHE_ENTRY [--memo MEMODIR] [--routed 0|1]
writes OUTDIR/fesig.txt (query relevance, for the rebuild) and with --memo, fills fe_rebuild's b1 memo (MEMO/memo.pack) from the base's 1a capture.
fesig.txt lines:
  FESIG1 | img IMGID | routed 0/1 | spec 0/1 REASON | pre PREID | entry DIR | prog PATH
  D path size mtime_ns      every file the base result depends on outside the program: the program's import closure
                            (user files and image files), every .metta of the image dir and lib/, the cetta binary.
                            fe_check hashes them (deps.txt); any difference = not covered (a dependency changed).
  F sha256 kind             one per top-level form of the program, in order (kind c=compileadd q=query d=other)
  Q index pos kb br n f1..fn  per query: base-coordinate position (-1 = test/collapse query: reads the whole KB),
                            KB, br=1 if base rates feed it, R(q) = functor-level backward relevance closure
  KB kb                     KBs that have compileadds in the base
C1 (design review): a specializing predicate is looked for in the program AND in every file it imports, transitively,
including the chainer image's own files and the logic config: any executed top-level form or bare top-level atom that
mentions specializing-predicate, or an executed add-atom into &logic_config, sets spec 1 (never covered). An import
that cannot be resolved also sets spec 1."""
import sys, os, re, hashlib, argparse
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'sc-inc')); sys.path.insert(0, os.path.join(H, '..', 'sc1'))
from edits import spans
import sigcache as sc
from relevance import prem_heads, head, closure, rules_of
def sha(b): return hashlib.sha256(b).hexdigest()
def kind_txt(t):
    s = t.lstrip('!')
    if t.startswith('!(compileadd '): return 'c'
    f = sc.parse(sc.tok(s)); f = f[0] if f else []
    return 'q' if isinstance(f, list) and sc.is_query(f) else 'd'
def stat(p):
    st = os.stat(p); return '%s %d %d' % (p, st.st_size, st.st_mtime_ns)
def inimg(p, img):
    """True for the chainer image's own files; the image's examples/, tests/, benchmarks/ are user programs, not image"""
    r = os.path.relpath(os.path.abspath(p), os.path.abspath(img))
    return not r.startswith('..') and r.split(os.sep)[0] not in ('examples', 'tests', 'benchmarks')
def resolve(arg, base_dir, img):
    if isinstance(arg, list):
        if len(arg) == 2 and arg[0] == 'library':
            p = os.path.join(img, 'lib', arg[1] + '.metta'); return p if os.path.exists(p) else None
        return None
    for c in (arg, arg + '.metta'):
        p = c if os.path.isabs(c) else os.path.join(base_dir, c)
        if os.path.isfile(p): return os.path.abspath(p)
    return None
def scan(path, img, seen, why, rundir=None):
    """import closure of path; appends reasons for spec 1 to why"""
    if path in seen: return
    seen.add(path); t = open(path, errors='replace').read()
    for a, b in spans(t):
        ft = t[a:b]; ex = ft.startswith('!')
        if 'specializing-predicate' in ft:
            f = sc.parse(sc.tok(ft.lstrip('!')))[0]
            if not inimg(path, img) or ex or (isinstance(f, list) and f[:1] == ['specializing-predicate']):
                why.append('%s: %s' % (os.path.basename(path), ft[:60].replace('\n', ' ')))
        if ex and re.search(r'add-atom\s+&logic_config', ft): why.append('%s: logic_config mutation' % os.path.basename(path))
        if ex and ('import!' in ft or 'import_prolog' in ft):
            f = sc.parse(sc.tok(ft.lstrip('!')))[0]
            if isinstance(f, list) and f[:1] == ['import!'] and len(f) == 3:
                p = resolve(f[2], rundir or os.path.dirname(path), img)
                if p is None and inimg(path, img): continue   # image-internal non-metta module (python/prolog): fixed by image id + cetta binary
                if p is None: why.append('%s: unresolved import %s' % (os.path.basename(path), sc.S(f[2]))); continue
                scan(p, img, seen, why)
            elif inimg(path, img):
                pass   # the image's own loader forms (prolog helpers, computed paths): main() scans every image .metta and .pl
                pass   # prolog helpers loaded by the image itself: every .pl of the image is scanned in main(); runtime ones are fixed by the cetta binary (a D entry)
            else: why.append('%s: import form not understood: %s' % (os.path.basename(path), ft[:60].replace('\n', ' ')))
def or_fold_functors(cap, fs):
    """(KB, functor) pairs that feed an OrFormula FoldAllCompiled in a base capture (sc-fe-v3 Do 1)."""
    out = set(); i = 0
    while True:
        i = cap.find('FoldAllCompiled (', i)
        if i < 0: return out
        j = k = i + len('FoldAllCompiled '); dep = 0
        while k < len(cap):
            dep += {'(': 1, ')': -1}.get(cap[k], 0); k += 1
            if dep == 0: break
        i = k
        try: x = sc.parse(sc.tok(cap[j:k]))[0]
        except Exception: out.add(('*', '*')); continue   # not understood: refuse every TV edit
        if not (isinstance(x, list) and len(x) > 4 and 'OrFormula' in x[2:]): continue   # (KB PAT [VARS] extract-tv INIT OrFormula ..)
        kb = x[0][0] if isinstance(x[0], list) else x[0]
        R = set(prem_heads(x[1])); ch = True
        while ch:   # backwards: a rule whose conclusion feeds R makes its premises feed R
            ch = False
            for r in rules_of(fs, kb):
                imp = r[2]; con = imp[2]; con = con[2] if isinstance(con, list) and con[0] == 'Exists' else con
                if head(con) in R:   # a rule concluding a pattern functor makes witnesses; an ExistentialClaim does not
                    n = prem_heads(imp[1]) - R
                    if n: R |= n; ch = True
        out |= {(kb, f) for f in R if f}
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('prog'); ap.add_argument('out'); ap.add_argument('--img', required=True)
    ap.add_argument('--capture'); ap.add_argument('--entry', default=''); ap.add_argument('--memo', default=None); ap.add_argument('--routed', default='1'); ap.add_argument('--rundir', default=None); ap.add_argument('--fe-check', default=os.path.join(H, '..', '..', '..', 'tmp', 'fe', 'fe_check'))
    a = ap.parse_args(); prog = os.path.abspath(a.prog); os.makedirs(a.out, exist_ok=True)
    t = open(prog).read(); sp = spans(t); ft = [t[x:y] for x, y in sp]
    fs = [sc.parse(sc.tok(f.lstrip('!')))[0] for f in ft]
    kinds = [kind_txt(f) for f in ft]
    imgid = sc.dirh(a.img)
    why = []; seen = set(); scan(prog, a.img, seen, why, a.rundir or os.path.join(a.img, 'examples'))
    for r, _, ns in os.walk(a.img):
        if os.path.relpath(r, a.img).split(os.sep)[0] in ('examples', 'tests', 'benchmarks'): continue
        for n in ns:
            if n.endswith('.metta') and r in (a.img, os.path.join(a.img, 'lib')): scan(os.path.abspath(os.path.join(r, n)), a.img, set(seen), why)
            if n.endswith('.pl') and 'specializing' in open(os.path.join(r, n), errors='replace').read(): why.append('image prolog %s mentions specializing' % n)
    pre = [f for f, k in zip(ft, kinds) if k == 'd']; preid = sha('\n'.join(pre).encode())
    deps = sorted(seen - {prog}) + sorted(os.path.join(r, f) for r, _, ns in os.walk(a.img) for f in ns
            if f.endswith('.metta') and (r == a.img or os.path.relpath(r, a.img).split(os.sep)[0] == 'lib'))
    L = ['FESIG1', 'img %s' % imgid, 'routed %s' % a.routed, 'spec %d %s' % (1 if why else 0, (why[0] if why else '-').replace('\n', ' ')),
         'pre %s' % preid, 'entry %s' % (a.entry or '-'), 'prog %s' % prog]
    L += ['D ' + stat(p) for p in dict.fromkeys(deps)]
    L += ['F %s %s' % (sha(f.encode()), k) for f, k in zip(ft, kinds)]
    kbs = sorted({f[1] for f, k in zip(fs, kinds) if k == 'c'})
    qi = 0
    for p, (f, k) in enumerate(zip(fs, kinds)):
        if k != 'q': continue
        q = f
        while q[0] != 'query': q = q[1]
        kb, pat = q[2], q[3][2]
        hs = prem_heads(pat) if head(pat) != 'Implication' else prem_heads(pat[1]) | prem_heads(pat[2])
        R = closure(hs, rules_of(fs, kb))
        br = any(x[0] in ('set-base-rate', 'set-concept-prior-confidence') and len(x) > 1 and x[1] == kb for x in fs) or 'Inheritance' in R
        R = sorted(str(x) for x in R if x is not None)
        L.append('Q %d %d %s %d %d %s' % (qi, p if f[0] == 'query' else -1, kb, int(br), len(R), ' '.join(R))); qi += 1
    L += ['KB %s' % k for k in kbs]
    open(os.path.join(a.out, 'fesig.txt'), 'w').write('\n'.join(L) + '\n')
    # files read by fe_check: flags.txt ('ok 1' = may be covered, else 'ok <reason>') and deps.txt (sha256 size mtime_ns path)
    fl = 'ok 1' if (a.routed == '1' and not why) else 'ok 0 ' + ('not_routed' if a.routed != '1' else 'spec:' + why[0].replace(' ', '_')[:200])
    # review-1 F1: 'merge 0' only if the base 1a capture is known and has no merge/revision (confidence-ordered merge
    # in PeTTaChainer); fe_check then lets a TV-only edit stay covered. Unknown capture = 'merge ?' = treated as merge.
    mg = '?'
    if a.capture and os.path.exists(a.capture):
        mg = '1' if b'merge/revision' in open(a.capture, 'rb').read() else '0'
    # sc-fe-v3 Do 1 (P2F result s2, existential_residual e1/e4): the chainer folds an OrFormula FoldAll over the
    # witnesses of a disjunction in TV order, so a TV change on a witness fact can reorder the disjunction proof term
    # and the float fold. 'orfold KB F' names every functor that can feed such a fold (pattern heads, closed backwards
    # over the KB's rules by conclusion head); fe_check refuses a TV edit on these (tv_in_or_fold). Unknown capture = 'orfold ?'.
    orf = or_fold_functors(open(a.capture, 'rb').read().decode('utf-8', 'replace'), fs) if a.capture and os.path.exists(a.capture) else None
    fl2 = (''.join('orfold %s %s\n' % kf for kf in sorted(orf)) or 'orfold -\n') if orf is not None else 'orfold ?\n'   # '-' = none
    # sc-fe-v3 Do 1: 'ctxids 1' if the base answers carry (ctx ..) ids (numbered by the chainer in run order across
    # queries); fe_check then refuses an added query (query_add_ctx_ids). Unknown capture = 'ctxids ?'.
    cx = ('1' if b'(ctx ' in open(a.capture, 'rb').read() else '0') if a.capture and os.path.exists(a.capture) else '?'
    open(os.path.join(a.out, 'flags.txt'), 'w').write(fl + '\nmerge ' + mg + '\n' + fl2 + 'ctxids ' + cx + '\n')
    open(os.path.join(a.out, 'deps.txt'), 'w').write(''.join('%s %d %d %s\n' % (sha(open(p, 'rb').read()), os.stat(p).st_size, os.stat(p).st_mtime_ns, p) for p in dict.fromkeys(deps)))
    import subprocess; subprocess.run([a.fe_check, 'record', prog, a.out], check=True, stdout=subprocess.DEVNULL)
    n = 0
    if a.capture and a.memo:   # sc-fe-followups (review finding 7): seed the memo fe_rebuild reads (MEMO/memo.pack, its own
        import fe_rebuild as rb    # image id and key), not the old sharded per-key layout that nothing read
        rb.IMG = a.img; n = rb.seed(a.memo, rb.imgid(), prog, a.capture)
    print('fesig %s forms=%d queries=%d kbs=%d deps=%d spec=%d memo_put=%d%s' % (os.path.basename(prog), len(ft), qi, len(kbs), len(deps), 1 if why else 0, n, (' why=' + why[0]) if why else ''))
if __name__ == '__main__': main()
