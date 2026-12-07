#!/usr/bin/env python3
"""p2f: default-configuration (guard P2F_GUARD=deletes) view of the covered edits. sets1 ran with the guard off; the guard only
refuses (synth exit 3 -> P2E cold path) when the synthesized version has a TV-patched or compiled form or an unmatched routed
query (p2f_synth.py lines 226-227, 266), and otherwise runs the identical code. So: rows of sets1 with tvpatch=0, compile=0,
q_unmatched=0 are the edits the guard admits (their sets1 measurement is the default path); the others were rerun guarded in
sets2 (sets2.tsv) and took the P2E cold path. Prints a markdown table + checks (refused rows must all be in sets2 with p2f=no)."""
import csv, statistics as st, collections, sys
T = sys.argv[1] if len(sys.argv) > 1 else '.'
R = [r for r in csv.DictReader(open(T + '/sets1.tsv'), delimiter='\t') if r['fe'] == 'covered']
S2 = {(r['set'], r['id']): r for r in csv.DictReader(open(T + '/sets2.tsv'), delimiter='\t')}
num = lambda x: float(x) if x not in ('', '-', None) else 0.0
adm = lambda r: r['p2f'] == 'yes' and num(r['tvpatch']) == 0 and num(r['compile']) == 0 and num(r['q_unmatched']) == 0
by = collections.defaultdict(list)
for r in R: by[r['set']].append(r)
print('| set | covered | skip capture (guard) | P2E median | P2E worst | default (guarded) median | worst | median ratio | first answer == plain |')
print('|---|---|---|---|---|---|---|---|---|')
tot = collections.Counter(); bad = []
for s in sorted(by):
    rows = by[s]; a = [r for r in rows if adm(r)]; ref = [r for r in rows if not adm(r)]
    p2e = [num(r['p2e_ms']) for r in rows]; dflt = []; ok = 0
    for r in a: dflt.append(num(r['p2f_ms'])); ok += r['correct'] == 'True'
    for r in ref:
        q = S2.get((s, r['id']))
        if q is None: bad.append('refused but not rerun guarded: %s e%s' % (s, r['id'])); continue
        if q['p2f'] == 'yes': bad.append('guarded rerun took P2F: %s e%s' % (s, r['id']))
        dflt.append(num(q['p2f_ms'])); ok += q['correct'] == 'True'
    tot['cov'] += len(rows); tot['adm'] += len(a); tot['ok'] += ok; tot['n'] += len(dflt)
    print('| %s | %d | %d | %.0f | %.0f | %.0f | %.0f | %.1fx | %d/%d |' % (s, len(rows), len(a), st.median(p2e), max(p2e), st.median(dflt), max(dflt), st.median(p2e) / st.median(dflt), ok, len(dflt)))
print()
print('all: covered %d, skip the capture under the guard %d (%.0f%%), first answer == plain %d/%d' % (tot['cov'], tot['adm'], 100.0 * tot['adm'] / tot['cov'], tot['ok'], tot['n']))
print('admitted classes:', dict(collections.Counter(r['cls'] for r in R if adm(r))), 'refused classes:', dict(collections.Counter(r['cls'] for r in R if not adm(r))))
print('checks:', 'OK' if not bad else bad)
