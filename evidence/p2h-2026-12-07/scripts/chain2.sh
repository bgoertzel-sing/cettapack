#!/bin/sh
# p2h chain 2 (detached): after chain_rep1 is done: fixtures (fx2, printing variants), suite RUNS=3 again (rep2; rep1 had 54/91
# with var_head kept by a noisy probation), then phase2 (overhead, w4 cost, lineage, census) on rep2.
. /home/openclaw/research-agent/projects/cettapack/scratch/p2h/env.sh; export FE_CHECK=$D/fe_check
L=$D/chain2.log; echo "chain2 queued $(date -u +%FT%TZ)" > $L
while ! grep -q CHAIN_DONE $D/chain_rep1.log; do sleep 20; done
echo "chain2 start $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $L
rm -rf $D/img_fx; cp -a $D/img $D/img_fx; rm -f $D/img_fx/examples/acc_*
flock /tmp/cettapack-bench.lock env IMG=$D/img_fx TCC=$D/t_cc sh $W/bench/sc1/contracts/p2h_fixtures.sh $D/fx2 > $D/fx2.out 2>&1; echo "fixtures rc=$? $(date -u +%T)" >> $L
echo "pre-suite load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $L
flock /tmp/cettapack-bench.lock sh $D/served_run.sh $D/e2e_rep2 3 > $D/e2e_rep2.log 2>&1; echo "suite rep2 rc=$? $(date -u +%T)" >> $L
sh $D/phase2.sh rep2 > $D/phase2_rep2.out 2>&1; echo "phase2 rc=$? $(date -u +%T)" >> $L
echo CHAIN2_DONE >> $L
