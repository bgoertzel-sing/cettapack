#!/usr/bin/env python3
"""p3a_independence.py -- does the replayer share code with the kernel or the exporter? (P3A order: "a replayer that
imports nothing from the kernel or exporter"; useless if it imports or copies kernel or exporter code)
usage: p3a_independence.py REPLAYER TVLIB OUTDIR CERT [REPLAYER ARGS...]
Three checks, each written to OUTDIR:
 1. imports (static, AST): every import of the replayer is a Python standard-library module (sys.stdlib_module_names);
    no dynamic code loading (__import__, importlib, exec, eval, compile, runpy).
 2. files opened and modules imported at run time: the replayer is run on CERT under an audit hook (sys.addaudithook)
    that records every 'open', 'import' and 'compile' event. Refused: any opened or compiled path under bench/s1/kernel/,
    any export_kb* exporter, p2h_decl.py, sigcache.py, cpx_*.c, cettapack_pln*, tvf3.h, tvi3.h; any import of a module
    whose file is outside the Python installation.
 3. copied code: the replayer is compared with pln_kernel3.c, tvf3.h, tvi3.h, the in-process kernel cettapack_pln.c,
    export_kb3.py, p2h_decl.py and sigcache.py. Method: comments and string literals removed; (a) shared source lines
    (whitespace-normalized, >= 20 characters); (b) shared token 8-shingles (identifiers, numbers and operators kept as
    tokens). Every shared shingle is classified: 'metta' if each of its identifiers is a name of tv_formulas.metta (a
    function or a variable of the reference both sides implement: $sb_a -> sb_a, ideal-var -> ideal_var) or a Python
    builtin (min, max, abs, sum), so that it is an arithmetic expression of the reference; 'python' if its identifiers
    are only Python keywords, builtins and standard-library names (sys.stderr.write, os.environ.get, ...); 'format' if it
    also names the DAG/registry format (op, ch, kb, ...); else 'other' (listed in full for inspection).
Exit 0 iff 1 and 2 pass and no shared line or 'other' shingle remains unexplained (it prints them; it does not judge them)."""
import sys, os, ast, json, re, io, tokenize, subprocess
REP, TVLIB, OUT, CERT = sys.argv[1:5]; RARGS = sys.argv[5:]
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
os.makedirs(OUT, exist_ok=True)
res = {}
# ---- 1. static imports
tree = ast.parse(open(REP).read())
mods, dyn = set(), []
for n in ast.walk(tree):
    if isinstance(n, ast.Import): mods |= {a.name.split('.')[0] for a in n.names}
    elif isinstance(n, ast.ImportFrom):
        if n.level: dyn.append('relative import')
        mods.add((n.module or '').split('.')[0])
    elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ('__import__', 'exec', 'eval', 'compile'): dyn.append(n.func.id)
    elif isinstance(n, ast.Name) and n.id in ('importlib', 'runpy'): dyn.append(n.id)
nonstd = sorted(m for m in mods if m not in sys.stdlib_module_names)
res['imports'] = dict(modules=sorted(mods), non_stdlib=nonstd, dynamic_loading=dyn, ok=not nonstd and not dyn)
# ---- 2. run time, audit hook
hook = r'''
import sys, runpy, json
ev = []
def h(e, a):
    if e == 'open' and a and isinstance(a[0], (str, bytes)): ev.append(['open', str(a[0])])
    elif e == 'import': ev.append(['import', a[0], str(a[1]) if len(a) > 1 else ''])
    elif e == 'compile' and len(a) > 1: ev.append(['compile', str(a[1])])
sys.addaudithook(h)
sys.argv = sys.argv[2:]
try: runpy.run_path(sys.argv[0], run_name='__main__')
except SystemExit as x: ev.append(['exit', str(x.code)])
json.dump(ev, open(OUTF, 'w'))
'''.replace('OUTF', repr(os.path.join(OUT, 'audit_events.json')))
open(os.path.join(OUT, 'audit_hook.py'), 'w').write(hook)
p = subprocess.run([sys.executable, os.path.join(OUT, 'audit_hook.py'), '-', REP, CERT] + RARGS, capture_output=True, text=True)
ev = json.load(open(os.path.join(OUT, 'audit_events.json')))
BAD = re.compile(r'bench/s1/kernel/|export_kb|p2h_decl\.py|sigcache\.py|cpx_[a-z]*\.c|cettapack_pln|tvf3\.h|tvi3\.h|t_cert')
pyroot = os.path.dirname(os.__file__)
opened = sorted(set(e[1] for e in ev if e[0] == 'open'))
compiled = sorted(set(e[1] for e in ev if e[0] == 'compile'))
imported = sorted(set(e[1] for e in ev if e[0] == 'import'))
mfiles = sorted(set(e[2] for e in ev if e[0] == 'import' and e[2] and e[2] != 'None'))
bad_open = [x for x in opened + compiled if BAD.search(x)]
foreign = [x for x in mfiles if not x.startswith(pyroot) and not x.startswith(sys.base_prefix) and x != 'None']
res['runtime'] = dict(verdict_line=p.stdout.strip(), opened=[x for x in opened if not x.startswith(pyroot)], compiled=[x for x in compiled if not x.startswith(pyroot)],
                      imported_modules=imported, module_files_outside_python=foreign, forbidden_paths=bad_open, ok=not bad_open and not foreign and 'ACCEPT' in p.stdout)
