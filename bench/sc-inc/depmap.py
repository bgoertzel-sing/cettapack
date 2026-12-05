#!/usr/bin/env python3
"""sc-inc Do 1/3: measured dependency map. For each edit of WORKLOAD: apply it, run the full export
(export_kb3.py, the reference), split base and edited exports into per-query segments (seg.py) and report
which segments changed byte-wise after relocation, plus full export time.
usage: depmap.py WORKLOAD [IDS..]  -> out/depmap_WORKLOAD.jsonl (one line per edit) + summary on stdout
env: SCINC_TMP (scratch dir), EXP (exporter, default bench/s1/kernel/export_kb3.py)"""
import sys, os, json, time, subprocess, hashlib
from edits import apply, H
from forms import X
import seg
ROOT = os.path.abspath(os.path.join(H, '..', '..'))
EXP0 = os.path.join(ROOT, 'bench/s1/kernel/export_kb3.py')
EXP = os.path.join(os.environ.get('SCINC_TMP', '/hive/protomega2/work/tmp/scinc/dm'), 'export_kb3_seg.py')
T = os.environ.get('SCINC_TMP', '/hive/protomega2/work/tmp/scinc/dm')
def export(src, pre, exp=None):
    t0 = time.time()
    with open(pre + '.dag', 'w') as o:
        r = subprocess.run([sys.executable, exp or EXP, src, pre + '.map'], stdout=o, stderr=subprocess.PIPE, timeout=3600)
    ms = (time.time() - t0) * 1000
    err = r.stderr.decode(); st = {}
    for l in err.split('\n'):
        if l.startswith('SEGSTART '): q, n = l.split()[1:]; st[int(q)] = int(n)
    json.dump(st, open(pre + '.starts', 'w'))
    return r.returncode, ms, err[-300:]
def starts(pre): return {int(k): v for k, v in json.load(open(pre + '.starts')).items()}
def fh(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
if __name__ == '__main__':
    w = sys.argv[1]; os.makedirs(T, exist_ok=True); os.makedirs(os.path.join(H, 'out'), exist_ok=True)
    subprocess.run([sys.executable, os.path.join(H, 'mkseg_exporter.py'), EXP], check=True)
    base = os.path.join(T, w + '.base')
    if not os.path.exists(base + '.dag') or os.path.getsize(base + '.dag') == 0:
        rc, ms, err = export(X + w + '.metta', base); assert rc == 0, err
        rc0, _, _ = export(X + w + '.metta', base + '.orig', EXP0)
        assert fh(base + '.dag') == fh(base + '.orig.dag') and fh(base + '.map') == fh(base + '.orig.map'), 'instrumented exporter output differs'
        json.dump({'ms': ms}, open(base + '.json', 'w'))
    bms = json.load(open(base + '.json'))['ms']
    bs, btail = seg.segments(base + '.dag', base + '.map', starts(base))
    ed = json.load(open(os.path.join(H, 'edits', w + '.json')))['edits']
    ids = [int(x) for x in sys.argv[2:]] or range(len(ed))
    out = open(os.path.join(H, 'out', 'depmap_%s.jsonl' % w), 'a')
    for i in ids:
        e = ed[i]
        if e['op'] == 'none': continue
        src = os.path.join(T, '%s.e%d.metta' % (w, i)); apply(w, i, src)
        pre = os.path.join(T, '%s.e%d' % (w, i)); rc, ms, err = export(src, pre)
        rec = dict(workload=w, id=i, cls=e['class'], op=e['op'], rc=rc, full_ms=round(ms, 1), base_ms=round(bms, 1))
        if rc == 0:
            es, etail = seg.segments(pre + '.dag', pre + '.map', starts(pre))
            bq = {s['qi']: s for s in bs}; eq = {s['qi']: s for s in es}
            ch = [q for q in eq if q not in bq or bq[q]['sha'] != eq[q]['sha']]
            rec.update(n_seg=len(es), changed=ch, removed=[q for q in bq if q not in eq],
                       nodes_base=bs[-1]['end'] if bs else 0, nodes_edit=es[-1]['end'] if es else 0,
                       changed_nodes=sum(eq[q]['end'] - eq[q]['start'] for q in ch),
                       tail=(btail, etail), dag_same=fh(pre + '.dag') == fh(base + '.dag'), map_same=fh(pre + '.map') == fh(base + '.map'))
        else: rec['err'] = err
        out.write(json.dumps(rec) + '\n'); out.flush()
        print(i, e['class'], rc, 'full_ms=%.0f' % ms, 'changed=%s/%s' % (len(rec.get('changed', [])), rec.get('n_seg')), 'nodes %s->%s' % (rec.get('nodes_base'), rec.get('nodes_edit')))
        for f in ('.metta', '.dag', '.map', '.starts'):
            try: os.remove(pre + f) if f != '.metta' or True else None
            except OSError: pass
