#!/usr/bin/env python3
"""p4a_corrupt.py CERT (test only, P4A_FORCE_BADCERT): narrow the first non-point interval answer (else the first exact
answer) 1 ulp at its strength upper end, then re-hash the certificate (a self-consistent forgery). Prints what it did."""
import sys, os, json, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cert'))
import p3a_replay as R
p = sys.argv[1]; c = json.load(open(p))
cand = [a for a in c['answers'] if a.get('iv') and a['iv'][0] != a['iv'][1]] or [a for a in c['answers'] if a.get('iv') or a.get('tv')]
a = cand[0]
if a.get('iv'):
    a['iv'][1] = math.nextafter(float.fromhex(a['iv'][1]), -math.inf).hex()
    if a.get('served', {}).get('iv'): a['served']['iv'] = list(a['iv'])
else:
    a['tv'][0] = math.nextafter(float.fromhex(a['tv'][0]), -math.inf).hex()
for x in c['answers']: x['self'] = R.h(R.without(x, 'self'))
c['pack']['answers_hash'] = R.h([x['self'] for x in c['answers']]); c['self'] = R.h(R.without(c, 'self'))
open(p, 'w').write(json.dumps(c, sort_keys=True, separators=(',', ':')) + '\n')
print('q%d_s_hi_minus_1ulp' % a['qi'])
