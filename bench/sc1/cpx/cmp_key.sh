#!/bin/sh
# review 1: C t_cc full key vs sigcache.py --sig-only, per workload: every component except the exporter id (the
# C build vs export_kb3.py, different by design) and dyn must be equal. usage: cmp_key.sh T_CC IMG DENY NAME...
T=$1; I=$2; DN=$3; shift 3; R=$(cd $(dirname $0)/../../.. && pwd)
for n in "$@"; do
  $T sig $I/examples/$n.metta --kernel $I/cetta --chainer $I --tvlib $I/tv_formulas.metta --deny $DN > ${TMPDIR:-/tmp}/ck_c.$$
  python3 $R/bench/sc1/sigcache.py $I/examples/$n.metta --exporter $R/bench/s1/kernel/export_kb3.py --kernel $I/cetta --chainer $I --tvlib $I/tv_formulas.metta --deny $DN --sig-only > ${TMPDIR:-/tmp}/ck_p.$$
  python3 -c "
import json,sys; c=json.load(open('${TMPDIR:-/tmp}/ck_c.$$')); p=json.load(open('${TMPDIR:-/tmp}/ck_p.$$'))
d=[k for k in sorted(set(c['components'])|set(p['components'])) if k!='exporter' and c['components'].get(k)!=p['components'].get(k)]
d+=['dyn'] if c['dyn']!=p['dyn'] else []
print('KEY_EQ' if not d else 'KEY_DIFF '+','.join(d), '$n', 'components', ','.join(sorted(c['components'])))"
done; rm -f ${TMPDIR:-/tmp}/ck_c.$$ ${TMPDIR:-/tmp}/ck_p.$$
