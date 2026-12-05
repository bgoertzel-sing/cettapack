#!/usr/bin/env python3
"""sc-inc: tables for bench/sc-inc/PLN_SC_INC.md from out/*.jsonl and the 1a cold ledger (COLD lines).
usage: summ.py ACC_LOG W4_LOG > out/tables.md"""
import sys, os, json, re, statistics as st
from edits import H
O = os.path.join(H, 'out')
WL = ['smokes', 'deductionrevision', 'toothbrush', 'machine_failure_inversion', 's0_w3_benchgen', 's1_w4',
      'base_rate_acceptance_game_pettachainer', 'direct', 'existential_residual', 'flyingraven', 'raveninduction',
      'raveninduction_implication_pettachainer', 's0_w2_wmtm', 'stationops_fold_inverse']
SH = {'smokes': 'smokes', 'deductionrevision': 'deductionrevision', 'toothbrush': 'toothbrush', 'machine_failure_inversion': 'mfi', 's0_w3_benchgen': 'w3', 's1_w4': 'w4',
      'base_rate_acceptance_game_pettachainer': 'brag', 'direct': 'direct', 'existential_residual': 'existential_residual',
      'flyingraven': 'flyingraven', 'raveninduction': 'raveninduction', 'raveninduction_implication_pettachainer': 'ravenind_impl',
      's0_w2_wmtm': 'w2', 'stationops_fold_inverse': 'stationops'}
CL = ['tv', 'fact_add', 'fact_rm', 'rule_add', 'rule_rm', 'query_add']
def J(p):
    # one row per edit id (a resumed run can repeat an id: the first row is kept)
    if not os.path.exists(p): return []
    seen = set(); out = []
    for l in open(p):
        r = json.loads(l); k = r.get('id', len(out))
        if k in seen: continue
        seen.add(k); out.append(r)
    return out
cold = {}
for lg in sys.argv[1:3]:
    for l in open(lg):
        m = re.match(r'^COLD (\S+) (.*)', l)
        if m: cold[m.group(1)] = {k: float(v) for k, v in re.findall(r'(\w+)=([0-9.]+)', m.group(2))}
P = print
P('### Table 0. 1a cold ledger of the unedited files (ms; 1a v3.2 acceptance log, w4 from the v3.1 w4 gate log)\n')
P('| workload | export (python, in sigcache) | proofs | gen | capture (chainer, whole file) | mk_replay | capture share |')
P('|---|---|---|---|---|---|---|')
for w in WL:
    c = cold.get(w)
    if not c: continue
    ex = c.get('export_py_ms', c.get('sig_py_ms', 0)); tot = ex + c.get('proofs_ms', 0) + c.get('gen_ms', 0) + c.get('capture_ms', 0) + c.get('mkreplay_ms', 0)
    P('| %s | %.0f | %.0f | %.0f | %.0f | %.0f | %.1f%% |' % (SH[w], ex, c.get('proofs_ms', 0), c.get('gen_ms', 0), c.get('capture_ms', 0), c.get('mkreplay_ms', 0), 100 * c.get('capture_ms', 0) / tot))
P('')
P('### Table 1. Dependency map: what one edit changes (measured, byte-compared)\n')
P('dag: changed query segments / segments, after relocation (depmap.py; full re-export per edit). cap: capture lines '
  'changed besides the edited form\'s own line, out of the lines before and after it (capdiff.py --noq).\n')
P('| workload | edits | ' + ' | '.join('dag ' + c for c in CL) + ' | dag byte-identical | cap lines changed (other than edited) | edited line changed (tv) |')
P('|---|---|' + '---|' * len(CL) + '---|---|---|')
for w in WL:
    D = J(os.path.join(O, 'depmap_%s.jsonl' % w)); C = J(os.path.join(O, 'capdiff_%s_noq.jsonl' % w))
    if not D: continue
    cells = []
    for c in CL:
        x = [r for r in D if r['cls'] == c and r['rc'] == 0]
        cells.append(' '.join('%d/%d' % (len(r['changed']), r['n_seg']) for r in x) or '-')
    same = sum(r.get('dag_same', False) for r in D)
    if C:
        oth = sum(r.get('after_changed', 0) for r in C) + sum(0 if r.get('prefix_same') else 1 for r in C)
        tot = sum(r.get('after_n', 0) + (r.get('edit_J', 0)) for r in C)
        capc = '%d of %d (%d edits)' % (oth, tot, len(C)); tvc = '%d/%d' % (sum(r.get('edited_line_changed', False) for r in C), sum(r['cls'] == 'tv' for r in C))
    else: capc = tvc = 'not run'
    P('| %s | %d | %s | %d/%d | %s | %s |' % (SH[w], len(D), ' | '.join(cells), same, len(D), capc, tvc))
P('\n### Table 2. Cost per edit: full rebuild vs per-form memo\n')
P('All times in ms; m = measured, e = estimated. Common to both: export (m, per edit, python export_kb3 = the 1a cold '
  'export), proofs + gen + mk_replay (e: 1a cold ledger of the unedited file). Full = the 1a cold capture (chainer '
  'run of the whole file; e: the ledger value; noq = its compile-only part, m: base). Partial = compile only the '
  'new or changed form alone (m, cappart.py; deletes and query adds need no chainer run).\n')
P('| workload | export (m, median) | proofs+gen+mk_replay (e) | capture full (e) | capture compile-only (m, base) | partial cap (m, median / max) | full rebuild | partial | ratio | partial cap byte-equal to in-context |')
P('|---|---|---|---|---|---|---|---|---|---|')
for w in WL[:6]:   # cost table: the 6 workloads with chainer measurements
    D = J(os.path.join(O, 'depmap_%s.jsonl' % w)); Cp = J(os.path.join(O, 'cappart_%s.jsonl' % w))
    c = cold.get(w, {})
    if not D or not c: continue
    ex = st.median(r['full_ms'] for r in D if r['rc'] == 0)
    pg = c.get('proofs_ms', 0) + c.get('gen_ms', 0) + c.get('mkreplay_ms', 0)
    cap = c.get('capture_ms', 0)
    nb = os.path.join('/hive/protomega2/work/tmp/scinc/cd', w + '.base_noq.json')
    noq = json.load(open(nb))['ms'] if os.path.exists(nb) else None
    MC = J(os.path.join(O, 'memochk_%s.jsonl' % w))
    pc = [r['ms'] for r in Cp]
    pmed = st.median(pc) if pc else None; pmax = max(pc) if pc else None
    beq = [r for r in Cp if 'byte_equal' in r and r.get('ref_sha')]   # w4: no in-context reference per edit (memochk instead)
    full = ex + pg + cap; part = ex + pg + pmed if pc else None   # no partial number without a measured partial cap
    P('| %s | %.0f | %.0f | %.0f | %s | %s | %.0f | %s | %s | %s |' % (SH[w], ex, pg, cap, '%.0f' % noq if noq else 'not run',
      '%.0f / %.0f' % (pmed, pmax) if pc else 'not run', full, '%.0f' % part if pc else 'not run', '%.1fx' % (full / part) if pc else 'n/a',
      '%d/%d' % (sum(r['byte_equal'] for r in beq), len(beq)) if beq else ('no per-edit ref; memochk %d/%d' % (sum(r['byte_equal'] for r in MC), len(MC)) if MC else 'not run')))
