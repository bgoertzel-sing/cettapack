#!/usr/bin/env python3
"""p4a_eps_table.py KERNEL4 DAG MAP EPS_S:EPS_C... -- how the budget changes the w2 answers: per budget the number of
interval / exact / no-proof answers, the largest certified widths and the pruned node count (pln_kernel4 --iv)."""
import sys, subprocess
k4, dag, mp = sys.argv[1:4]
print('eps_s\teps_c\tinterval\texact\tno_proof\tpruned_nodes\tmax_width_s\tmax_width_c')
for pair in sys.argv[4:]:
    es, ec = pair.split(':')
    out = subprocess.run([k4, dag, mp, '--iv', es, ec], capture_output=True, text=True, check=True).stdout
    kinds = {'I': 0, 'X': 0, 'E': 0}; ws = wc = 0.0; npr = 0
    for line in out.split('\n'):
        t = line.split()
        if t and t[0] == 'A': kinds[t[4]] += 1; npr += int(t[9])
        if t and t[0] == 'R' and t[4] != 'E':
            v = [float.fromhex(x) for x in t[5:9]]; ws = max(ws, v[1] - v[0]); wc = max(wc, v[3] - v[2])
    print('%s\t%s\t%d\t%d\t%d\t%d\t%.3g\t%.3g' % (es, ec, kinds['I'], kinds['X'], kinds['E'], npr, ws, wc))
