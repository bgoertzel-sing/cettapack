#!/usr/bin/env python3
"""sc-fe: summary tables for the report. usage: fe_summ.py VERDICTS.tsv GATE.jsonl [W4.jsonl] [CLASSIFY.jsonl]"""
import sys, json, statistics as st, collections
def med(x): return round(st.median(x), 3) if x else None
V = [l.rstrip('\n').split('\t') for l in open(sys.argv[1])]
G = [json.loads(l) for l in open(sys.argv[2])]
W4 = [json.loads(l) for l in open(sys.argv[3])] if len(sys.argv) > 3 and sys.argv[3] != '-' else []
C = {(j['workload'], j['id']): j for j in map(json.loads, open(sys.argv[4]))} if len(sys.argv) > 4 else {}
real = [r for r in V if r[4] != '-']
print('## Fast check verdicts (%d edit scripts, %d op=none skipped)' % (len(real), len(V) - len(real)))
print('| workload | edits | covered | refused (reason) | check ms median | max |'); print('|---|---|---|---|---|---|')
by = collections.defaultdict(list)
for r in real: by[r[0]].append(r)
for w in sorted(by):
    rs = by[w]; cv = sum(r[4] == 'covered' for r in rs); why = collections.Counter(r[5].split(':')[0] for r in rs if r[4] != 'covered')
    ms = [float(r[6]) for r in rs]
    print('| %s | %d | %d | %s | %s | %s |' % (w, len(rs), cv, ', '.join('%s %d' % kv for kv in why.items()) or '-', med(ms), max(ms)))
tot = len(real); cv = sum(r[4] == 'covered' for r in real); print('\ncovered share: %d/%d = %.1f%%' % (cv, tot, 100 * cv / tot))
print('\n## Covered edits: fast route, first answer, background gate')
print('| workload | covered | rebuild ok | gate agree | gate mismatch (memo_ok/route_not_ok) | rebuild ms median | answer ms median | check+rebuild+answer median | gate ms median |')
print('|---|---|---|---|---|---|---|---|---|')
by = collections.defaultdict(list)
for j in G + W4: by[j['workload']].append(j)
A = collections.Counter()
for w in sorted(by):
    js = by[w]; ok = [j for j in js if j.get('ok')]; ag = sum(j.get('agree') is True for j in js); mm = [j for j in js if j.get('agree') is False]
    cl = [C.get((w, j['id'])) for j in mm]; cls = '%d/%d' % (sum(bool(c and c.get('memo_ok') and c.get('route_ok') is False) for c in cl), len(mm)) if mm else '-'
    fa = [j['check_ms'] + j['rebuild_ms'] + j.get('answer_ms', 0) for j in ok]
    print('| %s | %d | %d | %s | %s | %s | %s | %s | %s |' % (w, len(js), len(ok), ag if w != 's1_w4' else 'not run', len(mm) if mm else 0, med([j['rebuild_ms'] for j in ok]), med([j['answer_ms'] for j in ok if 'answer_ms' in j]), med(fa), med([j['gate_ms'] for j in ok if j.get('gate_ms')])))
    A['cov'] += len(js); A['ok'] += len(ok); A['ag'] += ag; A['mm'] += len(mm)
print('\ntotals: covered %(cov)d, fast rebuild ok %(ok)d, gate agree %(ag)d, gate mismatch %(mm)d' % A)
for j in G:
    if j.get('agree') is False: print('mismatch', j['workload'], j['id'], j['cls'], j['op'], 'classify:', C.get((j['workload'], j['id'])))
