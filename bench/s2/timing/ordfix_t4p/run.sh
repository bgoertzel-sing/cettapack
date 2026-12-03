#!/bin/sh
P=/hive/protomega/work/pln-s2; O=$P/tmp/t4p; cd $P/tmp/img-s2
. /hive/protomega/work/cetta-toolchain/env.sh 2>/dev/null
for r in 1 2 3; do for n in existential_residual deductionrevision machine_failure_inversion; do for arm in chainer kern; do
  [ $arm = chainer ] && f=examples/$n.metta || f=examples/s2t4_$n.metta
  s=$(date +%s%N); CETTA_PETTA_SEARCH_MACHINE=1 timeout 300 ./cetta --lang petta --profile extended --space-engine native $f > $O/$n.$arm.r$r.out 2> $O/$n.$arm.r$r.err; rc=$?
  ms=$(( ($(date +%s%N)-s)/1000000 ))
  printf "%s\t%s\t%s\t%s\t%s\n" $r $n $arm $rc $ms >> $O/times.tsv
done; done; done
echo done > $O/run.done
