#!/usr/bin/env python3
"""p2a (i), p1a review 3 item 2; p2c: refresh the exporter hunks of upstream/cetta-sc1/0014-*.patch from their source of
truth in bench/sc1/cpx: src/cettapack_export.c <- cpx_exp.c, src/cettapack_cpx_term.{c,h} <- cpx_term.{c,h},
src/cettapack_cpx_util.{c,h} <- cpx_util.{c,h} (p2c: the tracked allocator changed term/util, so they are regenerated
too). The patch file keeps its other hunks (Makefile, cettapack_pln.{c,h}, petta_libpl.c).
Transform: include names cpx_term.h / cpx_util.h -> cettapack_cpx_term.h / cettapack_cpx_util.h; a .c file gets
'#define _POSIX_C_SOURCE 200809L' as its first line (export.c also the misleading-indentation pragma line), as before.
usage: mk_patch0014.py [--check]   (--check: exit 1 if the patch is stale, write nothing)
env: CPX_EXP_SRC overrides the cpx_exp.c path."""
import os, sys, subprocess, glob
D = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(D, '..', '..', '..'))
P = glob.glob(os.path.join(ROOT, 'upstream', 'cetta-sc1', '0014-*.patch')); assert len(P) == 1, P; P = P[0]
POSIX = '#define _POSIX_C_SOURCE 200809L\n'
PRAGMA = '#pragma GCC diagnostic ignored "-Wmisleading-indentation"   /* dense one-line loops ported from export_kb3.py */\n'
FILES = [('src/cettapack_export.c', os.environ.get('CPX_EXP_SRC', os.path.join(D, 'cpx_exp.c')), [POSIX, PRAGMA]),
         ('src/cettapack_cpx_term.c', os.path.join(D, 'cpx_term.c'), [POSIX]),
         ('src/cettapack_cpx_term.h', os.path.join(D, 'cpx_term.h'), []),
         ('src/cettapack_cpx_util.c', os.path.join(D, 'cpx_util.c'), [POSIX]),
         ('src/cettapack_cpx_util.h', os.path.join(D, 'cpx_util.h'), [])]
def content(src, head):
    body = [l.replace('#include "cpx_term.h"', '#include "cettapack_cpx_term.h"').replace('#include "cpx_util.h"', '#include "cettapack_cpx_util.h"')
            for l in open(src)]
    if body and not body[-1].endswith('\n'): body[-1] += '\n'
    return (head if head and not body[0].startswith('#define _POSIX_C_SOURCE') else []) + body
def hunk(path, new):
    blob = subprocess.run(['git', 'hash-object', '--stdin'], input=''.join(new).encode(), capture_output=True, check=True).stdout.decode()[:8]
    return ['diff --git a/%s b/%s\n' % (path, path), 'new file mode 100644\n', 'index 00000000..%s\n' % blob,
            '--- /dev/null\n', '+++ b/%s\n' % path, '@@ -0,0 +1,%d @@\n' % len(new)] + ['+' + l for l in new], blob
L0 = open(P).readlines(); L = list(L0); msg = []
for path, src, head in FILES:
    new = content(src, head); h, blob = hunk(path, new)
    i = L.index('diff --git a/%s b/%s\n' % (path, path))
    j = next((k for k in range(i + 1, len(L)) if L[k].startswith('diff --git ') or L[k] == '-- \n'), len(L))
    if L[i:j] != h: msg.append('%s: %d lines, blob %s' % (path, len(new), blob))
    L = L[:i] + h + L[j:]
if L == L0: print('0014 exporter hunks up to date'); sys.exit(0)
if '--check' in sys.argv: print('0014 STALE: ' + '; '.join(msg)); sys.exit(1)
open(P, 'w').writelines(L); print('0014 refreshed: ' + '; '.join(msg))
