#!/usr/bin/env python3
"""p3a_vs_table.py -- Vs (certificate check time) per workload against the chainer time of the same workload.
usage: p3a_vs_table.py RUN_DIR... > table.md
From each router run's log.txt: per program the P3A_CERT line (emit and replay wall ms of the background job at nice 19,
and the replayer's own ms) and the median of the plain (chainer) round times (NAME plain rN ... ms=). Vs is the replay:
the independent check of the certificate (process wall, Python start included); emit is shown beside it."""
import sys, os, re, statistics
rows = []
for run in sys.argv[1:]:
    log = open(os.path.join(run, 'log.txt')).read().split('\n')
    names = []
    for l in log:
        m = re.match(r'^P3A_CERT (\S+) emit=(\S+) replay=(\S+) emit_wall_ms=(\d+) replay_wall_ms=(\d+) \| (.*?) \| (.*)$', l)
        if m and m.group(1) not in names:
            names.append(m.group(1))
            pl = [int(x.group(1)) for x in (re.match(r'^%s plain r\d+ rc=\S+ ms=(\d+)' % re.escape(m.group(1)), y) for y in log) if x]
            cold = next((y for y in log if y.startswith('COLD %s ' % m.group(1))), '')
            pc = re.search(r'plain_cold_ms=(\d+)', cold)
            chain = statistics.median(pl) if pl else (int(pc.group(1)) if pc else None)
            ri = re.search(r'P3A_REPLAY \S+ answers=(\d+) nodes=(\d+) ms=([0-9.]+)', m.group(7))
            rows.append(dict(run=os.path.basename(run.rstrip('/')), name=m.group(1), verdict=m.group(3), emit=int(m.group(4)), replay=int(m.group(5)),
                             internal=float(ri.group(3)) if ri else None, answers=int(ri.group(1)) if ri else 0, nodes=int(ri.group(2)) if ri else 0,
                             chain=chain, chain_src='median plain rounds' if pl else 'plain_cold_ms'))
print('| run | workload | answers | nodes | replay verdict | Vs replay wall ms | replayer own ms | emit wall ms | chainer ms | Vs / chainer |')
print('|---|---|---|---|---|---|---|---|---|---|')
for r in rows:
    print('| %s | %s | %d | %d | %s | %d | %s | %d | %s | %s |' % (r['run'], r['name'], r['answers'], r['nodes'], r['verdict'], r['replay'], '%.1f' % r['internal'] if r['internal'] is not None else '-',
          r['emit'], '%.0f' % r['chain'] if r['chain'] is not None else '-', '%.3f' % (r['replay'] / r['chain']) if r['chain'] else '-'))
ok = [r for r in rows if r['chain']]
over = [r for r in ok if r['replay'] > r['chain']]
print()
print('VS_SUMMARY workloads=%d with_chainer_time=%d Vs_le_chainer=%d Vs_gt_chainer=%d sum_Vs_ms=%d sum_chainer_ms=%.0f sum_ratio=%.4f max_ratio=%.4f' % (
    len(rows), len(ok), len(ok) - len(over), len(over), sum(r['replay'] for r in ok), sum(r['chain'] for r in ok),
    sum(r['replay'] for r in ok) / max(1, sum(r['chain'] for r in ok)), max([r['replay'] / r['chain'] for r in ok] or [0])))
for r in over: print('VS_OVER', r['name'], r['replay'], r['chain'])
