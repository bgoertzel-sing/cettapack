#!/bin/sh
cd /hive/protomega/work/pln-s2/tmp/img-s2
O=/hive/protomega/work/pln-s2/tmp/t4/f3run
s=$(date +%s%N); CETTA_PETTA_SEARCH_MACHINE=1 timeout 600 ./cetta --lang petta --profile extended --space-engine native examples/s2t4nd_flyingraven.metta > $O/fr.out 2> $O/fr.err; rc=$?; e=$(date +%s%N)
echo "fr_nodeny kern_inproc rc=$rc ms=$(( (e-s)/1000000 ))" > $O/fr.time; echo done > $O/ALL.done
