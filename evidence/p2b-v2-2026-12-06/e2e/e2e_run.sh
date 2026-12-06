#!/bin/sh
# p2b-v2: the P5/P7 suite files through the live 1a router (accept.sh RUNS=1 + summ.py), on a copy of the acceptance image.
# Shows whether the router serves them in process (routed) and that the replay gate holds (output = plain chainer).
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2b-v2; D=$P/scratch/p2b-v2
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export IMG=$D/img_e2e TCC=$D/t_cc; O=$D/e2e; rm -rf $O
N="e2e_frontier_pooling e2e_logic_config e2e_query_compute_in_compound e2e_numeric_pattern_dist e2e_test e2e_query_adds"
RUNS=1 sh $W/bench/sc1/accept/accept.sh $O $N > $O.accept.out 2>&1; echo "accept rc=$?"
python3 $W/bench/sc1/accept/summ.py $O > $O.summ.out 2>&1; echo "summ rc=$?"
echo E2E_DONE
