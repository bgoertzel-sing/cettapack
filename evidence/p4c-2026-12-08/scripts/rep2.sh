#!/bin/sh
# p4c: suite RUNS=3 again (rep2) after the chain, with nothing else of this task running: rep1 overlapped the scale run
# and the export-scaling probe (my own load), and the cost gate kept 2 borderline files on the chainer (54/91 served).
. /home/openclaw/research-agent/projects/cettapack/scratch/p4c/env.sh
L=$D/chain.log; LK=/tmp/cettapack-bench.lock
while ! grep -q CHAIN_DONE $L; do sleep 30; done
rm -f $D/img_s/examples/acc_*; echo "pre-suite-rep2 load=$(cut -d' ' -f1-3 /proc/loadavg) $(date -u +%T)" >> $L
flock $LK sh $D/served_run.sh $D/e2e_rep2 3 > $D/e2e_rep2.log 2>&1; echo "suite rep2 rc=$? $(date -u +%T)" >> $L
echo REP2_DONE >> $L