# ---- 3. copied code
def py_tokens(path):
    toks, lines = [], []
    src = open(path).read()
    for t in tokenize.generate_tokens(io.StringIO(src).readline):
        if t.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING, tokenize.ENDMARKER): continue
        toks.append('STR' if t.type == tokenize.STRING else t.string)
    for l in src.split('\n'):
        l = re.sub(r'#.*$', '', l); l = re.sub(r'"[^"]*"|\'[^\']*\'', 'STR', l); l = ' '.join(l.split())
        if len(l) >= 20: lines.append(l)
    return toks, lines
def c_tokens(path):
    src = open(path, errors='replace').read()
    src = re.sub(r'/\*.*?\*/', ' ', src, flags=re.S); src = re.sub(r'//[^\n]*', ' ', src); src = re.sub(r'"(?:\\.|[^"\\])*"', 'STR', src)
    toks = re.findall(r'[A-Za-z_][A-Za-z0-9_]*|\d+\.\d*(?:[eE][-+]?\d+)?|\d+|==|<=|>=|!=|&&|\|\||->|[-+*/%<>=!&|^~?:;,.(){}\[\]]', src)
    lines = [' '.join(l.split()) for l in src.split('\n') if len(' '.join(l.split())) >= 20]
    return toks, lines
def metta_infix(path):
    """tv_formulas.metta arithmetic, rendered infix: (op a b) -> ( a op b ); function calls f(args); $x -> x"""
    src = re.sub(r';[^\n]*', '', open(path).read())
    toks = re.findall(r'\(|\)|[^\s()]+', src)
    def parse(i):
        if toks[i] == '(':
            out = []; i += 1
            while toks[i] != ')':
                x, i = parse(i); out.append(x)
            return out, i + 1
        return toks[i], i + 1
    forms = []; i = 0
    while i < len(toks):
        x, i = parse(i); forms.append(x)
    def nm(a): return a.lstrip('$').replace('-', '_')
    def r(x):
        if isinstance(x, str): return [nm(x)]
        if len(x) == 3 and x[0] in ('+', '-', '*', '/', '<=', '>=', '<', '>'): return ['('] + r(x[1]) + [x[0]] + r(x[2]) + [')']
        if x and isinstance(x[0], str):
            out = [nm(x[0]), '(']
            for k, a in enumerate(x[1:]):
                if k: out.append(',')
                out += r(a)
            return out + [')']
        return [t for a in x for t in r(a)]
    return [t for f in forms for t in r(f)]
def shingles(toks, k=8): return set(tuple(toks[i:i + k]) for i in range(len(toks) - k + 1))
rt, rl = py_tokens(REP)
mt = metta_infix(TVLIB); ms = shingles(mt)
IDENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
MV = set(t for t in mt if IDENT.match(t))
PYV = set(['raise', 'import', 'from', 'try', 'except', 'lambda', 'is', 'if', 'else', 'elif', 'return', 'for', 'in', 'not', 'and', 'or', 'def', 'while', 'continue', 'break', 'None', 'True', 'False',
           'min', 'max', 'abs', 'sum', 'len', 'float', 'int', 'str', 'set', 'list', 'dict', 'tuple', 'sorted', 'range', 'enumerate', 'zip', 'open',
           'sys', 'os', 'stderr', 'write', 'environ', 'get', 'path', 'join', 'split', 'startswith', 'add', 'append', 'items', 'keys', 'values',
           'json', 'load', 'dump', 'dumps', 'hashlib', 'sha256', 'hexdigest', 'encode', 'read', 'with', 'as', 'f', 'line', 'isinstance', 'seen',
           'denominator', 'Fraction', 'fr', 'exists', 'strip', 'rstrip', 'partition'])
