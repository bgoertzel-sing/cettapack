#!/usr/bin/env python3
"""p2e_cold_table.py P2D_LOG P2E_LOG [P2D_LABEL P2E_LABEL] : cold time and CPU on the suite files, P2D against P2E (ms, summed).
Both logs come from accept_p2e.sh, which records the CPU (user+sys, /usr/bin/time) of every foreground cold step
(fg_cpu_ms) and of the plain run (bg_cpu_ms): P2D_LOG with P2E_COLD_VERIFY=par (P2D's cold path: the plain run is
concurrent at normal priority and the answer waits for it), P2E_LOG with the default bg (the answer is printed after the
structural checks; the plain run is the background verification at nice 19).
cold wall = key miss to the printed answer; verify done = key miss to the end of the verification (bg) or of the gate (par).
Also prints per file: the cold gate, the background verification and the printed output against the round-1 plain run."""
import sys, re
def cold(path):
    d = {}; g = {}; v = {}; c1 = {}
    for l in open(path):
        if l.startswith('COLD '):
            t = l.split(); d[t[1]] = dict(x.split('=', 1) for x in t[2:])
        elif l.startswith('COLDGATE '): g[l.split()[1]] = l.split(None, 2)[2].strip()
        elif l.startswith('VERIFY '): v[l.split()[1]] = l.split(None, 2)[2].strip()
        elif l.startswith('GATE ') and ' r1 ' in l:
            m = re.search(r'cold_printed_vs_plain=(\S+)', l); c1[l.split()[1]] = m.group(1) if m else '-'
    return d, g, v, c1
A, GA, VA, CA = cold(sys.argv[1]); B, GB, VB, CB = cold(sys.argv[2])
la, lb = (sys.argv[3], sys.argv[4]) if len(sys.argv) > 4 else ('P2D (par)', 'P2E (bg)')
names = [n for n in B if n in A]
f = lambda x: float(x) if re.match(r'^-?[0-9.]+$', x or '') else 0.0
def tot(D, k): return sum(f(D[n].get(k, '0')) for n in names)
steps = [('key + C export on the miss', 'key_miss_ms'), ('proof_proto2', 'proofs_ms'), ('gen_lazy', 'gen_ms'), ('capture run', 'capture_ms'),
         ('mk_replay', 'mkreplay_ms'), ('cold gate (structural, + plain compare in par)', 'gate_ms'), ('wait for the plain run before answering', 'plain_wait_ms')]
print('Cold path on %d suite files (ms, summed over files)\n' % len(names))
print('| step | %s | %s |\n|---|---|---|' % (la, lb))
for k, key in steps: print('| %s | %.0f | %.0f |' % (k, tot(A, key), tot(B, key)))
NX = any(B[n].get('verify') == 'next' for n in names)
if NX: print('| plain run (%s: concurrent, normal priority; %s: none on the miss; shown: the next request, served by the chainer, whose run is the verification) | %.0f | (%.0f) |' % (la, lb, tot(A, 'plain_cold_ms'), tot(B, 'plain_cold_ms')))
else: print('| plain run (%s: concurrent, normal priority; %s: background, nice 19) | %.0f | %.0f |' % (la, lb, tot(A, 'plain_cold_ms'), tot(B, 'plain_cold_ms')))
print('| **cold wall time to the printed answer** | **%.0f** | **%.0f** |' % (tot(A, 'cold_wall_ms'), tot(B, 'cold_wall_ms')))
if not NX: print('| key miss to verification done | %.0f | %.0f |' % (tot(A, 'cold_wall_ms'), tot(B, 'verify_done_ms')))
else: print('| verification | at the miss | at the next request (its chainer run) |')
print('| CPU of the steps before the answer (foreground) | %.0f | %.0f |' % (tot(A, 'fg_cpu_ms'), tot(B, 'fg_cpu_ms')))
print('| CPU of the plain run | %.0f (on the answer path) | %.0f %s |' % (tot(A, 'bg_cpu_ms'), tot(B, 'bg_cpu_ms'), '(none on the miss)' if NX else '(background, after or beside the answer)'))
print('| **CPU before the answer** | **%.0f** | **%.0f** |' % (tot(A, 'fg_cpu_ms') + tot(A, 'bg_cpu_ms'), tot(B, 'fg_cpu_ms') + sum(f(B[n]['bg_cpu_ms']) for n in names if 'plain_from=background_run' in GB.get(n, ''))))
print('| total CPU of the miss (answer + verification) | %.0f | %.0f |' % (tot(A, 'fg_cpu_ms') + tot(A, 'bg_cpu_ms'), tot(B, 'fg_cpu_ms') + tot(B, 'bg_cpu_ms')))
print('\nPer file (%s)\n' % lb)
print('| file | cold wall ms | fg CPU ms | bg CPU ms | cold gate | background verification | printed vs round-1 plain |\n|---|---|---|---|---|---|---|')
for n in names:
    b = B[n]; print('| %s | %s | %s | %s | %s | %s | %s |' % (n[4:] if n.startswith('e2e_') else n, b['cold_wall_ms'], b['fg_cpu_ms'], b['bg_cpu_ms'], GB.get(n, '?'), VB.get(n, '?'), CB.get(n, '?')))
