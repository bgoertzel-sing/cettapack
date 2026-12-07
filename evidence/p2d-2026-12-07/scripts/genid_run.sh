#!/bin/sh
# p2d flags-off identity run: suite programs and 1a programs, gen_lazy + mk_replay (on P2C's final captures) vs main 1a50f24
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2d; D=$P/scratch/p2d
echo "# genid $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l)"
C=$D/genid_cap; rm -rf $C; mkdir -p $C
for f in $P/scratch/p2c/e2e_final/o/e2e_*.capture.out; do s=$(basename $f .capture.out); s=${s#e2e_}; ln -sf $f $C/test_$s.capture.out; ln -sf $f $C/$s.capture.out; done
for f in $P/scratch/p2c/acc/o/*.capture.out; do ln -sf $f $C/; done
CAPDIR=$C sh $W/bench/sc-cov/p2d_gen_identity.sh $D/main/bench $D/genid_suite $P/scratch/p2b/img $(cat $P/scratch/p2c/suite_files.txt) > $D/genid_suite.log 2>&1
N=""; for n in base_rate_acceptance_game_pettachainer deductionrevision direct existential_residual flyingraven machine_failure_inversion raveninduction raveninduction_implication_pettachainer s0_w2_wmtm s0_w3_benchgen smokes stationops_fold_inverse toothbrush; do N="$N examples/$n.metta"; done
CAPDIR=$C sh $W/bench/sc-cov/p2d_gen_identity.sh $D/main/bench $D/genid_1a $P/scratch/p2b-v2/img $N > $D/genid_1a.log 2>&1
echo "suite: $(grep -c ' SAME' $D/genid_suite.log) SAME, $(grep -vc ' SAME\|GENID_DONE' $D/genid_suite.log) other; 1a: $(grep -c ' SAME' $D/genid_1a.log) SAME, $(grep -vc ' SAME\|GENID_DONE' $D/genid_1a.log) other"
echo GENID_RUN_DONE
