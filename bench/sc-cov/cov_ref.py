#!/usr/bin/env python3
"""cov_ref.py mk IN.metta OUT.metta   : every query form (covlib) becomes !(let $covr (collapse Q) (COVREF "id" $covr))
                                        in place, so each query runs on the KB at its own position (one chainer run).
   cov_ref.py parse STDOUT OUT.json   : {id: [[stmt, [s, c], ...], ...]} = the chainer's printed answers per query
                                        (every (: prf stmt tv) of the collapse; STV doubles as printed, CTV = 2 STVs)."""
import sys, os, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from covlib import queries, tok, parse, S, tops, classify
def stem_of(fn):
    s = os.path.basename(fn)[:-6]
    return s[5:] if s.startswith('test_') else s
def mk(inp, out, stem=None):
    t = open(inp, errors='replace').read(); qs, _ = queries(t, stem or stem_of(inp)); o = []; p = 0
    # other top-level !(test A E) forms: A still runs (same effects), but a failing assertion must not end the run
    # (a failing test exits the chainer, so later queries would print nothing: forward_incremental_base_rates)
    qst = set(q[4] for q in qs); ed = [(q[4], q[5], '!(let $covr (collapse %s) (COVREF "%s" $covr))' % (q[6], q[0])) for q in qs]
    for st, en, tx in tops(t):
        if st in qst or not tx.startswith('!'): continue
        f = [x for x in parse(tok(tx)) if isinstance(x, list)]
        if f and len(f[0]) == 3 and f[0][0] == 'test': ed.append((st, en, '!(let $covt %s (COVTEST))' % S(f[0][1])))
    for (st, en, rep) in sorted(ed):
        o.append(t[p:st]); o.append(rep); p = en
    o.append(t[p:]); open(out, 'w').write(''.join(o)); return len(qs)
def stvs(x):
    if isinstance(x, list):
        if len(x) == 3 and x[0] == 'STV':
            try: return [[float(x[1]), float(x[2])]]
            except ValueError: return []
        return [v for y in x for v in stvs(y)]
    return []
def parse_out(fn):
    res = {}
    for line in open(fn, errors='replace'):
        i = line.find('(COVREF ')
        while i >= 0:
            d = 0; k = i
            while k < len(line):
                if line[k] == '(': d += 1
                elif line[k] == ')':
                    d -= 1
                    if d == 0: break
                k += 1
            f = parse(tok(line[i:k + 1]))
            f = f[0] if f else None
            if isinstance(f, list) and len(f) == 3:
                qid = f[1].strip('"'); ans = []
                for a in (f[2] if isinstance(f[2], list) else []):
                    if isinstance(a, list) and len(a) == 4 and a[0] == ':': ans.append([S(a[2])] + stvs(a[3]))
                    else: ans.append(['NONPROOF ' + S(a)[:80]])
                res[qid] = ans
            i = line.find('(COVREF ', k)
    return res
if __name__ == '__main__':
    if sys.argv[1] == 'mk': print(mk(sys.argv[2], sys.argv[3]))
    elif sys.argv[1] == 'parse': r = parse_out(sys.argv[2]); json.dump(r, open(sys.argv[3], 'w'), indent=0); print(len(r))
