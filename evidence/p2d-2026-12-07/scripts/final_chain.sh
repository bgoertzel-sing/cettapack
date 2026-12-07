#!/bin/sh
# p2d final chain (run under: flock /tmp/cettapack-bench.lock sh final_chain.sh). One timed job at a time.
set -u
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2d; D=$P/scratch/p2d; L=$D/final_chain.log
log(){ echo "$(date -u +%T) $*" >> $L; }
: > $L; log "start head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l)"
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
CETTA=$D/cetta-p2c-final TAG=acc TCC=$D/t_cc sh $D/acc_chain.sh; log "acc_chain rc=$? $(tail -1 $D/acc_chain.log)"
IMG=$D/img_acc TCC=$D/t_cc sh $D/served_run.sh $D/e2e_final 3 > $D/e2e_final.log 2>&1; log "served_run rc=$? $(grep 'live-served' $D/e2e_final.log)"
TAG=acc sh $D/fe_run.sh; log "fe rc=$? $(tail -1 $D/fe_edits.log)"
TAG=acc sh $D/adv_run.sh; log "adv rc=$? $(tail -1 $D/fe_adv.log)"
mkdir -p $D/tests_final
(cd $W/kernel/joint && make > $D/tests_final/joint_make.log 2>&1 && python3 -m unittest > $D/tests_final/joint_unittest.log 2>&1); log "joint rc=$? $(tail -1 $D/tests_final/joint_unittest.log)"
(cd $W/kernel/joint_bounds && make > $D/tests_final/jb_make.log 2>&1 && python3 -m unittest > $D/tests_final/joint_bounds_unittest.log 2>&1); log "joint_bounds rc=$? $(tail -1 $D/tests_final/joint_bounds_unittest.log)"
log FINAL_CHAIN_DONE
