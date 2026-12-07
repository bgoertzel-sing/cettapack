#!/usr/bin/env python3
"""p2g tables (order Do 1-3) from p2g_chain.sh output dirs.
usage: p2g_table.py OUT_PREFIX CHAINDIR...   -> OUT_PREFIX.md, OUT_PREFIX.tsv (one row per measured version)
Working = the version's plain run (the background verification) exited 0 and its capture completed (rc 0) in the arm that
ran one (p2e capture or p2g background rebuild). Broken = covered by fe_check but the plain run exits non-zero (bK dirs).
Checks (printed, and the exit status is 1 if any fails): every P2F-served first answer verified EQ (0 wrong answers served),
every served replay round passed replay == plain, no HIT before EQ (no VIOLATION line; every PENDINGPROBE served the chainer
unless the state was already EQ), and the incremental gen_lazy identity (GENINC_IDENTITY SAME wherever it ran)."""
import sys, os, re, glob, statistics as st
outp, dirs = sys.argv[1], sys.argv[2:]
def kv(line):
    d = {}
    for t in line.split():
        if '=' in t: k, v = t.split('=', 1); d.setdefault(k, v)
    return d
def cold(logf):
    if not os.path.exists(logf): return None
    L = [l for l in open(logf, errors='replace') if l.startswith('COLD ')]
    return kv(L[-1]) if L else None
def lines(f, pre):
    return [l.rstrip('\n') for l in open(f, errors='replace') if l.startswith(pre)] if os.path.exists(f) else []
def med(x):
    x = [v for v in x if v is not None]; return st.median(x) if x else None
def fmt(v, d=0):
    if v is None: return '-'
    return ('%.' + str(d) + 'f') % v
