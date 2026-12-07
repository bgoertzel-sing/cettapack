#!/usr/bin/env python3
"""p2g item 4: identity check of gen_lazy_inc.py against gen_lazy.py.
usage: p2g_geninc_cmp.py REF_PREFIX NEW_PREFIX [REF_LOG NEW_LOG [OLDPATH=NEWPATH ...]]   ('-' for no logs; each pair: a path
the reference run was given in place of the new run's, e.g. a hard link of the export, replaced in the reference text)
Every file the full run (REF_PREFIX, a fresh directory) wrote -- .eager/.lazy/.route/.eagerfb/.lazyfb.metta, .replay.tmpl,
.capture.metta, .g<i>.metta, .p2dmodel.json and the query tables -- must equal NEW_PREFIX's byte for byte once the
absolute REF_PREFIX path inside it is replaced by NEW_PREFIX's (gen_lazy writes the group files' absolute paths). A query
table the full run did not write must be absent on the new side. With logs: gen_lazy's stdout/stderr lines must be the same
multiset (GENINC lines removed). Prints: SAME files=N | DIFF files=N differ=<list>"""
import sys, os, glob
ref, new = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
SUF = ['.eager.metta', '.lazy.metta', '.route.metta', '.eagerfb.metta', '.lazyfb.metta', '.replay.tmpl', '.capture.metta',
       '.p2dmodel.json', '.writeq.json', '.openq.json', '.closedq.json']
files = [s for s in SUF if os.path.exists(ref + s)] + sorted(f[len(ref):] for f in glob.glob(ref + '.g*.metta'))
bad = []
for s in files:
    a = open(ref + s, 'rb').read().replace(ref.encode(), new.encode())
    for pr in sys.argv[5:]:
        o_, n_ = pr.split('=', 1); a = a.replace(os.path.abspath(o_).encode(), os.path.abspath(n_).encode())
    try: b = open(new + s, 'rb').read()
    except OSError: bad.append(s + ':missing'); continue
    if a != b: bad.append(s)
for s in ('.writeq.json', '.openq.json', '.closedq.json'):
    if not os.path.exists(ref + s) and os.path.exists(new + s): bad.append(s + ':extra')
if len(sys.argv) > 4 and sys.argv[3] != '-':
    la = sorted(l for l in open(sys.argv[3]).read().split('\n') if l and not l.startswith('GENINC '))
    lb = sorted(l for l in open(sys.argv[4]).read().split('\n') if l and not l.startswith('GENINC '))
    if la != lb: bad.append('log')
print(('SAME files=%d' % len(files)) if not bad else ('DIFF files=%d differ=%s' % (len(files), ','.join(bad))))
sys.exit(1 if bad else 0)
