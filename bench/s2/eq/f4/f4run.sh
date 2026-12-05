#!/bin/sh
P=/hive/protomega/work/pln-s2; O=$P/tmp/t4/f4run; cd $P/tmp/img-s2
. /hive/protomega/work/cetta-toolchain/env.sh 2>/dev/null
n=existential_residual
s=$(date +%s%N); CETTA_PETTA_SEARCH_MACHINE=1 timeout 300 ./cetta --lang petta --profile extended --space-engine native examples/s2t4_$n.metta > $O/$n.out 2> $O/$n.err; rc=$?
ms=$(( ($(date +%s%N)-s)/1000000 ))
printf "%s\t%s\t%s\n" $n $rc $ms > $O/$n.time
echo done > $O/ALL.done
