#!/bin/sh
# p2g run chain (everything timed under flock /tmp/cettapack-bench.lock, one step at a time). Log: run_all.log
. /home/openclaw/research-agent/projects/cettapack/scratch/p2g/env.sh
L=$D/run_all.log; cd $D
st() { echo "$(date -u +%T) $*" >> $L; }
st "start head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) load=$(cut -d' ' -f1 /proc/loadavg)"
mkdir -p $D/chains $D/chains_rb0
for sp in $SMALL; do w=${sp%%:*}; k=${sp##*:}
  flock /tmp/cettapack-bench.lock env IMG=$D/img_ed RUNS_AFTER=3 NB=2 sh $A/p2g_chain.sh $D/chains/$w $w $k > $D/chains/$w.log 2>&1; st "chain $w rc=$? $(tail -1 $D/chains/$w/run.log)"
done
if [ -n "$W3" ]; then
  flock /tmp/cettapack-bench.lock env IMG=$D/img_ed RUNS_AFTER=3 NB=1 MAXTRY=10 sh $A/p2g_chain.sh $D/chains/s0_w3_benchgen s0_w3_benchgen 5 > $D/chains/s0_w3_benchgen.log 2>&1; st "chain w3 rc=$?"
  flock /tmp/cettapack-bench.lock env IMG=$D/img_ed P2G_REBUILD=0 RUNS_AFTER=0 WARMN=1 NB=0 MAXTRY=10 P2E_ARM_VERSIONS=none sh $A/p2g_chain.sh $D/chains_rb0/s0_w3_benchgen s0_w3_benchgen 4 > $D/chains_rb0/s0_w3_benchgen.log 2>&1; st "chain w3 rebuild=0 rc=$?"
fi
if [ -n "$MM" ]; then
  flock /tmp/cettapack-bench.lock sh $D/mm.sh > $D/mm.log 2>&1; st "mm rc=$? $(tail -1 $D/mm.log)"
fi
if [ -n "$ACC" ]; then
  flock /tmp/cettapack-bench.lock sh $D/served_run.sh $D/e2e_rep1 3 > $D/e2e_rep1.log 2>&1; st "suite rc=$? $(tail -2 $D/e2e_rep1.log | head -1)"
  flock /tmp/cettapack-bench.lock env CETTA=$P/scratch/p2d/cetta-p2c-final sh $D/acc_chain.sh > $D/acc_chain.out 2>&1; st "acc rc=$? $(tail -1 $D/acc_chain.log)"
  flock /tmp/cettapack-bench.lock sh $D/flagsoff.sh > $D/flagsoff.log 2>&1; st "flagsoff rc=$? $(grep -c 'FLAGSOFF .* SAME$' $D/flagsoff.log) SAME"
  mkdir -p $D/tests; (cd $W/kernel/joint_bounds && make > $D/tests/jb_make.log 2>&1 && python3 -m unittest > $D/tests/joint_bounds_unittest.log 2>&1); st "joint_bounds rc=$? $(tail -1 $D/tests/joint_bounds_unittest.log)"
  (cd $W/kernel/joint && make > $D/tests/joint_make.log 2>&1 && python3 -m unittest > $D/tests/joint_unittest.log 2>&1); st "joint rc=$? $(tail -1 $D/tests/joint_unittest.log)"
fi
if [ -n "$W4" ]; then
  flock /tmp/cettapack-bench.lock env IMG=$D/img_ed TMO=3600 RUNS_AFTER=0 WORKCHECK=0 NB=0 MAXTRY=10 P2E_ARM_VERSIONS=1 sh $A/p2g_chain.sh $D/chains/s1_w4 s1_w4 3 > $D/chains/s1_w4.log 2>&1; st "chain w4 rc=$?"
fi
st RUN_ALL_DONE
