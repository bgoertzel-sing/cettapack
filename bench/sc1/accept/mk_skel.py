#!/usr/bin/env python3
"""sc-p1 ledger helper: from a routed file write the setup arms used to split the warm time.
  SKEL = the file with every query directive (one containing pln-qi) removed: process start, parse,
         definitions, proof facts, replayed static output
  LOAD = SKEL + one directive that loads the kernel (pln-ensure-loaded), i.e. the per-run setup Di
usage: mk_skel.py ROUTED.metta SKEL.metta LOAD.metta  -> prints the number of query directives removed"""
import sys
src, skel, load = sys.argv[1:4]
s = open(src).read()
forms = []; i = 0; n = len(s)
while i < n:
    c = s[i]
    if c == ';':
        j = s.find('\n', i); i = n if j < 0 else j; continue
    if c in '!(':
        st = i; k = i + 1 if c == '!' else i; d = 0
        while k < n:
            ch = s[k]
            if ch == '"':
                k += 1
                while k < n and s[k] != '"': k += 2 if s[k] == '\\' else 1
            elif ch == '(': d += 1
            elif ch == ')':
                d -= 1
                if d == 0: break
            k += 1
        forms.append(s[st:k + 1]); i = k + 1; continue
    i += 1
keep = [f for f in forms if not (f.startswith('!') and '(pln-qi ' in f)]
open(skel, 'w').write('\n'.join(keep) + '\n')
open(load, 'w').write('\n'.join(keep + ['!(pln-ensure-loaded)']) + '\n')
print(len(forms) - len(keep))
