#!/usr/bin/env python3
"""sc-inc: shared helpers. Parse a PeTTaChainer example into top-level forms (same tokenizer as sigcache.py)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sc1'))
import sigcache as sc
X = os.environ.get('SCX', '/hive/protomega2/work/tmp/scp1/img2/examples/')
def top(path): return [f for f in sc.parse(sc.tok(open(path).read())) if isinstance(f, list)]
def kind(f):
    if sc.is_query(f): return 'query'
    if f[0] == 'compileadd':
        b = f[2][2] if isinstance(f[2], list) and len(f[2]) > 2 else None
        return 'rule' if isinstance(b, list) and b[:1] == ['Implication'] else 'fact'
    return f[0]
if __name__ == '__main__':
    import collections
    for n in sys.argv[1:]:
        t = top(X + n + '.metta'); ks = [kind(f) for f in t]
        q = [i for i, k in enumerate(ks) if k == 'query']
        print(n, len(t), dict(collections.Counter(ks)), 'query pos', q[:3], '..', q[-2:])
