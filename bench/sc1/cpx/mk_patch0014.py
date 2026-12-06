#!/usr/bin/env python3
"""p2a (i), p1a review 3 item 2: refresh src/cettapack_export.c in upstream/cetta-sc1/0014-*.patch from the source of
truth bench/sc1/cpx/cpx_exp.c (the C exporter that is byte-equal to export_kb3.py). The patch file keeps its other
hunks; the export.c hunk is cpx_exp.c with the patch's two header lines and cettapack_ include names.
usage: mk_patch0014.py [--check]   (--check: exit 1 if the patch is stale, write nothing)"""
import os, sys, subprocess, glob
D = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(D, '..', '..', '..'))
P = glob.glob(os.path.join(ROOT, 'upstream', 'cetta-sc1', '0014-*.patch')); assert len(P) == 1, P; P = P[0]
HEAD = ['#define _POSIX_C_SOURCE 200809L\n', '#pragma GCC diagnostic ignored "-Wmisleading-indentation"   /* dense one-line loops ported from export_kb3.py */\n']
body = [l.replace('#include "cpx_term.h"', '#include "cettapack_cpx_term.h"').replace('#include "cpx_util.h"', '#include "cettapack_cpx_util.h"')
        for l in open(os.environ.get('CPX_EXP_SRC', os.path.join(D, 'cpx_exp.c')))]
new = (HEAD if not body[0].startswith('#define _POSIX_C_SOURCE') else []) + body
blob = subprocess.run(['git', 'hash-object', '--stdin'], input=''.join(new).encode(), capture_output=True, check=True).stdout.decode()[:8]
hunk = ['diff --git a/src/cettapack_export.c b/src/cettapack_export.c\n', 'new file mode 100644\n', 'index 00000000..%s\n' % blob,
        '--- /dev/null\n', '+++ b/src/cettapack_export.c\n', '@@ -0,0 +1,%d @@\n' % len(new)] + ['+' + l for l in new]
L = open(P).readlines(); i = L.index('diff --git a/src/cettapack_export.c b/src/cettapack_export.c\n')
j = next((k for k in range(i + 1, len(L)) if L[k].startswith('diff --git ') or L[k] == '-- \n'), len(L))
out = L[:i] + hunk + L[j:]
if out == L: print('0014 export.c up to date (%d lines, blob %s)' % (len(new), blob)); sys.exit(0)
if '--check' in sys.argv: print('0014 export.c STALE vs cpx_exp.c'); sys.exit(1)
open(P, 'w').writelines(out); print('0014 export.c refreshed: %d lines, blob %s' % (len(new), blob))
