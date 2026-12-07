#!/bin/sh
# p2h acceptance chain (detached): suite RUNS=3, 1a RUNS=3, flags off (same + maint), joint tests; each timed step under the bench lock.
. /home/openclaw/research-agent/projects/cettapack/scratch/p2h/env.sh; export FE_CHECK=$D/fe_check
TAG=${1:-rep1}; L=$D/chain_$TAG.log; echo "chain start $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) load=$(cut -d' ' -f1-3 /proc/loadavg)" > $L
flock /tmp/cettapack-bench.lock sh $D/served_run.sh $D/e2e_$TAG 3 > $D/e2e_$TAG.log 2>&1; echo "suite rc=$? $(date -u +%T)" >> $L
flock /tmp/cettapack-bench.lock env CETTA=$P/scratch/p2d/cetta-p2c-final TAG=acc_$TAG sh $D/acc_chain.sh > $D/acc_$TAG.out 2>&1; echo "1a rc=$? $(date -u +%T)" >> $L
flock /tmp/cettapack-bench.lock env MODE=same sh $D/flagsoff.sh > $D/flagsoff_same_$TAG.log 2>&1; echo "flagsoff same rc=$? $(date -u +%T)" >> $L
flock /tmp/cettapack-bench.lock env MODE=maint sh $D/flagsoff.sh > $D/flagsoff_maint_$TAG.log 2>&1; echo "flagsoff maint rc=$? $(date -u +%T)" >> $L
mkdir -p $D/tests_$TAG; (cd $W/kernel/joint_bounds && make > $D/tests_$TAG/jb_make.log 2>&1 && python3 -m unittest > $D/tests_$TAG/joint_bounds_unittest.log 2>&1); echo "joint_bounds rc=$? $(tail -1 $D/tests_$TAG/joint_bounds_unittest.log)" >> $L
(cd $W/kernel/joint && make > $D/tests_$TAG/joint_make.log 2>&1 && python3 -m unittest > $D/tests_$TAG/joint_unittest.log 2>&1); echo "joint rc=$? $(tail -1 $D/tests_$TAG/joint_unittest.log)" >> $L
echo CHAIN_DONE >> $L
