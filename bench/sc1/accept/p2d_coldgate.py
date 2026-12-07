#!/usr/bin/env python3
"""p2d cold-path gate (t-2026-12-06-cettapack-sc-p2d-cold-side-effects, order item 1). On a key MISS the router runs the
capture program in place of the plain program; this decides what the cold run prints.
usage: p2d_coldgate.py NAME PROGRAM CAPTURE_OUT CAPTURE_RC MKREPLAY_RC EXPANDED OUT_PRINTED [PLAIN_OUT PLAIN_RC]
Structural checks (run time, no plain output needed), any failure -> the plain program's output is printed:
  rc        the capture exited 0 (a program that fails on its own fails the same way in the capture; the plain run's
            output and exit status are then the reference)
  mkreplay  mk_replay.py accepted the capture: one (cap J ...) line for every replayed compileadd J, in order, each a
            well-formed list, and every capq/capqc/capw line parsed (it raises otherwise)
  tags      the program's own text has none of the tag heads (cap capq capqc capw capw-end), so no program line can be
            mistaken for a tag line and dropped or expanded
Plain check (PLAIN_OUT given: the plain program ran concurrently with the capture, P2D_COLD_VERIFY=par): the expanded
capture stdout must equal the plain stdout byte for byte and the exit status must be equal; otherwise the plain output is
printed and the difference logged. Prints one line: COLDGATE NAME struct=OK|FAIL:<why> plain=EQ|DIFF:<line>|NA printed=...
"""
import sys, re, shutil
name, prog, capout, caprc, mkrc, expd, outp = sys.argv[1:8]
plain = sys.argv[8] if len(sys.argv) > 8 else None; plainrc = sys.argv[9] if len(sys.argv) > 9 else None
why = []
if caprc != '0': why.append('capture rc=%s' % caprc)
if mkrc != '0': why.append('mk_replay rc=%s' % mkrc)
src = open(prog, errors='replace').read()
if re.search(r'\((cap|capq|capqc|capw|capw-end)[\s)]', src): why.append('program text uses a tag head')
try: E = open(expd, 'rb').read()
except OSError: E = None; why.append('no expanded capture')
pv = 'NA'
if plain is not None:
    P = open(plain, 'rb').read()
    if E is not None and E == P and plainrc == caprc: pv = 'EQ'
    else:
        el = (E or b'').split(b'\n'); pl = P.split(b'\n'); k = next((i for i in range(max(len(el), len(pl))) if i >= len(el) or i >= len(pl) or el[i] != pl[i]), None)
        pv = 'DIFF:rc=%s/%s,line=%s' % (caprc, plainrc, 'none' if k is None else k + 1)
ok = not why and pv in ('EQ', 'NA')
printed = 'capture' if ok else 'plain'
if ok: shutil.copyfile(expd, outp)
elif plain is not None: shutil.copyfile(plain, outp)
print('COLDGATE %s struct=%s plain=%s printed=%s' % (name, 'OK' if not why else 'FAIL:' + ';'.join(why).replace(' ', '_'), pv, printed))
sys.exit(0 if ok else 3)
