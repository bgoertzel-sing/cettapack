#!/bin/sh
# p2a (i), main: worktree bench/sc1/cpx C exporter vs worktree export_kb3.py (with P9) on 13 workloads + 2 suite cases + w4
W=/hive/protomega2/work/p2a-wt; C=$W/bench/sc1/cpx; S=/hive/protomega2/work/tmp/scp1; cd /hive/protomega2/work/tmp/p2a/cx2
export PATH=/hive/protomega2/work/toolchain/env/bin:$PATH
gcc -O2 -ffp-contract=off -o t_exp $C/t_exp.c $C/cpx_exp.c $C/cpx_term.c $C/cpx_util.c -lm 2>&1 | grep error | head -5
mkdir -p o; PY=$W/bench/s1/kernel/export_kb3.py
for n in deductionrevision flyingraven raveninduction base_rate_acceptance_game_pettachainer direct existential_residual machine_failure_inversion raveninduction_implication_pettachainer smokes stationops_fold_inverse toothbrush s0_w3_benchgen s0_w2_wmtm test_explicit_exists test_forward_backward_compose s1_w4; do
 f=$S/img2/examples/$n.metta; [ -f $f ] || f=$S/img/examples/$n.metta; [ -f $f ] || f=$S/s0/$n.metta; [ -f $f ] || f=$S/suite/$n.metta; [ -f $f ] || { echo "$n NOFILE"; continue; }
 PYTHONHASHSEED=0 timeout 120 python3 $PY $f o/$n.py.map > o/$n.py.dag 2> o/$n.py.err
 timeout 120 ./t_exp $f o/$n.c.map > o/$n.c.dag 2> o/$n.c.err; rc=$?
 r=""; cmp -s o/$n.py.dag o/$n.c.dag || r="$r dag"; cmp -s o/$n.py.map o/$n.c.map || r="$r map"; cmp -s o/$n.py.err o/$n.c.err || r="$r err"
 echo "$n rc=$rc ${r:- BYTE_EQ}"
done
echo CMP_DONE
