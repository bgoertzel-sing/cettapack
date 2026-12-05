#!/usr/bin/env python3
"""sc-fe Do 5: fast check verdict for every sc-inc edit script (bench/sc-inc/edits/*.json).
usage: fe_edits.py IMG WORKDIR FE_CHECK [WORKLOAD ...]  -> WORKDIR/verdicts.tsv
per workload: fe_check record + fe_base.py (routed flag from ROUTED: the v32 1a acceptance router table) once,
then per edit: edits.py apply -> fe_check check. Columns: workload id class op verdict reason check_ms base new kbs"""
import sys, os, json, glob, subprocess
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'sc-inc'))
import edits
ROUTED = {'direct', 'existential_residual', 'machine_failure_inversion', 'raveninduction',
          'raveninduction_implication_pettachainer', 's0_w3_benchgen', 'smokes', 'toothbrush', 's1_w4'}
def main():
    img, wd, fc = sys.argv[1:4]; ws = sys.argv[4:] or sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(H, '..', 'sc-inc', 'edits', '*.json')))
    os.makedirs(wd, exist_ok=True); out = open(os.path.join(wd, 'verdicts.tsv'), 'a')
    for w in ws:
        rec = os.path.join(wd, 'rec', w); os.makedirs(rec, exist_ok=True); prog = edits.X + w + '.metta'
        subprocess.run([fc, 'record', prog, rec], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable, os.path.join(H, 'fe_base.py'), prog, rec, '--img', img, '--routed', '1' if w in ROUTED else '0', '--fe-check', fc] + (['--capture', os.path.join(os.environ['BASECAP_DIR'], w + '.capture.out')] if os.environ.get('BASECAP_DIR') else []), check=True, stdout=subprocess.DEVNULL)
        ed = json.load(open(os.path.join(H, '..', 'sc-inc', 'edits', w + '.json')))['edits']
        for e in ed:
            if e['op'] == 'none': out.write('%s\t%d\t%s\tnone\t-\t%s\t-\t-\t-\t-\n' % (w, e['id'], e['class'], e.get('why', '').replace(' ', '_'))); continue
            ep = os.path.join(wd, 'e.metta'); edits.apply(w, e['id'], ep)
            r = subprocess.run([fc, 'check', rec, ep], capture_output=True, text=True, errors='replace').stdout.split()
            kv = dict(x.split('=', 1) for x in r[2:] if '=' in x)
            out.write('\t'.join([w, str(e['id']), e['class'], e['op'], r[1], kv['reason'], kv['ms'], kv['base'], kv['new'], kv['kbs']]) + '\n')
        out.flush(); print(w, 'done', flush=True)
if __name__ == '__main__': main()
