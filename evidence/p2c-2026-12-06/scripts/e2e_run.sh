#!/bin/sh
# p2c e2e: suite files through the live 1a router (accept.sh + summ.py) on the p2c image (cetta-sc1 with the p2c 0013).
# usage: e2e_run.sh OUT RUNS STEM...   (STEM = suite stem; file copied to IMG/examples/e2e_STEM.metta)
# accept.sh runs once per file into OUT/<stem> (a crash in one file's router steps does not stop the others), then all
# logs are concatenated into OUT/log.txt and OUT/o for summ.py and p2c_served.py.
P=/home/openclaw/research-agent/projects/cettapack; W=${W:-$P/wt/p2c}; D=$P/scratch/p2c
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export IMG=${IMG:-$D/img} TCC=${TCC:-$D/t_cc_p2b}; O=$1; R=$2; shift 2; rm -rf $O; mkdir -p $O/o
for s in "$@"; do f=$(grep -E "(^|/)(test_)?$s\.metta$" $D/suite_files.txt | head -1); cp $P/scratch/p2b/img/$f $IMG/examples/e2e_$s.metta
  RUNS=$R sh $W/bench/sc1/accept/accept.sh $O/$s e2e_$s > $O/$s.accept.out 2>&1; echo "accept $s rc=$?"
  grep -v '^# accept.sh\|^ACCEPT_DONE' $O/$s/log.txt >> $O/log.txt; cp $O/$s/o/* $O/o/ 2>/dev/null; done
python3 $W/bench/sc1/accept/summ.py $O > $O.summ.out 2>&1; echo "summ rc=$?"
echo E2E_DONE
