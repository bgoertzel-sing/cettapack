#!/usr/bin/env python3
"""p2e background verification (order item 1). usage: p2e_verify.py NAME PRINTED CAPTURE_RC PLAIN_OUT PLAIN_RC
PRINTED is what the cold run printed (the expanded capture stdout, after the structural checks). The plain program's
stdout must equal it byte for byte, with the same exit status. Exit 0 = EQ, 3 = DIFF. One line: VERIFY NAME result=..."""
import sys
name, printed, caprc, plain, plainrc = sys.argv[1:6]
E = open(printed, 'rb').read(); P = open(plain, 'rb').read()
if E == P and caprc == plainrc:
    print('VERIFY %s result=EQ bytes=%d rc=%s' % (name, len(P), plainrc)); sys.exit(0)
el = E.split(b'\n'); pl = P.split(b'\n')
k = next((i for i in range(max(len(el), len(pl))) if i >= len(el) or i >= len(pl) or el[i] != pl[i]), None)
print('VERIFY %s result=DIFF rc=%s/%s first_line=%s' % (name, caprc, plainrc, 'none' if k is None else k + 1)); sys.exit(3)
