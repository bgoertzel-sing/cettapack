#!/usr/bin/env python3
# fill PROTO / PROTOSHORT / W3X / W4X in vals.json from out/proto.jsonl, out/cappart_s1_w4.jsonl, out/tables.md (lane-X)
import json, os, re, statistics as st
O = '/hive/protomega2/work/scinc-wt/bench/sc-inc/out/'; D = '/hive/protomega2/work/tmp/scinc/doc/'
v = json.load(open(D + 'vals.json'))
P = list({r['id']: r for r in (json.loads(l) for l in open(O + 'proto.jsonl'))}.values())   # last run per edit wins (7, 8, 0, 1 re-run with load waits excluded)
ed = json.load(open('/hive/protomega2/work/scinc-wt/bench/sc-inc/edits/s0_w3_benchgen.json'))['edits']
rows = ['| edit | class | memo misses | common (export+proofs+gen) ms | full capture ms | partial cap ms | replay bytes | byte-equal |', '|---|---|---|---|---|---|---|---|']
for r in P:
    rows.append('| %d | %s | %d | %d | %d | %d | %s | %s |' % (r['id'], ed[r['id']]['class'], r['memo_miss'], r['common_ms'], r['full_capture_ms'], r['partial_ms'], r.get('replay_bytes', '-'), r['byte_equal']))
ok = sum(1 for r in P if r['byte_equal']); n = len(P)
fm = st.median(r['full_capture_ms'] for r in P); pm = st.median(r['partial_ms'] for r in P); cm = st.median(r['common_ms'] for r in P)
v['PROTO'] = ('proto.py, on w3 (3957 static forms), with the committed fact_add and tv edits %s. The memo is built from the unedited '
  'file\'s 1a capture: form sha256 -> cap line. For each edit, the common part (export, proofs, gen_lazy) runs once. The full path then runs '
  'the 1a cold capture of the edited file and mk_replay. The partial path looks up every static compileadd in the '
  'memo, compiles each miss alone after the preamble (one short chainer run), and runs mk_replay on the result. '
  'The two replay files are compared byte for byte. The guard (set-specializing-predicate anywhere, or a miss that '
  'cannot be compiled alone) would refuse and fall back to the full path; it did not fire.\n\n' % ', '.join(str(r['id']) for r in P)
  + '\n'.join(rows) + '\n\nResult: %d/%d replay files byte-equal. Capture step: median %.1f s full vs %.2f s partial; '
  'common part %.1f s in both. The prototype is a script in bench/sc-inc, not wired into the router, and its memo '
  'key is the form text alone (one chainer image). The build plan adds the image id, preamble id and KB to the key.' % (ok, n, fm / 1000, pm / 1000, cm / 1000))
v['W3FULLM'] = 'median %.0f s (%d edits, load1 about 8)' % (fm / 1000, n)
v['PROTOSHORT'] = '%d/%d memo-built replay files byte-equal to the 1a cold path; capture step %.0f s -> %.2f s (median).' % (ok, n, fm / 1000, pm / 1000)
T = open(O + 'tables.md').read()
def row(k):
    m = re.search(r'^\| %s \|(.*)$' % k, T.split('Table 2')[1], re.M); return [c.strip() for c in m.group(1).split('|')]
w3 = row('w3'); w4 = row('w4')
v['W3X'] = 'about %.0f s to %.1f s (%s)' % (float(w3[5]) / 1000, float(w3[6]) / 1000, w3[7]) if w3[6] != 'not run' else 'not measured'
v['W4X'] = 'about %.0f min to %.0f s (%s)' % (float(w4[5]) / 60000, float(w4[6]) / 1000, w4[7]) if w4[6] != 'not run' else 'about 31 min to about 15 s (partial cap not yet timed)'
json.dump(v, open(D + 'vals.json', 'w'), indent=1); print(v['PROTOSHORT'], '|', v['W3X'], '|', v['W4X'])
