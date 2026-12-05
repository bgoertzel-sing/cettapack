#!/usr/bin/env python3
# assemble bench/sc-inc/PLN_SC_INC.md from head.md + body*.md + bench/sc-inc/out/tables.md; fill {X} from vals.json
import json, re, sys
D = '/hive/protomega2/work/tmp/scinc/doc/'; W = '/hive/protomega2/work/scinc-wt/'
T = open(W + 'bench/sc-inc/out/tables.md').read()
parts = re.split(r'(?m)^### ', T); tab = {}
for p in parts[1:]:
    k = p.split('.', 1)[0]; tab[k] = '### ' + p.rstrip('\n')
v = json.load(open(D + 'vals.json'))
v['LEDGER'] = tab['Table 0']; v['T1'] = tab['Table 1']; v['T2'] = tab['Table 2']
doc = open(D + 'head.md').read() + '\n' + open(D + 'body.md').read() + '\n' + open(D + 'body2.md').read() + '\n' + open(D + 'body3.md').read()
for k, x in v.items(): doc = doc.replace('{%s}' % k, x)
left = re.findall(r'\{[A-Z0-9]+\}', doc)
assert not left, left
open(W + 'bench/sc-inc/PLN_SC_INC.md', 'w').write(doc); print(len(doc))
