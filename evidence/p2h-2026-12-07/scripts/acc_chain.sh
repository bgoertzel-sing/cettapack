#!/bin/sh
# p2h (from P2G's acc_chain.sh): 1a acceptance RUNS=3 through the P2F router (accept_p2f.sh, P2F_EDIT=1, P2H_CONTRACT default 1),
# summ_p2e, forced-fallback gate, TV-EQ, proof check. Image from make_image.sh with P2C's cetta-sc1 (P2H patches no CeTTa source).
set -u
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2h; D=$P/scratch/p2h; A=$W/bench/sc1/accept
CETTA=${CETTA:?sc1 cetta binary}; TAG=${TAG:-acc}
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export P2G_GENINC_CHECK=1 IMG=$D/img_$TAG; export TCC=${TCC:-$D/t_cc} FE_CHECK=${FE_CHECK:-$D/fe_check} P2F_EDIT=${P2F_EDIT:-1}
CHAINER_REPO=$P/scratch/survey/PeTTaChainer PETTA_REPO=$P/scratch/survey/PeTTa WMTM_FIXTURE=$P/scratch/survey/wmtm/tests/fixtures/synthetic/wmtm_state.json sh $W/bench/sc1/make_image.sh $IMG $CETTA > $D/make_image_$TAG.log 2>&1 || { echo IMG_FAIL; exit 1; }
N="base_rate_acceptance_game_pettachainer deductionrevision direct existential_residual flyingraven machine_failure_inversion raveninduction raveninduction_implication_pettachainer s0_w2_wmtm s0_w3_benchgen smokes stationops_fold_inverse toothbrush"
O=$D/$TAG; L=$D/${TAG}_chain.log; rm -rf $O; export P2D_MEMO=$O/idmemo
echo "start $(date -u +%T) load=$(cut -d' ' -f1 /proc/loadavg) cetta=$(sha256sum $CETTA | cut -c1-16) tcc=$(sha256sum $TCC | cut -c1-16) head=$(git -C $W rev-parse --short HEAD) p2f=$P2F_EDIT p2h=${P2H_CONTRACT:-1}" > $L
RUNS=3 sh $A/accept_p2f.sh $O $N > $O.accept.out 2>&1; echo "accept rc=$? $(date -u +%T)" >> $L
python3 $A/summ_p2e.py $O > $O.summ.out 2>&1; echo "summ rc=$?" >> $L
sh $A/fb_gate.sh $O $N > $O.fb.out 2>&1; echo "fb rc=$? $(date -u +%T)" >> $L
sh $A/run_tveq.sh $O $N > $O.tveq.out 2>&1; echo "tveq rc=$? $(date -u +%T)" >> $L
python3 $A/proof_check.py $O $N > $O.proof.out 2>&1; echo "proof rc=$? $(date -u +%T)" >> $L
echo ACC_CHAIN_DONE >> $L
