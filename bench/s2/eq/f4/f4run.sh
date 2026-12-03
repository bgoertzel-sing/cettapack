#!/bin/sh
cd /hive/protomega/work/pln-s2/tmp/img-s2
O=/hive/protomega/work/pln-s2/tmp/t4/f4run
s=$(date +%s%N); CETTA_PETTA_SEARCH_MACHINE=1 timeout 600 ./cetta --lang petta --profile extended --space-engine native examples/s2t4_existential_residual.metta > $O/er.out 2> $O/er.err; rc=$?; e=$(date +%s%N)
echo "er kern_inproc rc=$rc ms=$(( (e-s)/1000000 ))" > $O/er.time; echo done > $O/ALL.done
