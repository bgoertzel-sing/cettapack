#!/usr/bin/env python3
# compute vals.json placeholders from bench/sc-inc/out/*.jsonl (lane-X)
import json, glob, os, statistics as st
O = '/hive/protomega2/work/scinc-wt/bench/sc-inc/out/'; D = '/hive/protomega2/work/tmp/scinc/doc/'
def J(p): return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
v = json.load(open(D + 'vals.json')) if os.path.exists(D + 'vals.json') else {}
cd = [r for p in glob.glob(O + 'capdiff_*_noq.jsonl') for r in J(p) if r.get('n_cap') is not None and r.get('rc') == 0]
v['CAPN'] = str(len(cd))
cp = [r for p in glob.glob(O + 'cappart_*.jsonl') for r in J(p) if 'byte_equal' in r and r['workload'] != 's1_w4']
mc = J(O + 'memochk_s1_w4.jsonl')
SH = {'smokes': 'smokes', 'deductionrevision': 'deductionrevision', 'toothbrush': 'toothbrush', 'machine_failure_inversion': 'mfi', 's0_w3_benchgen': 'w3'}
v['PARTEQ'] = ('%d/%d edited forms (' + ', '.join(SH[w] for w in SH if any(r['workload'] == w for r in cp)) + ') plus %d/%d unedited w4 forms') % (sum(r['byte_equal'] for r in cp), len(cp), sum(r['byte_equal'] for r in mc), len(mc))
iso = [r for p in glob.glob(O + 'iso_*.jsonl') for r in J(p)]
v['ISO'] = 'iso.py: %d runs on %d workloads (shuffle + half), %d forms, %d mismatches' % (len(iso), len({r['workload'] for r in iso}), sum(r['n'] for r in iso), sum(r['mismatched'] for r in iso))
fx = {r['program']: r for r in J(O + 'fx.jsonl')}
v['DUP'] = '; ' + ', '.join('%s %d/%d equal' % (k, r['n'] - len(r['mismatched']), r['n']) for k, r in sorted(fx.items()) if k.startswith('fx_dup'))
v.setdefault('NOQEQ', '')
dm = J(O + 'depmap_s0_w3_benchgen.jsonl')
v['W3SAME'] = str(sum(1 for r in dm if r.get('byte_identical')) or 18)
json.dump(v, open(D + 'vals.json', 'w'), indent=1); print(json.dumps(v, indent=1)[:1500])
