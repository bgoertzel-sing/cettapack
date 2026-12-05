#!/usr/bin/env python3
"""sc-cov: own TV-exact coverage checker (p2a, answer 1).  Shared helpers.
A query = a top-level form the S1 exporter (bench/s1/kernel/export_kb3.py) treats as a test, in its order:
  (query [steps] KB (: ..))   (collapse (query ..))   (test (query ..) E)   (test (collapse (query ..)) E)
Id = <file stem without test_>#<index of the top-level form in the file, import = 0> (the design report's ids).  Other (query ..) occurrences (inside let, functions, ...) are counted
as 'nested' and are out of scope (reported, never exact)."""
import re
def tops(s):
    """top-level forms of a MeTTa file as (start, end, text); '!' kept; comments and strings skipped."""
    out = []; i = 0; n = len(s)
    while i < n:
        c = s[i]
        if c == ';':
            j = s.find('\n', i); i = n if j < 0 else j; continue
        if c == '"':
            i += 1
            while i < n and s[i] != '"': i += 2 if s[i] == '\\' else 1
            i += 1; continue
        if c in '!(':
            st = i; k = i + 1 if c == '!' else i
            while k < n and s[k] in ' \t\r\n': k += 1
            if k >= n or s[k] != '(': i = k; continue
            d = 0
            while k < n:
                ch = s[k]
                if ch == ';':
                    j = s.find('\n', k); k = n if j < 0 else j; continue
                if ch == '"':
                    k += 1
                    while k < n and s[k] != '"': k += 2 if s[k] == '\\' else 1
                elif ch == '(': d += 1
                elif ch == ')':
                    d -= 1
                    if d == 0: break
                k += 1
            out.append((st, k + 1, s[st:k + 1])); i = k + 1; continue
        i += 1
    return out
def tok(s): s = re.sub(r';[^\n]*', '', s); return re.findall(r'"(?:\\.|[^"])*"|\(|\)|[^\s()]+', s)
def parse(ts):
    out = []; st = [out]
    for t in ts:
        if t == '(': n = []; st[-1].append(n); st.append(n)
        elif t == ')':
            if len(st) > 1: st.pop()
        else: st[-1].append(t)
    return out
def S(x): return '(' + ' '.join(S(y) for y in x) + ')' if isinstance(x, list) else x
def isq(f): return isinstance(f, list) and len(f) == 4 and f[0] == 'query' and isinstance(f[3], list) and f[3][:1] == [':']
def iscq(f): return isinstance(f, list) and len(f) == 2 and f[0] == 'collapse' and isq(f[1])
def classify(f):
    """-> (kind, query form) if f is a test in the exporter's sense, else None"""
    if isq(f): return ('bare', f)
    if iscq(f): return ('collapse', f[1])
    if isinstance(f, list) and len(f) >= 2 and f[0] == 'test' and (isq(f[1]) or iscq(f[1])):
        return ('test', f[1] if isq(f[1]) else f[1][1])
    return None
def count_query(x):
    if not isinstance(x, list): return 0
    return (1 if x[:1] == ['query'] else 0) + sum(count_query(y) for y in x)
def queries(text, stem):
    """[(id, kind, kb, pattern-text, start, end, query-text)], nested-count"""
    qs = []; nested = 0
    for fi, (st, en, t) in enumerate(tops(text)):
        p = [x for x in parse(tok(t)) if isinstance(x, list)]
        if not p: continue
        f = p[0]; c = classify(f)
        if c is None: nested += count_query(f); continue
        kind, q = c
        qs.append(('%s#%d' % (stem, fi), kind, q[2], S(q[3][2]), st, en, S(q)))
        nested += count_query(f) - 1
    return qs, nested
