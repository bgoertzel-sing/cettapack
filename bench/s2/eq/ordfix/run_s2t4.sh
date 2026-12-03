#!/bin/sh
P=/hive/protomega/work/pln-s2; O=$P/tmp/t4; cd $P/tmp/img-s2
. /hive/protomega/work/cetta-toolchain/env.sh 2>/dev/null
for n in existential_residual deductionrevision machine_failure_inversion direct; do
  s=$(date +%s%N); CETTA_PETTA_SEARCH_MACHINE=1 timeout 300 ./cetta --lang petta --profile extended --space-engine native examples/s2t4_$n.metta > $O/$n.kern4.out 2> $O/$n.kern4.err; rc=$?
  ms=$(( ($(date +%s%N)-s)/1000000 ))
  printf "%s\t%s\t%s\n" $n $rc $ms >> $O/times.tsv
done
echo done > $O/run.done
