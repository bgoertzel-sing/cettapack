#!/usr/bin/env python3
"""p3a_corrupt.py CERT -- test hook (P3A_FORCE_BADCERT in accept_p2f.sh): the first certified answer's strength moved by
1 ulp and every record re-hashed, as a wrong but self-consistent emitter would write it. The replayer must reject it
(TV_MISMATCH) and the router must then drop the replay and the key."""
import sys, json, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p3a_seed
c = json.load(open(sys.argv[1]))
a = next((a for a in c['answers'] if not a['empty']), None)
if a is None: print('P3A_CORRUPT nothing to corrupt'); sys.exit(1)
a['tv'][0] = math.nextafter(float.fromhex(a['tv'][0]), math.inf).hex()
p3a_seed.rehash(c)
open(sys.argv[1], 'w').write(p3a_seed.RP.canonical(c) + '\n')
print('P3A_CORRUPT q%s answer s +1ulp' % a['qi'])