W = {}   # warm.tsv rows
rows = []; brows = []; fails = []; gen = {}
for cd in dirs:
    w = None
    for l in open(os.path.join(cd, 'warm.tsv')) if os.path.exists(os.path.join(cd, 'warm.tsv')) else []:
        p = l.rstrip('\n').split('\t')
        if p[0] == 'workload': continue
        W[(p[0], p[1], p[2], p[3])] = (int(p[4]), p[6])
    if os.path.exists(os.path.join(cd, 'gen.tsv')):
        for l in list(open(os.path.join(cd, 'gen.tsv')))[1:]:
            p = l.rstrip('\n').split('\t'); w = p[0]; g = gen.setdefault(w, {})
            g[p[7]] = g.get(p[7], 0) + 1
    rl = lines(os.path.join(cd, 'run.log'), '')
    for l in rl:
        m = re.search(r' chain (\S+) K=', l)
        if m: w = m.group(1)
    vers = sorted({int(m.group(1)) for l in rl for m in [re.search(r' v(\d+) deleted=(\S+) \(form (\d+)\)', l)] if m})
    dels = {int(m.group(1)): (m.group(2), m.group(3)) for l in rl for m in [re.search(r' v(\d+) deleted=(\S+) \(form (\d+)\)', l)] if m}
    kinds = {}
    if os.path.exists(os.path.join(cd, 'gen.tsv')):
        for l in list(open(os.path.join(cd, 'gen.tsv')))[1:]:
            p = l.split('\t'); kinds[p[2]] = p[3]
    for k in vers:
        e = cold(os.path.join(cd, 'v%d.p2e' % k, 'log.txt')); g = cold(os.path.join(cd, 'v%d.p2g' % k, 'log.txt'))
        if g is None: fails.append('%s v%d: no p2g COLD line' % (w, k)); continue
        gl = os.path.join(cd, 'v%d.p2g' % k, 'log.txt'); vl = os.path.join(cd, 'v%d.p2g' % k, 'o', w + '.vlog')
        rb = kv((lines(vl, 'REBUILD ') or [''])[-1]); pu = kv((lines(vl, 'PUTREPLAY ') or [''])[-1])
        rounds = [l for l in lines(gl, w + ' replay r')]; hits = sum(1 for l in rounds if 'sigst=HIT' in l and 'HIT_UNVERIFIED' not in l)
        gates = lines(gl, 'GATE '); gpass = sum(1 for l in gates if 'replay_vs_plain=PASS' in l)
        probes = lines(gl, 'PROBE '); keep = [l for l in lines(gl, 'KEEP ')]
        viol = lines(gl, 'VIOLATION') + [l for l in lines(gl, 'PENDINGPROBE') if 'violation=YES' in l]
        pp = (lines(gl, 'PENDINGPROBE') or ['-'])[-1]; ppst = kv(pp).get('sigst', '-')
        gid = (lines(gl, 'GENINC_IDENTITY') or [''])[-1].split(' ')[2:3]; gid = gid[0] if gid else '-'
        fin = kv((lines(gl, 'FINAL ') or [''])[-1]).get('state', '-')
        if fin == 'chainer' and keep:
            m = re.search(r'KEEP \S+ (.*)$', keep[-1]); fin = 'chainer: ' + (m.group(1) if m else '?')
        working = g.get('plain_cold_rc') == '0' and (rb.get('capture_rc') == '0' or (e or {}).get('capture_rc') == '0')
        served = g.get('p2f') == 'yes'
        eq = g.get('verify_state') == 'EQ'
        if served and not eq: fails.append('%s v%d: P2F-served first answer verify=%s (wrong answer printed)' % (w, k, g.get('verify_state')))
        for l in gates:
            if 'replay_vs_plain=PASS' not in l:
                r = re.search(r' r(\d+) ', l).group(1); sst = [x for x in rounds if ' r%s ' % r in x]
                if sst and 'sigst=HIT' in sst[0]: fails.append('%s v%d: served replay round r%s != plain' % (w, k, r))
        if viol: fails.append('%s v%d: HIT before EQ: %s' % (w, k, viol[0][:120]))
        if gid not in ('-', 'SAME'): fails.append('%s v%d: GENINC_IDENTITY %s' % (w, k, gid))
        we = W.get((w, 'v%d' % k, 'p2e', 'capture_replay')); wp = W.get((w, 'v%d' % k, 'p2g', 'put_replay')); ws = W.get((w, 'v%d' % k, 'p2g', 'synth_replay'))
        nsha = lambda x: (re.search(r'nsha=(\S+)', x[1]).group(1) if x and 'nsha=' in x[1] else None)
        same_as_p2e = '-' if not (we and wp and nsha(we) and nsha(wp)) else ('yes' if nsha(we) == nsha(wp) else 'no')
        ef = int(e['cold_wall_ms']) if e else None; gf = int(g['cold_wall_ms'])
        rows.append(dict(w=w, v=k, form=dels[k][1], kind=kinds.get(dels[k][1], '?'), working='yes' if working else 'NO', path='P2F' if served else 'P2E(%s)' % g.get('p2f_why', '?'),
            p2e_first=ef, p2g_first=gf, ratio=(ef / gf if ef else None), eq='EQ' if eq else g.get('verify_state'),
            rebuild=rb.get('result', '-'), put=pu.get('src', '-'), warm_p2e=we[0] if we else None, warm_put=wp[0] if wp else None,
            warm_synth=ws[0] if ws else None, put_vs_p2e=(wp[0] / we[0] if we and wp else None), put_eq_p2e_replay=same_as_p2e,
            rounds='%d/%d' % (hits, len(rounds)), gates='%d/%d' % (gpass, len(gates)), final=fin, probe=ppst, gen_ms=int(g.get('gen_ms', 0)), geninc=g.get('gen_inc', '-'), gid=gid,
            answer_run_ms=int(g.get('answer_run_ms', 0) or 0), synth=g.get('synth', '-'), rebuild_ms=rb.get('capture_ms', '-'), capw=rb.get('capw_lines', '-'), scapw=rb.get('synth_capw_lines', '-')))
    for bd in sorted(glob.glob(os.path.join(cd, 'b*.p2g'))):
        i = os.path.basename(bd)[1:-4]; e = cold(os.path.join(cd, 'b%s.p2e' % i, 'log.txt')); g = cold(bd + '/log.txt')
        if not g: continue
        if g.get('p2f') == 'yes' and g.get('verify_state') != 'EQ': fails.append('%s b%s: P2F-served broken-program answer verify=%s' % (w, i, g.get('verify_state')))
        brows.append(dict(w=w, form=i, kind=kinds.get(i, '?'), p2e_first=int(e['cold_wall_ms']) if e else None, p2g_first=int(g['cold_wall_ms']), path='P2F' if g.get('p2f') == 'yes' else 'P2E',
                          plain_rc=g.get('plain_cold_rc'), p2e_cap_rc=(e or {}).get('capture_rc', '-'), p2e_state=(e or {}).get('verify_state', '-'), p2g_state=g.get('verify_state')))
