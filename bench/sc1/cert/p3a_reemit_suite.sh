#!/bin/sh
# p3a: re-emit the suite run's certificates from the artifacts the router used (cache entry, capture, printed output, the
# replay file and the router's closedq/openq records, snapshotted after the run), with the current emitter, and compare
# them with the certificates the router wrote. usage: p3a_reemit_suite.sh RUN_DIR SNAPSHOT_DIR IMG TCERT OUTDIR
set -u
RUN=$1; SX=$2; IMG=$3; TCERT=$4; OUT=$5; H=$(cd $(dirname $0) && pwd); ROOT=$(cd $H/../../.. && pwd); REG=$ROOT/bench/sc1/contracts/registry.txt; TV=$IMG/tv_formulas.metta
mkdir -p $OUT
for d in $RUN/*/; do s=$(basename $d); n=e2e_$s; [ -f $d/o/$n.key ] || continue; K=$d/ccache/$(cat $d/o/$n.key); [ -f $K/cert.json ] || continue
  e=$(python3 $H/p3a_emit.py --tcert $TCERT --registry $REG --override $IMG/examples/$n.decl --tvlib $TV --entry $K --program $IMG/examples/$n.metta --replay $SX/acc_$n.replay.metta --served-out $d/o/$n.cold.out --capture $d/o/$n.capture.out --qprefix $SX/acc_$n --name $n --answers native --out $OUT/$n.cert.json)
  r=$(python3 $H/p3a_replay.py $OUT/$n.cert.json --entry $K --registry $REG --override $IMG/examples/$n.decl --tvlib $TV --replay $SX/acc_$n.replay.metta --served-out $d/o/$n.cold.out)
  cmpv=$(python3 - $K/cert.json $OUT/$n.cert.json <<'EOF'
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
def strip(c):
    for x in c['answers']:
        x.pop('chainer', None); x.pop('self', None); x.pop('router', None)
    c.pop('self', None); c['pack'].pop('answers_hash', None); return c
added = sum(1 for x, y in zip(a['answers'], b['answers']) if 'chainer' not in x and 'chainer' in y)
same = strip(a) == strip(b)
print('same_apart_from_chainer_refs=%s chainer_refs_router=%d reemitted=%d' % (same, sum(1 for x in json.load(open(sys.argv[1]))['answers'] if 'chainer' in x), sum(1 for x in json.load(open(sys.argv[2]))['answers'] if 'chainer' in x)))
EOF
)
  echo "REEMIT $n | $e | $r | $cmpv"; done
