#!/bin/sh
# p4c review-1 follow-up: full suite RUNS=3, hash-consing off (K3_HASHCONS=0, main's export) then on, same binaries,
# same window, under the bench lock. Question: does main's export also serve < 55/91 on this host today?
. /home/openclaw/research-agent/projects/cettapack/scratch/p4c/env.sh
O=$D/rv1; mkdir -p $O; L=$O/rv1.log; LK=/tmp/cettapack-bench.lock
echo "rv1 start $(date -u +%T) head=$(git -C $W rev-parse --short HEAD) load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $L
for hc in 0 1; do rm -f $D/img_s/examples/acc_*
  echo "hc$hc start $(date -u +%T) load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $L
  flock $LK env K3_HASHCONS=$hc sh $D/served_run.sh $O/suite_hc$hc 3 > $O/suite_hc$hc.log 2>&1; echo "hc$hc rc=$? $(date -u +%T)" >> $L
done
echo RV1_DONE >> $L
