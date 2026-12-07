#!/usr/bin/env python3
"""p2f: tables from p2f_edits.sh runs. usage: p2f_edit_table.py VERDICTS_TSV OUTDIR... -> markdown on stdout, per-edit TSV
(OUTDIR/../p2f_edits.tsv if P2F_TSV unset). Per edit ID of workload W (OUTDIR/eID.{p2e,p2f}/log.txt):
  first-answer time = COLD cold_wall_ms (key miss to the printed answer), both arms; CPU before the answer = fg_cpu_ms
  skipped capture   = p2f arm COLD p2f=yes (no capture run, capture_ms=0)
  verification      = p2f arm VERIFY result and verify_state; PENDINGPROBE (lookup right after the answer) must not HIT
  answer correct    = p2f arm's printed output (o/W.cold.out) and rc == the p2e arm's plain run (o/W.coldplain.out, rc),
                      an independent check of the first answer next to the arm's own background verification
  synth exact       = p2f arm's synthesized (cap J ..) lines == the p2e arm's real capture's (only when that capture
                      exited 0 and mk_replay accepted it; an aborted capture prints no tag lines after the abort)
  replay exact      = p2f arm's replay file == the replay the p2e arm built from the real capture (same condition)"""
import sys, os, re, json, statistics as st, collections
V = {}
for l in open(sys.argv[1]):
    r = l.rstrip('\n').split('\t'); V[(r[0], int(r[1]))] = (r[2], r[4], r[5])
def kv(line): return dict(x.split('=', 1) for x in line.split() if '=' in x)
def cold(p):
    if not os.path.exists(p): return None
    L = [l for l in open(p, errors='replace') if l.startswith('COLD ')]
    return kv(L[-1]) if L else None
def grepl(p, pre): return [l.rstrip('\n') for l in open(p, errors='replace') if l.startswith(pre)] if os.path.exists(p) else []
def tags(p):
    T = collections.Counter()
    if not os.path.exists(p): return T
    for l in open(p, 'rb'):
        if re.match(rb'^\((cap|capq|capqc|capw|capw-end) ', l): T[l.rstrip(b'\n')] += 1
    return T
