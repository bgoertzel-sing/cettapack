#!/usr/bin/env python3
"""P2H fixtures: the printing variant of a test program. Every top-level !(test (query ...) EXPECTED) becomes !(query ...):
the program prints the query's answers instead of comparing them with an expected value, so the program itself observes
nothing beyond its printed output (a consumer whose observation is a projection of that output). Every other byte is kept.
usage: p2h_unwrap_tests.py IN.metta OUT.metta   (prints the number of tests unwrapped)"""
import sys
s = open(sys.argv[1]).read(); out = []; i = 0; n = 0; N = len(s)
def skip_atom_end(j):
    # end index (exclusive) of the s-expression starting at j (j at '(')
    d = 0
    while j < N:
        c = s[j]
        if c == '"':
            j += 1
            while j < N and s[j] != '"': j += 2 if s[j] == '\\' else 1
        elif c == ';':
            while j < N and s[j] != '\n': j += 1
            continue
        elif c == '(': d += 1
        elif c == ')':
            d -= 1
            if d == 0: return j + 1
        j += 1
    raise ValueError('unbalanced')
depth = 0
while i < N:
    c = s[i]
    if c == ';':
        j = s.find('\n', i); j = N if j < 0 else j; out.append(s[i:j]); i = j; continue
    if c == '"':
        j = i + 1
        while j < N and s[j] != '"': j += 2 if s[j] == '\\' else 1
        out.append(s[i:j + 1]); i = j + 1; continue
    if depth == 0 and s.startswith('!(test', i) and (i + 6 < N and s[i + 6] in ' \n\t'):
        e = skip_atom_end(i + 1); k = i + 6
        while s[k] in ' \n\t': k += 1
        if s.startswith('(query', k):
            ae = skip_atom_end(k); out.append('!' + s[k:ae]); i = e; n += 1; continue
    if c == '(': depth += 1
    elif c == ')': depth -= 1
    out.append(c); i += 1
open(sys.argv[2], 'w').write(''.join(out)); print('unwrapped', n)
