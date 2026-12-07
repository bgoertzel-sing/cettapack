#!/bin/sh
# p2d e2e: suite files through the P2D router (accept_p2d.sh) on the p2d image. usage: e2e_run.sh OUT RUNS STEM...
P=/home/openclaw/research-agent/projects/cettapack; W=${W:-$P/wt/p2d}; D=$P/scratch/p2d
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export IMG=${IMG:-$D/img} TCC=${TCC:-$D/t_cc}; O=$1; R=$2; shift 2; rm -rf $O; mkdir -p $O/o; export P2D_MEMO=${P2D_MEMO:-$O/idmemo}
for s in "$@"; do f=$(grep -E "(^|/)(test_)?$s\.metta$" $P/scratch/p2c/suite_files.txt | head -1); cp $P/scratch/p2b/img/$f $IMG/examples/e2e_$s.metta
  RUNS=$R sh $W/bench/sc1/accept/accept_p2d.sh $O/$s e2e_$s > $O/$s.accept.out 2>&1; echo "accept $s rc=$?"
  grep -v '^# accept\|^ACCEPT_DONE' $O/$s/log.txt >> $O/log.txt; cp $O/$s/o/* $O/o/ 2>/dev/null; done
echo E2E_DONE
