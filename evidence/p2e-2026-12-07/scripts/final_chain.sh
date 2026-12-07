#!/bin/sh
# p2e final chain (v2: cost rule with the band H; par and next cold-only runs were done in the v1 chain, final_chain_v1.log) (run under: flock /tmp/cettapack-bench.lock sh final_chain.sh). One timed job at a time.
set -u
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2e; D=$P/scratch/p2e; L=$D/final_chain.log
log(){ echo "$(date -u +%T) $*" >> $L; }
: > $L; log "start head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l)"
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
for k in 1 2 3; do
  sh $D/served_run.sh $D/e2e_rep$k 3 > $D/e2e_rep$k.log 2>&1; log "rep$k rc=$? $(grep 'live-served' $D/e2e_rep$k.log | head -1)"
done
CETTA=$P/scratch/p2d/cetta-p2c-final TAG=acc TCC=$D/t_cc sh $D/acc_chain.sh; log "acc_chain rc=$? $(tail -1 $D/acc_chain.log)"
sh $D/genid_run.sh > $D/genid_run.log 2>&1; log "genid rc=$? $(tail -2 $D/genid_run.log | head -1)"
mkdir -p $D/tests_final
(cd $W/kernel/joint_bounds && make > $D/tests_final/jb_make.log 2>&1 && python3 -m unittest > $D/tests_final/joint_bounds_unittest.log 2>&1); log "joint_bounds rc=$? $(tail -1 $D/tests_final/joint_bounds_unittest.log)"
(cd $W/kernel/joint && make > $D/tests_final/joint_make.log 2>&1 && python3 -m unittest > $D/tests_final/joint_unittest.log 2>&1); log "joint rc=$? $(tail -1 $D/tests_final/joint_unittest.log)"
log FINAL_CHAIN_DONE
