#!/bin/sh
# usage: e2e.sh  (after build) -- A vs B outputs for 15 programs
cd /hive/protomega2/work/tmp/scp1/e2e; C=/hive/protomega2/work/build-scp1/cetta-src; O=../cx/o
. /hive/protomega2/work/toolchain/env.sh 2>/dev/null; export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:$LD_LIBRARY_PATH
for n in deductionrevision flyingraven raveninduction base_rate_acceptance_game_pettachainer direct existential_residual machine_failure_inversion raveninduction_implication_pettachainer smokes stationops_fold_inverse toothbrush s0_w3_benchgen s0_w2_wmtm test_explicit_exists test_forward_backward_compose; do
 f=../img/examples/$n.metta; [ -f $f ] || f=../s0/$n.metta; [ -f $f ] || f=../suite/$n.metta
 nq=$(python3 gen_e2e.py $f $O/$n.py.dag $O/$n.py.map $n)
 for a in A B; do s=$(date +%s%N); (cd $C && timeout 120 ./cetta --lang petta --profile extended --space-engine native /hive/protomega2/work/tmp/scp1/e2e/$n.$a.metta > /hive/protomega2/work/tmp/scp1/e2e/$n.$a.out 2> /hive/protomega2/work/tmp/scp1/e2e/$n.$a.err); eval rc$a=$?; eval ms$a=$(( ($(date +%s%N)-s)/1000000 )); done
 cmp -s $n.A.out $n.B.out && r=OUT_EQ || r=OUT_DIFF
 echo "$n nq=$nq rcA=$rcA rcB=$rcB msA=$msA msB=$msB $r answers=$(grep -c stv $n.A.out)"
done
echo E2E_DONE
