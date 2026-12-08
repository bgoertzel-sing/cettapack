#!/usr/bin/env python3
"""sc-fe Do 5: for every COVERED edit in VERDICTS (fe_edits.py output): fast route (fe_check ms + fe_rebuild ms),
first answer (the chainer kernel runs the fast replay file), then the background gate fe_verify.py (one at a time).
FE_NOGATE=1: fast route + first answer only (w4: one gate is a ~1300 s chainer run). FE_EVICT=1: cold memo per rebuild. FE_PRESEEDED=1: the memo is already seeded from the base capture.
usage: fe_gate_all.py VERDICTS RECDIR MEMO LEDGER OUT.jsonl [WORKLOAD ...]
Base memo seed per workload: BASECAP_DIR/<w>.capture.out (1a whole-file capture of the unedited base)."""
import sys, os, json, time, subprocess, shutil
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'sc-inc'))
import edits
from capdiff import IMG, wait_load
FC = os.environ.get('FE_CHECK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fe_check')); BASECAP_DIR = os.environ.get('BASECAP_DIR', '')  # dir of 1a base captures (bench/sc1 accept output 'o'); required
vd, rec, memo, led, out = sys.argv[1:6]; only = set(sys.argv[6:])
rows = [l.rstrip('\n').split('\t') for l in open(vd)]
done = set()
if os.path.exists(out): done = {(j['workload'], j['id']) for j in map(json.loads, open(out))}
env = dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1', LD_LIBRARY_PATH=os.environ.get('FE_LD_LIBRARY_PATH', os.environ.get('LD_LIBRARY_PATH', '')))
seeded = set()
def evict(d):
    """FE_EVICT=1 (sc-fe-followups): drop the memo's files from the page cache (posix_fadvise DONTNEED) before a
    rebuild, so b1 is measured cold, the state a long gate run leaves it in (the r2 w4 b1 regression)."""
    n = 0
    for e in os.scandir(d):
        if e.is_file():
            fd = os.open(e.path, os.O_RDONLY); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED); os.close(fd); n += 1
    return n
for r in rows:
    w, i, verdict = r[0], int(r[1]), r[4]
    if verdict != 'covered' or (only and w not in only) or (w, i) in done: continue
    if os.environ.get('FE_IDS') and str(i) not in os.environ['FE_IDS'].split(','): continue   # subset of edit ids (w4 estimate)
    pref = os.path.join(edits.X, 'sci_fe_%s_e%d' % (w, i)); src = pref + '.src.metta'; edits.apply(w, i, src)
    R = dict(workload=w, id=i, cls=r[2], op=r[3])
    c = subprocess.run([FC, 'check', os.path.join(rec, w), src], capture_output=True, text=True, errors='replace').stdout.split()
    R['verdict'] = c[1]; R['check_ms'] = float(dict(x.split('=', 1) for x in c[2:] if '=' in x)['ms'])
    rb = [sys.executable, os.path.join(H, 'fe_rebuild.py'), src, pref, '--memo', memo]
    if w not in seeded and os.environ.get('FE_PRESEEDED') != '1': rb += ['--seed', edits.X + w + '.metta', os.path.join(BASECAP_DIR, w + '.capture.out')]; seeded.add(w)
    CB = os.environ.get('FE_CARRY_BASE')   # sc-fe-v3 Do 2: P2C base dir (route1a with P2C on: CB/W/o/W.capture.out, CB/W/pref/acc_W.*)
    if CB: rb += ['--carry', edits.X + w + '.metta', os.path.join(CB, w, 'pref', 'acc_' + w), os.path.join(CB, w, 'o', w + '.capture.out'), os.path.join(rec, w, 'fesig.txt')]
    if os.environ.get('FE_EVICT') == '1': R['evicted'] = evict(memo)   # cold memo, as after a long gate run
    wait_load(); t0 = time.time(); q = subprocess.run(rb, capture_output=True, text=True, errors='replace')
    try: j = json.loads(q.stdout.strip().split('\n')[-1])
    except ValueError: j = dict(ok=False); R['rebuild_err'] = q.stderr.strip()[-300:]   # fast rebuild failed -> full path
    R['rebuild_ms'] = round((time.time() - t0) * 1000); R.update({k: j[k] for k in ('p2c0', 'regen_ms') if k in j}); R.update({k: j[k] for k in ('common_ms', 'export_ms', 'proofs_ms', 'gen_ms', 'b1_ms', 'mkreplay_ms', 'memo_miss', 'forms', 'ok', 'carry', 'carry_why', 'carried_lines', 'exporter', 'export_cmp') if k in j})
    if j.get('ok'):
        wait_load(); t0 = time.time()
        a = subprocess.run(['timeout', os.environ.get('FE_ANS_TMO', '600'), './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', pref + '.replay.metta'], cwd=IMG, stdout=open(pref + '.fastans', 'w'), stderr=subprocess.DEVNULL, env=env)
        R['answer_ms'] = round((time.time() - t0) * 1000); R['answer_rc'] = a.returncode
        if os.environ.get('FE_NOGATE') == '1': R['agree'] = 'not_run'
        else:
         wait_load(); v = subprocess.run([sys.executable, os.path.join(H, 'fe_verify.py'), src, pref, '--memo', memo, '--ledger', led], capture_output=True, text=True, errors='replace')
         try: vj = json.loads(v.stdout.strip().split('\n')[-1])
         except ValueError: vj = dict(agree=None, gate_ms=None, gate_rc=None); R['verify_err'] = v.stderr.strip()[-400:]
         R.update(agree=vj['agree'], gate_ms=vj['gate_ms'], gate_rc=vj['gate_rc'], carried=vj.get('carried'), p2c_dropped=vj.get('p2c_dropped'))
         R.update({k: vj[k] for k in ('p2c0', 'ans_agree', 'plain_ms', 'fastans_ms', 'plain_rc', 'fast_rc', 'ans_lines', 'mode') if k in vj})   # v3b
         if vj['agree'] is False: R['n_diff'] = vj.get('n_diff'); print(v.stderr.strip(), file=sys.stderr, flush=True)
    open(out, 'a').write(json.dumps(R) + '\n'); print(w, i, R.get('agree'), R['rebuild_ms'], flush=True)
    keep = os.path.splitext(out)[0] + '.keep'   # sc-fe-followups Do 3: the gate's whole-file capture, kept for the per-query check
    if os.environ.get('FE_KEEP', '1') == '1' and os.path.exists(pref + '.capout'):
        os.makedirs(keep, exist_ok=True); shutil.copyfile(pref + '.capout', os.path.join(keep, '%s_e%d.capout' % (w, i)))
        if os.path.exists(pref + '.fastans'): shutil.copyfile(pref + '.fastans', os.path.join(keep, '%s_e%d.fastans' % (w, i)))   # v3b: keep the fast answer text
    for f in os.listdir(edits.X):
        if f.startswith('sci_fe_%s_e%d.' % (w, i)): os.remove(os.path.join(edits.X, f))
