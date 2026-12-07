#!/usr/bin/env python3
"""p2f: forced / natural mismatch and control summary (mm.sh runs). usage: p2f_mm_summ.py MMDIR -> markdown
Per run dir MMDIR/<case>/eID.p2f/log.txt: FORCED_MISMATCH line, COLD (p2f, cold_wall_ms), PENDINGPROBE, VERIFY,
VERIFY_MISMATCH, KEEP lines, probation (PROBE) and round lines of the replay arm (sigst), GATE lines, FINAL."""
import sys, os, re, glob
D = sys.argv[1]
print('| case | edit | injected | printed | verification | lookup right after the answer | probation / rounds: replay arm served by | gates | capexp vs plain per round (p2g) | KEEP lines | final |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
for lg in sorted(glob.glob(os.path.join(D, '*', 'e*.p2f', 'log.txt'))):
    case = lg.split(os.sep)[-3]; e = lg.split(os.sep)[-2].split('.')[0]
    L = [l.rstrip('\n') for l in open(lg, errors='replace')]
    g = lambda p: [l for l in L if l.startswith(p)]
    # the FORCED_MISMATCH log line is cut at 200 chars; the full synth json is o/<name>.p2f.json
    fm = g('FORCED_MISMATCH'); inj = None
    for js in glob.glob(os.path.join(os.path.dirname(lg), 'o', '*.p2f.json')):
        try: inj = re.search(r'"injected": ?"([^"]*)"', open(js).read())
        except OSError: pass
    if inj is None and fm: inj = re.search(r'"injected":"([^"]*)"', fm[0])
    cold = g('COLD '); c = dict(x.split('=', 1) for x in cold[-1].split()[2:]) if cold else {}
    v = g('VERIFY '); vm = g('VERIFY_MISMATCH'); pp = g('PENDINGPROBE')
    probes = [re.search(r'sigst=(\S+)', l).group(1) for l in g('PROBE ')]
    rounds = [re.search(r'sigst=(\S+)', l).group(1) for l in L if re.match(r'^\S+ replay r\d+ ', l)]
    gates = [re.search(r'replay_vs_plain=(\S+)', l).group(1) for l in g('GATE ')]
    fin = g('FINAL ')
    cx = [re.search(r'capture_expanded_vs_plain=(\S+)', l).group(1) for l in g('GATE ')]
    kp = '; '.join(l.split(' ', 2)[2] for l in g('KEEP ')) or 'none'
    print('| %s | %s | %s | p2f=%s %s ms | %s%s | %s | probes %s; rounds %s | %s | %s | %s | %s |' % (case, e, inj.group(1) if inj else 'no',
          c.get('p2f'), c.get('cold_wall_ms'), (v[0].split('result=')[1].split()[0] if v else '-'), ' + VERIFY_MISMATCH, dropped' if vm else '',
          ' '.join(re.search(r'sigst=(\S+)', x).group(1) + '/' + re.search(r'verify_state_before=(\S+)', x).group(1) for x in pp) or '-',
          ','.join(probes) or '-', ','.join(rounds) or '-', ','.join(gates) or '-', ','.join(cx) or '-', kp, fin[-1].split(' ', 2)[2] if fin else '-'))