O = []
O.append('## Working covered edits (lineage: each version answered from the previous version\'s stored capture)\n')
O.append('First answer = COLD cold_wall_ms (key miss to printed answer). Warm = median of 3 runs of the replay a HIT serves: P2E\'s capture-built replay, P2G\'s put replay (rebuilt from the version\'s full capture when rebuild=ok), and the synthesized answer replay (what P2F stored and served). put==P2E: the put replay equals P2E\'s replay byte for byte once each run\'s state dir is normalized.\n')
O.append('| program | v | deleted form | working | P2G path | P2E first ms | P2G first ms | ratio | first==plain | rebuild | put | warm P2E ms | warm put ms | put/P2E | put==P2E replay | warm synth ms | rounds HIT | gates PASS | FINAL | probe after answer | gen ms (inc) | gen identity |')
O.append('|' + '---|' * 22)
for r in rows:
    O.append('| %s | v%d | %s %s | %s | %s | %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %d (%s) | %s |' % (r['w'], r['v'], r['form'], r['kind'], r['working'], r['path'], fmt(r['p2e_first']), r['p2g_first'], fmt(r['ratio'], 1) + ('x' if r['ratio'] else ''), r['eq'], r['rebuild'], r['put'], fmt(r['warm_p2e']), fmt(r['warm_put']), fmt(r['put_vs_p2e'], 2), r['put_eq_p2e_replay'], fmt(r['warm_synth']), r['rounds'], r['gates'], r['final'], r['probe'], r['gen_ms'], r['geninc'], r['gid']))
O.append('\n### Per program (working covered edits only)\n')
O.append('| program | versions | P2F-served | P2E first median ms | P2G first median ms | median ratio | warm put/P2E median | worst put/P2E | routing after EQ (rounds measured) | first==plain |')
O.append('|---|---|---|---|---|---|---|---|---|---|')
tot = dict(n=0, served=0)
for w in sorted({r['w'] for r in rows}):
    R = [r for r in rows if r['w'] == w and r['working'] == 'yes']
    if not R: O.append('| %s | 0 | - | - | - | - | - | - | - | - |' % w); continue
    tot['n'] += len(R); tot['served'] += sum(1 for r in R if r['path'] == 'P2F')
    rr = [r['ratio'] for r in R if r['ratio']]; pv = [r['put_vs_p2e'] for r in R if r['put_vs_p2e']]
    ro = [r for r in R if r['final'] == 'routed']; ok = all(r['rounds'].split('/')[0] == r['rounds'].split('/')[1] for r in ro)
    kc = sum(1 for r in R if 'cost' in r['final']); kn = sum(1 for r in R if 'no native' in r['final']); co = sum(1 for r in R if r['final'] == 'cold_only')
    allhit = ('cold path only (w4: no warm rounds)' if co == len(R) else '%d routed%s, %d kept by the cost gate, %d no native answer possible' % (len(ro), ' (HIT in every round)' if ok else ' (NOT all rounds HIT)', kc, kn))
    O.append('| %s | %d | %d | %s | %s | %s | %s | %s | %s | %d/%d |' % (w, len(R), sum(1 for r in R if r['path'] == 'P2F'), fmt(med([r['p2e_first'] for r in R])), fmt(med([r['p2g_first'] for r in R])), fmt(med(rr), 1) + 'x' if rr else '-', fmt(med(pv), 2) if pv else '-', fmt(max(pv), 2) if pv else '-', allhit, sum(1 for r in R if r['eq'] == 'EQ'), len(R)))
nw = sum(1 for r in rows if r['working'] != 'yes')
O.append('\nall: %d working covered edits measured (%d P2F-served); %d versions not classified working (listed above with working=NO)' % (tot['n'], tot['served'], nw))
O.append('\n## Broken-program edits (covered by fe_check, the plain run exits non-zero: the program\'s own test fails). Not speedups on working programs.\n')
O.append('| program | deleted form | plain rc | P2E capture rc | P2E state | P2E first ms | P2G path | P2G first ms | ratio | P2G state |')
O.append('|---|---|---|---|---|---|---|---|---|---|')
for b in brows:
    O.append('| %s | %s %s | %s | %s | %s | %s | %s | %d | %s | %s |' % (b['w'], b['form'], b['kind'], b['plain_rc'], b['p2e_cap_rc'], b['p2e_state'], fmt(b['p2e_first']), b['path'], b['p2g_first'], fmt(b['p2e_first'] / b['p2g_first'], 1) + 'x' if b['p2e_first'] else '-', b['p2g_state']))
O.append('\n## Candidates tried by the rule (gen.tsv verdicts)\n')
O.append('| program | ' + ' | '.join(['working', 'working_unchecked', 'broken', 'reject_not_covered']) + ' |')
O.append('|---|---|---|---|---|')
for w, g in sorted(gen.items()): O.append('| %s | %s |' % (w, ' | '.join(str(g.get(k, 0)) for k in ['working', 'working_unchecked', 'broken', 'reject_not_covered'])))
O.append('\nchecks: ' + ('OK' if not fails else 'FAIL'))
for f in fails: O.append('- ' + f)
open(outp + '.md', 'w').write('\n'.join(O) + '\n')
K = list(rows[0].keys()) if rows else []
with open(outp + '.tsv', 'w') as t:
    t.write('\t'.join(K) + '\n')
    for r in rows: t.write('\t'.join(str(r[k]) for k in K) + '\n')
print('\n'.join(O[-(len(fails) + 1):])); sys.exit(1 if fails else 0)