rows = []
for d in sys.argv[2:]:
    W = None
    for l in open(os.path.join(d, 'run.log')):
        m = re.search(r' base (\S+) head=', l)
        if m: W = m.group(1)
    ids = sorted({int(m.group(1)) for f in os.listdir(d) for m in [re.match(r'^e(\d+)\.(p2e|p2f)$', f)] if m})
    for i in ids:
        e = cold(os.path.join(d, 'e%d.p2e' % i, 'log.txt')); f = cold(os.path.join(d, 'e%d.p2f' % i, 'log.txt'))
        if not f: continue
        e = e or {}   # p2f arm only (w4: the capture arm ran on a subset)
        cls, v2, v2why = V.get((W, i), ('?', '?', '?'))
        fl = os.path.join(d, 'e%d.p2f' % i, 'log.txt')
        pp = grepl(fl, 'PENDINGPROBE'); vf = grepl(fl, 'VERIFY ') + grepl(os.path.join(d, 'e%d.p2f' % i, 'o', W + '.vlog'), 'VERIFY ')
        fe = open(os.path.join(d, 'e%d.p2f' % i, 'o', W + '.fecheck')).read().split() if os.path.exists(os.path.join(d, 'e%d.p2f' % i, 'o', W + '.fecheck')) else ['-', '-']
        po = os.path.join(d, 'e%d.p2f' % i, 'o', W + '.cold.out'); pl = os.path.join(d, 'e%d.p2e' % i, 'o', W + '.coldplain.out')
        ok = None
        if os.path.exists(po) and os.path.exists(pl):
            ok = open(po, 'rb').read() == open(pl, 'rb').read() and f.get('answer_rc', f.get('capture_rc')) == e.get('plain_cold_rc') if f.get('p2f') == 'yes' else open(po, 'rb').read() == open(pl, 'rb').read()
        elif os.path.exists(po) and f.get('verify_state') in ('EQ', 'MISMATCH'):
            ok = f.get('verify_state') == 'EQ'   # no capture arm: the arm's own verification against its plain run
        sx = '-'; rx = '-'
        if f.get('p2f') == 'yes' and e.get('capture_rc') == '0' and e.get('mkreplay_rc') == '0':
            a = tags(os.path.join(d, 'e%d.p2f' % i, 'o', W + '.synth.out')); b = tags(os.path.join(d, 'e%d.p2e' % i, 'o', W + '.capture.out'))
            ca = collections.Counter({k: v for k, v in a.items() if k.startswith(b'(cap ')}); cb = collections.Counter({k: v for k, v in b.items() if k.startswith(b'(cap ')})
            sx = 'EQ' if ca == cb else 'DIFF(%d/%d)' % (sum((ca & cb).values()), sum(cb.values()))
            ra, rb = os.path.join(d, 'e%d.p2f' % i, 'x', 'acc_%s.replay.metta' % W), os.path.join(d, 'e%d.p2e' % i, 'x', 'acc_%s.replay.metta' % W)
            if not os.path.exists(ra): ra = os.path.join(d, 'e%d.p2f' % i, 'o', '%s.dropped.replay.metta' % W)   # moved aside on a mismatch
            if os.path.exists(ra) and os.path.exists(rb): rx = 'EQ' if open(ra, 'rb').read() == open(rb, 'rb').read() else 'DIFF'
        try: sj = json.loads(f.get('synth', '{}')) if f.get('synth', '-') != '-' else {}
        except ValueError: sj = {}
        rows.append(dict(set=W, id=i, cls=cls, v2=v2, fe=fe[1] if len(fe) > 1 else '-', fe_reason=(re.search(r'reason=(\S+)', ' '.join(fe)) or [None, '-'])[1],
                         p2f=f.get('p2f'), why=f.get('p2f_why'), p2e_ms=int(e['cold_wall_ms']) if e else None, p2f_ms=int(f['cold_wall_ms']),
                         p2e_cpu=int(e['fg_cpu_ms']) if e else None, p2f_cpu=int(f['fg_cpu_ms']), p2e_cap_rc=e.get('capture_rc'), p2e_vs=e.get('verify_state'),
                         vs=f.get('verify_state'), verify=';'.join(x.split('result=')[1].split()[0] for x in vf if 'result=' in x)[:40] or '-',
                         probe=';'.join(re.search(r'sigst=(\S+)', x).group(1) for x in pp) or '-', viol=any('violation=YES' in x for x in pp),
                         correct=ok, synth=sx, replay=rx, hit=sj.get('hit'), tvpatch=sj.get('tvpatch'), compile=sj.get('compile'), compile_ms=sj.get('compile_ms'),
                         q_unmatched=sj.get('q_unmatched'), w_dropped=sj.get('w_dropped'),
                         fe_ms=int(f.get('fe_ms', 0)), synth_ms=int(f.get('synth_ms', 0)), ans_ms=int(f.get('answer_run_ms', 0)), key_ms=int(f.get('key_miss_ms', 0)),
                         gen_ms=int(f.get('gen_ms', 0)) + int(f.get('proofs_ms', 0)), mk_ms=int(f.get('mkreplay_ms', 0)), vdone=f.get('verify_done_ms')))
K = list(rows[0].keys()) if rows else []
tsv = os.environ.get('P2F_TSV') or os.path.join(os.path.dirname(os.path.abspath(sys.argv[2])), 'p2f_edits.tsv')
open(tsv, 'w').write('\t'.join(K) + '\n' + ''.join('\t'.join(str(r[k]) for k in K) + '\n' for r in rows))
def md(x): return '%d' % st.median(x) if x else '-'
def mx(x): return '%d' % max(x) if x else '-'
print('## Covered edits (fe_check covered): first-answer time, P2E cold path vs P2F (ms, key miss to printed answer)\n')
print('| set | covered | took P2F path | P2E median | P2E worst | P2F median | P2F worst | median ratio | CPU before answer P2E / P2F (median ms) | verify EQ | first answer == plain | HIT before EQ |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|')
S = collections.OrderedDict()
for r in rows: S.setdefault(r['set'], []).append(r)
tot = collections.Counter()
for w, rs in S.items():
    c = [r for r in rs if r['fe'] == 'covered']
    if not c: continue
    y = [r for r in c if r['p2f'] == 'yes']
    pe = [r['p2e_ms'] for r in c if r['p2e_ms'] is not None]; pf = [r['p2f_ms'] for r in c]
    rat = st.median([r['p2e_ms'] / max(r['p2f_ms'], 1) for r in c if r['p2e_ms'] is not None] or [0])
    print('| %s | %d | %d | %s | %s | %s | %s | %.1fx | %s / %s | %d/%d | %d/%d | %d |' % (w + ('' if len(pe) == len(c) else ' (capture arm on %d)' % len(pe)), len(c), len(y), md(pe), mx(pe), md(pf), mx(pf), rat,
          md([r['p2e_cpu'] for r in c if r['p2e_cpu'] is not None]), md([r['p2f_cpu'] for r in c]),
          sum(r['vs'] == 'EQ' for r in y), len(y), sum(r['correct'] is True for r in c), len(c), sum(r['viol'] or 'HIT' in r['probe'] for r in c)))
    tot['c'] += len(c); tot['y'] += len(y); tot['eq'] += sum(r['vs'] == 'EQ' for r in y); tot['ok'] += sum(r['correct'] is True for r in c)
    tot['hit'] += sum(r['viol'] or 'HIT' in r['probe'] for r in c)
