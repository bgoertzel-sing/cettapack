#!/bin/sh
# Same e2e on main eb4ae55 (bench/ from git archive eb4ae55), to separate P2B effects from existing router behaviour.
P=/home/openclaw/research-agent/projects/cettapack; D=$P/scratch/p2b-v2
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export IMG=$D/img_e2e_main TCC=$D/t_cc; O=$D/e2e_main; rm -rf $O
N="e2e_frontier_pooling e2e_logic_config e2e_query_compute_in_compound e2e_numeric_pattern_dist e2e_test e2e_query_adds"
RUNS=1 sh $D/main/bench/sc1/accept/accept.sh $O $N > $O.accept.out 2>&1; echo "accept rc=$?"
python3 $D/main/bench/sc1/accept/summ.py $O > $O.summ.out 2>&1; echo "summ rc=$?"
echo E2E_DONE
