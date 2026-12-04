#!/bin/sh
# usage: run_route.sh NAME... : plain vs lz_NAME.route.metta (print-faithful routed file), stdout + rc compared
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples; O=${O:-/hive/protomega2/work/tmp/scp1/route}; mkdir -p $O
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:$LD_LIBRARY_PATH
for n in "$@"; do
 for a in ${ARMS:-plain route}; do f=$X/$n.metta; [ $a = plain ] || f=$X/lz_$n.$a.metta
  s=$(date +%s%N); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout 1200 ./cetta --lang petta --profile extended --space-engine native $f > $O/$n.$a.out 2> $O/$n.$a.err); rc=$?
  echo "$n $a rc=$rc ms=$(( ($(date +%s%N)-s)/1000000 )) lines=$(wc -l < $O/$n.$a.out)"
 done
 cmp -s $O/$n.plain.out $O/$n.route.out && echo "$n WHOLE_FILE_EQ" || echo "$n WHOLE_FILE_DIFF"
done
echo ROUTE_DONE
