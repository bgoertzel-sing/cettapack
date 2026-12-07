#!/usr/bin/env python3
"""p2g item 2 / acceptance 2: one program's lineage with P2G (rebuild on) against the same rule's lineage with P2G_REBUILD=0
(P2F's behaviour: the synthesized capture is stored as the next version's capture and its replay is what put stores).
usage: p2g_rbcmp.py P2G_TABLE.tsv RB0_TABLE.tsv WORKLOAD   (TSVs written by p2g_table.py)  -> markdown
Columns: deleted form; first answer (P2E, P2G, rebuild=0); writer lines the synthesized capture could not carry
(w_dropped) or found missing in the stored capture (w_none, the inherited loss); warm replay = what a HIT serves (P2E's
capture-built replay, P2G's put replay, rebuild=0's put replay = the synthesized one); P2G put / P2E capture replay."""
import sys, json, csv
def load(p, w):
    R = {}
    for r in csv.DictReader(open(p), delimiter='\t'):
        if r['w'] == w: R[int(r['v'])] = r
    return R
a, b, w = load(sys.argv[1], sys.argv[3]), load(sys.argv[2], sys.argv[3]), sys.argv[3]
def syn(r, k):
    try: return json.loads(r['synth']).get(k, '-')
    except Exception: return '-'
def f(x):
    try: return '%d' % float(x)
    except Exception: return '-'
print('| v | deleted form | P2E first ms | P2G first ms | rebuild=0 first ms | P2G synth w_dropped/w_none | rebuild=0 synth w_dropped/w_none | warm P2E capture replay ms | warm P2G put ms | warm rebuild=0 put ms | P2G put / P2E | rebuild=0 put / P2E |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|')
for v in sorted(set(a) | set(b)):
    x, y = a.get(v), b.get(v)
    wp = float(x['warm_p2e']) if x and x['warm_p2e'] not in ('None', '') else None
    print('| v%d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (v, (x or y)['form'], f(x['p2e_first']) if x else '-', f(x['p2g_first']) if x else '-', f(y['p2g_first']) if y else '-',
          '%s/%s' % (syn(x, 'w_dropped'), syn(x, 'w_none')) if x else '-', '%s/%s' % (syn(y, 'w_dropped'), syn(y, 'w_none')) if y else '-',
          f(wp), f(x['warm_put']) if x else '-', f(y['warm_put']) if y else '-',
          ('%.2f' % (float(x['warm_put']) / wp)) if x and wp and x['warm_put'] not in ('None', '') else '-',
          ('%.2f' % (float(y['warm_put']) / wp)) if y and wp and y['warm_put'] not in ('None', '') else '-'))
