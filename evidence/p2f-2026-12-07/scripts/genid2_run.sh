#!/bin/sh
# p2f flags-off identity, corrected (genid_run.sh compared against CETTAPACK_P2D=0, which main a4a538f no longer equals since
# P2D merged default-on; its summary also grepped ' SAME' on lines that list differing files). Here: tree at default flags
# (P2F unset) against main a4a538f, suite + 1a, gen_lazy + mk_replay on P2C's final captures. A line counts SAME only if it is
# exactly "<name> SAME". Negative control: the old run (CETTAPACK_P2D=0) differs on every program, so the comparison detects a change.
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2f; D=$P/scratch/p2f
echo "# genid2 $(date -u +%FT%TZ) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) main=$(git -C $P/repos/cettapack rev-parse --short origin/main)"
rm -rf $D/main; mkdir -p $D/main; git -C $P/repos/cettapack archive a4a538f bench | tar -x -C $D/main
C=$D/genid_cap
CAPDIR=$C sh $D/p2f_gen_identity.sh $D/main/bench $D/genid2_suite $P/scratch/p2b/img $(cat $P/scratch/p2c/suite_files.txt) > $D/genid2_suite.log 2>&1
N=""; for n in base_rate_acceptance_game_pettachainer deductionrevision direct existential_residual flyingraven machine_failure_inversion raveninduction raveninduction_implication_pettachainer s0_w2_wmtm s0_w3_benchgen smokes stationops_fold_inverse toothbrush; do N="$N examples/$n.metta"; done
CAPDIR=$C sh $D/p2f_gen_identity.sh $D/main/bench $D/genid2_1a $P/scratch/p2b-v2/img $N > $D/genid2_1a.log 2>&1
for s in suite 1a; do L=$D/genid2_$s.log; echo "$s: $(grep -Ec '^[^ ]+ SAME$' $L) SAME, $(grep -Evc '^[^ ]+ SAME$|^GENID_DONE$' $L) other (of $(grep -vc '^GENID_DONE$' $L))"; grep -Ev '^[^ ]+ SAME$|^GENID_DONE$' $L | sed 's/^/  OTHER /'; done
echo GENID2_DONE
