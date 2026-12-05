#!/usr/bin/env python3
"""sc-inc: write an instrumented copy of bench/s1/kernel/export_kb3.py that also prints 'SEGSTART qi n' to stderr
when query qi starts (n = nodes so far). stdout/map are unchanged (depmap.py checks the copy's dag+map against the
original's on the base). usage: mkseg_exporter.py OUT"""
import sys, os
H = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(H, '..', 's1', 'kernel', 'export_kb3.py')).read()
a = "for qi,(kb,pat,exp) in enumerate(tests):\n    ids.clear()\n"
assert s.count(a) == 1, 'export_kb3.py query loop changed'
s = s.replace(a, a + "    sys.stderr.write('SEGSTART %d %d\\n'%(qi,len(out)))\n")
open(sys.argv[1], 'w').write(s)
