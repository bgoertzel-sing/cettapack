#!/bin/sh
cd /hive/protomega/work/pln-s2/tmp/img-s2
O=/hive/protomega/work/pln-s2/tmp/t3/run
for n in $(cat /hive/protomega/work/pln-s2/tmp/k3/w1.names); do
  s=$(date +%s%N)
  CETTA_PETTA_SEARCH_MACHINE=1 CETTA_PLN_TRACE=1 timeout 300 ./cetta --lang petta --profile extended --space-engine native examples/s2t3_$n.metta > $O/$n.out 2> $O/$n.err; rc=$?
  e=$(date +%s%N); echo "$n rc=$rc ms=$(( (e-s)/1000000 ))" > $O/$n.time
done
echo done > $O/ALL.done
