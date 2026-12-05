#!/usr/bin/env python3
"""sc-inc Do 1/3 (capture level, measured): run the 1a capture program (mkcap.py) of the base and of each edited
example through the chainer and compare the tagged lines (cap J ...) per static compileadd, aligned through the
edit (insert/delete shift J). Reports: prefix property (all cap lines before the edit identical), which cap
lines after the edit changed, other stdout lines (query answers) changed, wall time.
usage: capdiff.py WORKLOAD [--noq] [IDS..]
Use --noq for files with (test ...) directives: a failing test aborts PeTTa before any result is printed (rc 1, empty stdout).   (needs IMG with cetta + PeTTaChainer image; one run at a time)
out: out/capdiff_WORKLOAD[_noq].jsonl"""
import sys, os, json, time, subprocess, re, hashlib
from edits import apply, H, load
from forms import X
IMG = os.environ.get('IMG', '/hive/protomega2/work/tmp/scp1/img2')
T = os.environ.get('SCINC_TMP', '/hive/protomega2/work/tmp/scinc/cd')
TMO = int(os.environ.get('TMO', '2400'))
WAITED_MS = [0.0]   # time spent in wait_load, so timed sections can exclude it
def wait_load(limit=float(os.environ.get('SCINC_LOAD', '8'))):
    # task stop-line: no chainer run starts while load1 > 8 (vm2 is shared)
    t0 = time.time()
    while float(open('/proc/loadavg').read().split()[0]) > limit: time.sleep(30)
    WAITED_MS[0] += (time.time() - t0) * 1000
def run(src, pre, noq):
    wait_load()
    cm = os.path.join(X, 'sci_' + os.path.basename(pre) + '.cap.metta')   # imports (../petta_chainer) are relative to examples/
    subprocess.run([sys.executable, os.path.join(H, 'mkcap.py'), src, cm] + (['--noq'] if noq else []), check=True, stdout=subprocess.DEVNULL)
    env = dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1', LD_LIBRARY_PATH='/hive/protomega2/work/toolchain/env/lib')
    t0 = time.time()
    with open(pre + '.out', 'w') as o, open(pre + '.err', 'w') as e:
        r = subprocess.run(['timeout', str(TMO), './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native',
                            cm], cwd=IMG, stdout=o, stderr=e, env=env)
    os.remove(cm)
    return r.returncode, (time.time() - t0) * 1000
def caps(p):
    C = {}; other = []
    for l in open(p).read().split('\n'):
        m = re.match(r'^\(cap (\d+) ', l)
        if m: C[int(m.group(1))] = hashlib.sha256(l[m.end():].encode()).hexdigest()[:16]
        elif l: other.append(l)
    return C, other
if __name__ == '__main__':
    w = sys.argv[1]; noq = '--noq' in sys.argv; ids = [int(a) for a in sys.argv[2:] if a != '--noq']
    os.makedirs(T, exist_ok=True); sfx = '_noq' if noq else ''
    base = os.path.join(T, w + '.base' + sfx)
    if not os.path.exists(base + '.json'):
        rc, ms = run(X + w + '.metta', base, noq); assert rc == 0, 'base capture rc %d' % rc
        json.dump({'ms': ms}, open(base + '.json', 'w'))
        print('base', w, sfx, 'ms=%.0f' % ms, flush=True)
    bC, bO = caps(base + '.out'); bms = json.load(open(base + '.json'))['ms']
    t, sp, fs = load(w)
    cpos = [i for i, f in enumerate(fs) if f[0] == 'compileadd']          # form index of static compileadd J
    jof = {p: j for j, p in enumerate(cpos)}
    ed = json.load(open(os.path.join(H, 'edits', w + '.json')))['edits']
    op = os.path.join(H, 'out', 'capdiff_%s%s.jsonl' % (w, sfx))
    done = {json.loads(l)['id'] for l in open(op)} if os.path.exists(op) else set()   # resume: skip edits already measured
    out = open(op, 'a')
    for i in ids or range(len(ed)):
        e = ed[i]
        if e['op'] == 'none' or i in done: continue
        src = os.path.join(T, '%s.e%d.metta' % (w, i)); apply(w, i, src); pre = os.path.join(T, '%s.e%d%s' % (w, i, sfx))
        rc, ms = run(src, pre, noq)
        rec = dict(workload=w, id=i, cls=e['class'], op=e['op'], rc=rc, ms=round(ms), base_ms=round(bms), n_cap=len(bC))
        if rc in (0, 1) and os.path.getsize(pre + '.out') > 0:   # rc 1 = a (test ...) assertion failed after the edit: output still complete
            eC, eO = caps(pre + '.out')
            # J of the edited form in base numbering, and the map edited J -> base J
            p = e['pos']
            if e['op'] == 'replace': jb = jof[p]; m = {j: j for j in eC}
            elif e['op'] == 'delete': jb = jof.get(p, len(cpos)); m = {j: (j if j < jb else j + 1) for j in eC}
            else:   # insert_after form p: new compileadd gets J = number of compileadds at form index <= p
                jb = sum(1 for q in cpos if q <= p)
                m = {j: (j if j < jb else (None if j == jb and e['new'].startswith('!(compileadd') else j - (1 if e['new'].startswith('!(compileadd') else 0))) for j in eC}
            pre_same = all(eC[j] == bC.get(m[j]) for j in eC if m[j] is not None and m[j] < jb)
            after = [j for j in eC if m[j] is not None and m[j] > jb - (0 if e['op'] != 'replace' else 0) and m[j] >= jb]
            ch_after = [m[j] for j in after if eC[j] != bC.get(m[j])]
            jn = jb if e['op'] in ('replace', 'insert_after') and e.get('new', '').startswith('!(compileadd') else None
            rec.update(new_line_sha=eC.get(jn) if jn is not None else None, e_ncap=len(eC), edit_J=jb, prefix_same=pre_same, after_n=len(after), after_changed=len(ch_after),
                       after_changed_first=ch_after[:5], edited_line_changed=(e['op'] == 'replace' and eC.get(jb) != bC.get(jb)),
                       other_same=eO == bO, other_n=len(bO))
        out.write(json.dumps(rec) + '\n'); out.flush()
        print(json.dumps(rec), flush=True)
        for f in ('.out', '.err', '.cap.metta'):
            try: os.remove(pre + f)
            except OSError: pass
