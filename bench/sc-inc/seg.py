#!/usr/bin/env python3
"""sc-inc: split an export (kb.dag + kb.map from export_kb3) into per-query segments, ids made segment-relative.
ids.clear() runs per query in export_kb3, so a query's nodes never reference another query's nodes and its
segment is a contiguous id range. Segment q = ids (end of q-1, max answer id of q]; nodes after a query's last
root (dead ends) fall into the next segment. A segment's relative text is what a partial recompile would have
to reproduce; reuse = copy it and add the new offset to every id.
usage: seg.py DAG MAP  -> prints per segment: qi start end sha"""
import sys, hashlib
IDF = {'L': lambda f: [1], 'G': lambda f: [1, 3], 'P': lambda f: [1, 2, 3]}
def idpos(f):
    op = f[0]
    if op in IDF: return IDF[op](f)
    if op in ('A', 'B', 'O', 'R', 'X'): return [1] + list(range(3, 3 + int(f[2])))
    if op in ('M', 'C', 'V', 'W'): return [1, 2]
    raise ValueError('unknown op ' + op)
def load(dag, mp):
    L = open(dag).read().split('\n'); n = int(L[0].split()[1]); nodes = L[1:1 + n]
    Q = [l for l in L[1 + n:] if l.startswith('Q ')]
    M = open(mp).read().split('\n')
    mnode = {}; mq = {}
    for l in M:
        if not l: continue
        if l.startswith('Q '): mq[int(l.split()[1])] = l
        else: i = int(l.split(' ', 1)[0]); mnode[i] = l.split(' ', 1)[1]
    return nodes, Q, mnode, mq
def rel(line, off):
    f = line.split(' ')
    for p in idpos(f): f[p] = str(int(f[p]) - off)
    return ' '.join(f)
def segments(dag, mp, starts=None):
    """starts: {qi: first node id} from the instrumented exporter (exact); else inferred from the answer roots"""
    nodes, Q, mnode, mq = load(dag, mp); out = []; start = 0
    for k, ql in enumerate(Q):
        f = ql.split(); qi = int(f[1]); ans = [int(x) for x in f[3:]]
        if starts is not None: start = starts[qi]; end = starts.get(qi + 1, len(nodes))
        else: end = max(ans + [start - 1]) + 1
        txt = [rel(nodes[i], start) for i in range(start, end)]
        txt += ['%d %s' % (i - start, mnode.get(i, '')) for i in range(start, end)]
        txt += ['Q %d %s' % (len(ans), ' '.join(str(a - start) for a in ans)), mq.get(qi, '')]
        b = '\n'.join(txt).encode()
        out.append(dict(qi=qi, start=start, end=end, sha=hashlib.sha256(b).hexdigest()[:16], bytes=len(b),
                        names=sorted({mnode.get(i, '').split(' = ')[0] for i in range(start, end)})))
        start = end
    tail = len(nodes) - (start if starts is None else len(nodes))
    return out, tail
if __name__ == '__main__':
    s, tail = segments(sys.argv[1], sys.argv[2])
    for x in s: print(x['qi'], x['start'], x['end'], x['sha'], x['bytes'])
    print('tail', tail)
