#!/bin/sh
# usage: run_lazy.sh NAME... : plain / eager / lazy for each generated lz_<n>, prints ms and route-line equality
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples; C=$IMG; O=/hive/protomega2/work/tmp/scp1/lazy/o; mkdir -p $O
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:$LD_LIBRARY_PATH
for n in "$@"; do
 for a in ${MODES:-eager lazy}; do s=$(date +%s%N); (cd $C && CETTA_PETTA_SEARCH_MACHINE=1 timeout 600 ./cetta --lang petta --profile extended --space-engine native $X/lz_$n.$a.metta > $O/$n.$a.out 2> $O/$n.$a.err); eval rc_$a=$?; eval ms_$a=$(( ($(date +%s%N)-s)/1000000 )); grep "(route " $O/$n.$a.out > $O/$n.$a.route; done
 A=${MODES:-eager lazy}; set -- $A; cmp -s $O/$n.$1.route $O/$n.$2.route && r=ROUTE_EQ || r=ROUTE_DIFF
 eval "echo \"$n $1/$2 rc=\$rc_$1/\$rc_$2 ms=\$ms_$1/\$ms_$2 $r native=$(grep -c "route native" $O/$n.$2.route) chainer=$(grep -c "route chainer" $O/$n.$2.route)\""
done
echo LAZY_DONE