print('\nall sets: covered %(c)d, took the P2F path (capture skipped) %(y)d, verification EQ %(eq)d, first answer == plain %(ok)d, HIT before EQ %(hit)d' % tot)
print('\n## Not covered (or no P2F path): P2E router vs P2F router (flag on; goes the P2E cold path), first-answer ms\n')
print('| set | edits | P2E median | P2E worst | P2F-router median | P2F-router worst | median of per-edit ratio P2F/P2E | answers == plain |')
print('|---|---|---|---|---|---|---|---|')
for w, rs in S.items():
    n = [r for r in rs if r['fe'] != 'covered' and r['p2e_ms'] is not None]
    if not n: continue
    print('| %s | %d | %s | %s | %s | %s | %.3f | %d/%d |' % (w, len(n), md([r['p2e_ms'] for r in n]), mx([r['p2e_ms'] for r in n]), md([r['p2f_ms'] for r in n]), mx([r['p2f_ms'] for r in n]),
          st.median([r['p2f_ms'] / max(r['p2e_ms'], 1) for r in n]), sum(r['correct'] is True for r in n), len(n)))
print('\n## P2F path steps (covered edits that took it): medians in ms\n')
print('| set | n | key+export | fe_check | proofs+gen_lazy | synth | mk_replay | replay run (answer) | first answer | cap hit / tvpatch / compile | unmatched queries | writer lines dropped | cap lines == real capture | replay == capture-built replay |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for w, rs in S.items():
    y = [r for r in rs if r['p2f'] == 'yes']
    if not y: continue
    print('| %s | %d | %s | %s | %s | %s | %s | %s | %s | %d / %d / %d | %d | %d | %s | %s |' % (w, len(y), md([r['key_ms'] for r in y]), md([r['fe_ms'] for r in y]), md([r['gen_ms'] for r in y]),
          md([r['synth_ms'] for r in y]), md([r['mk_ms'] for r in y]), md([r['ans_ms'] for r in y]), md([r['p2f_ms'] for r in y]),
          sum(r['hit'] or 0 for r in y), sum(r['tvpatch'] or 0 for r in y), sum(r['compile'] or 0 for r in y), sum(r['q_unmatched'] or 0 for r in y),
          sum(r['w_dropped'] or 0 for r in y), '%d EQ / %d compared' % (sum(r['synth'] == 'EQ' for r in y), sum(r['synth'] != '-' for r in y)),
          '%d EQ / %d compared' % (sum(r['replay'] == 'EQ' for r in y), sum(r['replay'] != '-' for r in y))))
bad = [r for r in rows if r['correct'] is False or r['viol'] or (r['p2f'] == 'yes' and r['vs'] != 'EQ')]
print('\nrows needing attention: %d' % len(bad))
for r in bad: print('-', r['set'], r['id'], r['cls'], 'p2f=%s vs=%s verify=%s correct=%s probe=%s' % (r['p2f'], r['vs'], r['verify'], r['correct'], r['probe']))
dis = [r for r in rows if r['v2'] != '?' and (r['v2'] == 'covered') != (r['fe'] == 'covered')]
print('\nfe_check verdict differs from v2 verdicts_r2.tsv: %d' % len(dis))
for r in dis: print('-', r['set'], r['id'], 'v2=%s here=%s %s' % (r['v2'], r['fe'], r['fe_reason']))
