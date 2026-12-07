#!/bin/sh
# p4a: suite rerun (RUNS=3) after the chain: run 1 had router 0.85x on e2e_explicit_exists (a known borderline program,
# routed this time by probation 1.14x, then slower in the timed rounds under load ~3-4); the floor is not loosened: rerun.
. /home/openclaw/research-agent/projects/cettapack/scratch/p4a/env.sh
L=$D/rerun.log; echo "rerun waiter start $(date -u +%FT%TZ)" > $L
while ! grep -q CHAIN_DONE $D/chain.log 2>/dev/null; do sleep 20; done
echo "chain done; suite rep2 start $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $L
rm -f $D/img_s/examples/acc_*
flock /tmp/cettapack-bench.lock sh $D/served_run.sh $D/e2e_rep2 3 > $D/e2e_rep2.log 2>&1; echo "suite rep2 rc=$? $(date -u +%T)" >> $L
echo RERUN_DONE >> $L
