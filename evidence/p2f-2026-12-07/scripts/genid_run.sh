#!/bin/sh
# p2f flags-off identity (as P2E's genid_run.sh): suite + 1a programs, gen_lazy + mk_replay (P2C's final captures), this tree with
# CETTAPACK_P2D=0 against main (git archive of origin/main). P2F changes none of the files this exercises; the run checks it.
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2f; D=$P/scratch/p2f
echo "# genid $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) main=$(git -C $P/repos/cettapack rev-parse --short origin/main)"
rm -rf $D/main; mkdir -p $D/main; git -C $P/repos/cettapack archive origin/main bench | tar -x -C $D/main
C=$D/genid_cap; rm -rf $C; mkdir -p $C
for f in $P/scratch/p2c/e2e_final/o/e2e_*.capture.out; do s=$(basename $f .capture.out); s=${s#e2e_}; ln -sf $f $C/test_$s.capture.out; ln -sf $f $C/$s.capture.out; done
for f in $P/scratch/p2c/acc/o/*.capture.out; do ln -sf $f $C/; done
CAPDIR=$C sh $W/bench/sc-cov/p2d_gen_identity.sh $D/main/bench $D/genid_suite $P/scratch/p2b/img $(cat $P/scratch/p2c/suite_files.txt) > $D/genid_suite.log 2>&1
N=""; for n in base_rate_acceptance_game_pettachainer deductionrevision direct existential_residual flyingraven machine_failure_inversion raveninduction raveninduction_implication_pettachainer s0_w2_wmtm s0_w3_benchgen smokes stationops_fold_inverse toothbrush; do N="$N examples/$n.metta"; done
CAPDIR=$C sh $W/bench/sc-cov/p2d_gen_identity.sh $D/main/bench $D/genid_1a $P/scratch/p2b-v2/img $N > $D/genid_1a.log 2>&1
echo "suite: $(grep -c ' SAME' $D/genid_suite.log) SAME, $(grep -vc ' SAME\|GENID_DONE' $D/genid_suite.log) other; 1a: $(grep -c ' SAME' $D/genid_1a.log) SAME, $(grep -vc ' SAME\|GENID_DONE' $D/genid_1a.log) other"
echo GENID_RUN_DONE
