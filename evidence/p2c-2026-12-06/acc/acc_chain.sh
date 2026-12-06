#!/bin/sh
# p2c: 1a acceptance RUNS=3 (same chain as scratch/p2a-rebase/acc_chain.sh and evidence/p2b-v2-2026-12-06/acc/acc_chain.sh), pop-os paths:
# image from make_image.sh with the p2c sc1 cetta (a9b3a811 stack + p2c 0013 + p2c 0014), t_cc built from this branch's bench/sc1/cpx.
set -u
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2c; D=$P/scratch/p2c; A=$W/bench/sc1/accept
CETTA=${CETTA:?sc1 cetta binary}; TAG=${TAG:-acc}
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
export IMG=$D/img_$TAG; export TCC=${TCC:-$D/t_cc}
CHAINER_REPO=$P/scratch/survey/PeTTaChainer PETTA_REPO=$P/scratch/survey/PeTTa WMTM_FIXTURE=$P/scratch/survey/wmtm/tests/fixtures/synthetic/wmtm_state.json sh $W/bench/sc1/make_image.sh $IMG $CETTA > $D/make_image_$TAG.log 2>&1 || { echo IMG_FAIL; exit 1; }
N="base_rate_acceptance_game_pettachainer deductionrevision direct existential_residual flyingraven machine_failure_inversion raveninduction raveninduction_implication_pettachainer s0_w2_wmtm s0_w3_benchgen smokes stationops_fold_inverse toothbrush"
for n in $N; do [ -f $IMG/examples/$n.metta ] || echo "MISSING $n"; done
O=$D/$TAG; L=$D/${TAG}_chain.log
while [ $(cut -d. -f1 /proc/loadavg) -ge 8 ]; do sleep 30; done
echo "start $(date -u +%T) load=$(cut -d' ' -f1 /proc/loadavg) cetta=$(sha256sum $CETTA | cut -c1-16) tcc=$(sha256sum $TCC | cut -c1-16) head=$(git -C $W rev-parse --short HEAD)" > $L
RUNS=3 sh $A/accept.sh $O $N > $O.accept.out 2>&1; echo "accept rc=$? $(date -u +%T)" >> $L
python3 $A/summ.py $O > $O.summ.out 2>&1; echo "summ rc=$?" >> $L
sh $A/fb_gate.sh $O $N > $O.fb.out 2>&1; echo "fb rc=$? $(date -u +%T)" >> $L
sh $A/run_tveq.sh $O $N > $O.tveq.out 2>&1; echo "tveq rc=$? $(date -u +%T)" >> $L
python3 $A/proof_check.py $O $N > $O.proof.out 2>&1; echo "proof rc=$? $(date -u +%T)" >> $L
echo ACC_CHAIN_DONE >> $L
