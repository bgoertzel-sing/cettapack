#!/usr/bin/env python3
"""p2f: record a verified program version as the base for its next edit (lineage). Run by accept_p2f.sh in the background
verification job, only after the version's printed output verified EQ against the plain run and its replay sha was put.
usage: p2f_lineage.py NAME SNAPDIR LINDIR PROGRAM IMG FE_CHECK PLAIN_OUT
SNAPDIR (written by the router's cold path for this version): capture.out (the real capture, or the capture p2f_synth.py
built), capture.metta (gen_lazy's capture program: J -> form), closedq/openq/writeq json, prog.metta (the version's text).
LINDIR gets: capture.out, prog.metta, forms.json, q.json, rec/ (fe_base.py + fe_check record of prog.metta: the base side of the fast
edit check, used unchanged through its interface), then is renamed into place atomically (the old lineage moves aside).
fe_base's merge flag is taken from the capture plus the verified plain output (both hold the chainer's proofs).
Prints one line: LINEAGE NAME ok|fail ms=.."""
import sys, os, json, time, shutil, subprocess
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from p2f_synth import capforms
t0 = time.time()
name, snap, lin, prog, img, fec, plain = sys.argv[1:8]
fe_base = os.path.join(H, '..', '..', 'sc-fe', 'fe_base.py')
tmp = lin + '.tmp.%d' % os.getpid(); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
try:
    shutil.copyfile(os.path.join(snap, 'capture.out'), os.path.join(tmp, 'capture.out'))
    shutil.copyfile(os.path.join(snap, 'prog.metta'), os.path.join(tmp, 'prog.metta'))
    json.dump(capforms(os.path.join(snap, 'capture.metta')) if os.path.exists(os.path.join(snap, 'capture.metta')) else [], open(os.path.join(tmp, 'forms.json'), 'w'))
    Q = []
    for kind, suf in (('closed', 'closedq.json'), ('open', 'openq.json'), ('write', 'writeq.json')):
        p = os.path.join(snap, suf)
        if os.path.exists(p): Q += [(kind, q) for q in json.load(open(p))]
    json.dump(Q, open(os.path.join(tmp, 'q.json'), 'w'))
    # fe_base reads the program from its path; the base copy keeps the version's text (the live file may change later)
    bp = os.path.join(img, 'examples', 'p2f_base_%s.metta' % name); shutil.copyfile(os.path.join(snap, 'prog.metta'), bp)
    mc = os.path.join(tmp, 'merge_src.out')
    with open(mc, 'wb') as o:
        o.write(open(os.path.join(snap, 'capture.out'), 'rb').read()); o.write(open(plain, 'rb').read())
    r = subprocess.run([sys.executable, fe_base, bp, os.path.join(tmp, 'rec'), '--img', img, '--routed', '1', '--fe-check', fec, '--capture', mc],
                       capture_output=True, text=True, errors='replace')
    if r.returncode != 0: raise RuntimeError('fe_base rc %d: %s' % (r.returncode, r.stderr[-200:]))
    open(os.path.join(tmp, 'fe_base.out'), 'w').write(r.stdout)
    if os.path.isdir(lin): os.replace(lin, lin + '.old.%d' % int(time.time() * 1000))
    os.replace(tmp, lin)
    print('LINEAGE %s ok forms=%d queries=%d flags=%s ms=%d' % (name, len(json.load(open(os.path.join(lin, 'forms.json')))), len(Q),
          open(os.path.join(lin, 'rec', 'flags.txt')).read().replace('\n', ';'), round((time.time() - t0) * 1000)))
except Exception as ex:
    shutil.rmtree(tmp, ignore_errors=True)
    print('LINEAGE %s fail %s: %s ms=%d' % (name, type(ex).__name__, str(ex)[:200], round((time.time() - t0) * 1000))); sys.exit(1)
