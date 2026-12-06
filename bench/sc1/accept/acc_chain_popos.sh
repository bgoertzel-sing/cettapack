#!/bin/sh
# p2b: 1a acceptance chain on pop-os (as evidence/p2a-2026-12-05/review1/acc4/acc4_chain.sh): accept.sh RUNS=3, summ.py,
# fb_gate.sh, run_tveq.sh, proof_check.py, one heavy run at a time; waits while load1 >= 8.
# usage: acc_chain_popos.sh IMG TCC OUTDIR
IMG=$1; TCC=$2; O=$3; A=$(cd "$(dirname "$0")" && pwd); mkdir -p $O
N="base_rate_acceptance_game_pettachainer deductionrevision direct existential_residual flyingraven machine_failure_inversion raveninduction raveninduction_implication_pettachainer s0_w2_wmtm s0_w3_benchgen smokes stationops_fold_inverse toothbrush"
export IMG TCC
while [ $(cut -d. -f1 /proc/loadavg) -ge 8 ]; do sleep 30; done
echo "start $(date -u +%T) load=$(cut -d' ' -f1 /proc/loadavg) head=$(git -C $A rev-parse --short HEAD)" > $O/acc_chain.log
RUNS=3 sh $A/accept.sh $O/acc $N > $O/accept.out 2>&1; echo "accept rc=$? $(date -u +%T)" >> $O/acc_chain.log
python3 $A/summ.py $O/acc > $O/summ.txt 2>&1; echo "summ rc=$?" >> $O/acc_chain.log
sh $A/fb_gate.sh $O/acc $N > $O/fb.txt 2>&1; echo "fb rc=$? $(date -u +%T)" >> $O/acc_chain.log
sh $A/run_tveq.sh $O/tveq $N > $O/tveq.txt 2>&1; echo "tveq rc=$? $(date -u +%T)" >> $O/acc_chain.log
python3 $A/proof_check.py $O/acc $N > $O/proof.txt 2>&1; echo "proof rc=$? $(date -u +%T)" >> $O/acc_chain.log
echo ACC_CHAIN_DONE >> $O/acc_chain.log