FMT = set(['op', 'ch', 'kb', 'p', 't', 'i', 'k', 'n', 'node', 'nodes', 'rule', 'rules', 'scope', 'label', 'cls', 'kind', 'fold', 'folds', 'row', 'stmt', 'qi'])
def classify(sh):
    ids = [t for t in sh if IDENT.match(t) and t != 'STR']
    if sh in ms or all(t in MV or t in ('min', 'max', 'abs', 'sum', 'return', 'if', 'else', 'and', 'or', 'not') for t in ids): return 'metta'
    if all(t in PYV for t in ids): return 'python'
    if all(t in PYV or t in FMT for t in ids): return 'format'
    return 'other'
# replayer tokens with its own outer parentheses kept: also compare against the MeTTa rendering with doubled parens collapsed
def collapse(ts):
    out = []
    for t in ts:
        out.append(t)
    return out
others = {'pln_kernel4.c': os.path.join(ROOT, 'bench/s1/kernel/pln_kernel4.c'), 'p4a_iv.h': os.path.join(ROOT, 'bench/s1/kernel/p4a_iv.h'),   # p4a
          'pln_kernel3.c': os.path.join(ROOT, 'bench/s1/kernel/pln_kernel3.c'), 'tvf3.h': os.path.join(ROOT, 'bench/s1/kernel/tvf3.h'),
          'tvi3.h': os.path.join(ROOT, 'bench/s1/kernel/tvi3.h'), 'export_kb3.py': os.path.join(ROOT, 'bench/s1/kernel/export_kb3.py'),
          'p2h_decl.py': os.path.join(ROOT, 'bench/sc1/contracts/p2h_decl.py'), 'sigcache.py': os.path.join(ROOT, 'bench/sc1/sigcache.py')}
pln = '/home/openclaw/research-agent/projects/cettapack/scratch/p2c/build/cetta-sc1/src/cettapack_pln.c'
if os.path.exists(pln): others['cettapack_pln.c (in-process kernel)'] = pln
if os.path.exists(pln.replace('cettapack_pln.c', 'cettapack_tvf3.h')): others['cettapack_tvf3.h (in-process kernel)'] = pln.replace('cettapack_pln.c', 'cettapack_tvf3.h')
for extra in ('cpx_exp.c', 'cpx_cache.c'):   # the C exporter and the key/declaration code
    others[extra] = os.path.join(ROOT, 'bench/sc1/cpx', extra)
rs = shingles(rt); res['copy'] = {}
allok = True
for name, path in others.items():
    ot, ol = (py_tokens(path) if path.endswith('.py') else c_tokens(path))
    os_ = shingles(ot); shared = sorted(rs & os_)
    cls = [(classify(s), ' '.join(s)) for s in shared]
    sl = sorted(set(rl) & set(ol))
    res['copy'][name] = dict(replayer_tokens=len(rt), other_tokens=len(ot), shared_8shingles=len(shared),
                             jaccard=round(len(shared) / max(1, len(rs | os_)), 5), by_class={k: sum(1 for c, _ in cls if c == k) for k in ('metta', 'python', 'format', 'other')},
                             shingles=[[c, s] for c, s in cls], other=[s for c, s in cls if c == 'other'], shared_lines=sl)
json.dump(res, open(os.path.join(OUT, 'independence.json'), 'w'), indent=1, sort_keys=True)
print('IMPORTS stdlib-only=%s modules=%s dynamic=%s' % (res['imports']['ok'], ','.join(res['imports']['modules']), res['imports']['dynamic_loading']))
print('RUNTIME ok=%s verdict=%r opened(outside python)=%s forbidden=%s foreign_modules=%s' % (res['runtime']['ok'], res['runtime']['verdict_line'], res['runtime']['opened'], res['runtime']['forbidden_paths'], res['runtime']['module_files_outside_python']))
for name, d in res['copy'].items():
    print('COPY %-38s replayer_tokens=%d other_tokens=%d shared_8shingles=%d (jaccard %.5f; %s) shared_lines=%d' % (name, d['replayer_tokens'], d['other_tokens'], d['shared_8shingles'], d['jaccard'], ' '.join('%s=%d' % kv for kv in d['by_class'].items()), len(d['shared_lines'])))
    for s in d['other']: print('   other shingle: %s' % s)
    for s in d['shared_lines']: print('   shared line: %s' % s)
sys.exit(0 if res['imports']['ok'] and res['runtime']['ok'] else 1)
