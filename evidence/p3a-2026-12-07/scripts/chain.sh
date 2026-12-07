#!/bin/sh
# p3a chain (detached): pilot (3 programs, one forced bad certificate), suite RUNS=3, 1a RUNS=3, flags off (both variants),
# fixtures (gen_lazy dedup: P2H's seeded merge fixture), joint tests. Each timed step under the bench lock, sequentially.
. /home/openclaw/research-agent/projects/cettapack/scratch/p3a/env.sh
L=$D/chain.log; echo "chain start $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) load=$(cut -d' ' -f1-3 /proc/loadavg)" > $L
rm -f $D/img/examples/acc_*
flock /tmp/cettapack-bench.lock env P3A_FORCE_BADCERT=e2e_base_rate_cache sh $D/e2e_run.sh $D/pilot2 1 direct base_rate_cache py_acceptance_s10_t2 > $D/pilot2.log 2>&1; echo "pilot2 rc=$? $(date -u +%T)" >> $L
echo "pre-suite load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $L
flock /tmp/cettapack-bench.lock sh $D/served_run.sh $D/e2e_rep1 3 > $D/e2e_rep1.log 2>&1; echo "suite rep1 rc=$? $(date -u +%T)" >> $L
echo "pre-1a load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $L
flock /tmp/cettapack-bench.lock sh $D/acc_chain.sh > $D/acc_chain.out 2>&1; echo "1a rc=$? $(date -u +%T)" >> $L
for m in same maint; do flock /tmp/cettapack-bench.lock env MODE=$m sh $D/flagsoff.sh > $D/flagsoff_$m.log 2>&1; echo "flagsoff $m rc=$? $(date -u +%T)" >> $L; done
rm -rf $D/img_fx; cp -a $D/img $D/img_fx; rm -f $D/img_fx/examples/acc_*
flock /tmp/cettapack-bench.lock env IMG=$D/img_fx TCC=$D/t_cc sh $W/bench/sc1/contracts/p2h_fixtures.sh $D/fx > $D/fx.out 2>&1; echo "fixtures rc=$? $(date -u +%T)" >> $L
mkdir -p $D/tests; (cd $W/kernel/joint_bounds && make > $D/tests/jb_make.log 2>&1 && python3 -m unittest > $D/tests/joint_bounds_unittest.log 2>&1); echo "joint_bounds rc=$?" >> $L
(cd $W/kernel/joint && make > $D/tests/joint_make.log 2>&1 && python3 -m unittest > $D/tests/joint_unittest.log 2>&1); echo "joint rc=$?" >> $L
echo CHAIN_DONE >> $L
