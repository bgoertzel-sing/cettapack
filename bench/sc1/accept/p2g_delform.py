#!/usr/bin/env python3
"""p2g item 4 test input: PROGRAM with its middle top-level form (gen_lazy.tops order) replaced by a comment line.
usage: p2g_delform.py PROGRAM OUT"""
import sys, os
sys.argv, (src, out) = sys.argv[:1], sys.argv[1:3]
s = open(src).read(); n = len(s); sp = []; i = 0
while i < n:
    if s[i] == ';':
        j = s.find('\n', i); i = n if j < 0 else j; continue
    if s[i] in '!(':
        st = i; k = i + 1 if s[i] == '!' else i; d = 0
        while k < n:
            c = s[k]
            if c == '"':
                k += 1
                while k < n and s[k] != '"': k += 2 if s[k] == '\\' else 1
            elif c == '(': d += 1
            elif c == ')':
                d -= 1
                if d == 0: break
            k += 1
        sp.append((st, k + 1)); i = k + 1; continue
    i += 1
a, e = sp[len(sp) // 2]
open(out, 'w').write(s[:a] + ';; p2g deleted form\n' + s[e:])
