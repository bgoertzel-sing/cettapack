#!/bin/sh
# p2c flags-off identity of the router's offline steps vs main 1217669 (scratch/p2c/main/bench): suite + 1a programs
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2c; D=$P/scratch/p2c; T=${1:-2}
echo "# genid $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l)"
sh $W/bench/sc-cov/p2c_gen_identity.sh $D/main/bench $D/genid_suite$T $P/scratch/p2b/img $(cat $D/suite_files.txt) > $D/genid_suite$T.log 2>&1
N=""; for n in base_rate_acceptance_game_pettachainer deductionrevision direct existential_residual flyingraven machine_failure_inversion raveninduction raveninduction_implication_pettachainer s0_w2_wmtm s0_w3_benchgen smokes stationops_fold_inverse toothbrush; do N="$N examples/$n.metta"; done
sh $W/bench/sc-cov/p2c_gen_identity.sh $D/main/bench $D/genid_1a$T $P/scratch/p2b-v2/img $N > $D/genid_1a$T.log 2>&1
echo "suite: $(grep -c ' SAME' $D/genid_suite$T.log) SAME, $(grep -c ' DIFF' $D/genid_suite$T.log) DIFF; 1a: $(grep -c ' SAME' $D/genid_1a$T.log) SAME, $(grep -c ' DIFF' $D/genid_1a$T.log) DIFF"
echo GENID_RUN_DONE
