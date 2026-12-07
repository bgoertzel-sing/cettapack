#!/bin/sh
# p4a (t-2026-12-07-cettapack-sc-p4a-w2-intervals): a copy of P3B's script with the paths of this task (wt/p4a, scratch/p4a, t_cc of this tree, main 33f6af8)
# p3a (from P2H's acc_chain.sh): 1a acceptance RUNS=3 through the P2F router (accept_p2f.sh, P2F_EDIT=1, P2H and P3A on by
# default), summ_p2e, forced-fallback gate, TV-EQ, proof check. Image: a copy of P2H's img_acc_rep1 (make_image.sh output with
# P2C's cetta-sc1, sha 40a16c29; P3A changes no CeTTa source), its acc_* files removed.
set -u
. /home/openclaw/research-agent/projects/cettapack/scratch/p4a/env.sh
TAG=${TAG:-acc_rep1}
export P2G_GENINC_CHECK=1 IMG=$D/img_acc P2F_EDIT=${P2F_EDIT:-1}
N="base_rate_acceptance_game_pettachainer deductionrevision direct existential_residual flyingraven machine_failure_inversion raveninduction raveninduction_implication_pettachainer s0_w2_wmtm s0_w3_benchgen smokes stationops_fold_inverse toothbrush"
O=$D/$TAG; L=$D/${TAG}_chain.log; rm -rf $O; export P2D_MEMO=$O/idmemo; rm -f $IMG/examples/acc_*
echo "start $(date -u +%T) load=$(cut -d' ' -f1 /proc/loadavg) cetta=$(sha256sum $IMG/cetta | cut -c1-16) tcc=$(sha256sum $TCC | cut -c1-16) tcert=$(sha256sum $P3A_TCERT | cut -c1-16) head=$(git -C $W rev-parse --short HEAD) p2f=$P2F_EDIT p2h=${P2H_CONTRACT:-1} p3a=${P3A_CERT:-1} p3b_checkd=${P3B_CHECKD:-1}" > $L
RUNS=3 sh $A/accept_p2f.sh $O $N > $O.accept.out 2>&1; echo "accept rc=$? $(date -u +%T)" >> $L
python3 $A/summ_p2e.py $O > $O.summ.out 2>&1; echo "summ rc=$?" >> $L
sh $A/fb_gate.sh $O $N > $O.fb.out 2>&1; echo "fb rc=$? $(date -u +%T)" >> $L
sh $A/run_tveq.sh $O $N > $O.tveq.out 2>&1; echo "tveq rc=$? $(date -u +%T)" >> $L
python3 $A/proof_check.py $O $N > $O.proof.out 2>&1; echo "proof rc=$? $(date -u +%T)" >> $L
echo ACC_CHAIN_DONE >> $L
