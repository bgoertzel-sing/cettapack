#!/bin/sh
# C exporter vs Python exporter (Do 2a): byte compare dag/map/err on 13 workloads + 2 suite cases
cd /hive/protomega2/work/tmp/scp1/cx; export PATH=/hive/protomega2/work/toolchain/env/bin:$PATH
gcc -O2 -ffp-contract=off -o t_exp t_exp.c cpx_exp.c cpx_term.c cpx_util.c -lm 2>&1 | grep error | head -5
mkdir -p o; PY=/hive/protomega2/work/cettapack/bench/s1/kernel/export_kb3.py
for n in deductionrevision flyingraven raveninduction base_rate_acceptance_game_pettachainer direct existential_residual machine_failure_inversion raveninduction_implication_pettachainer smokes stationops_fold_inverse toothbrush s0_w3_benchgen s0_w2_wmtm test_explicit_exists test_forward_backward_compose; do
 f=../img/examples/$n.metta; [ -f $f ] || f=../s0/$n.metta; [ -f $f ] || f=../suite/$n.metta
 [ -f ../sn/new.$n.dag ] && [ ! -f o/$n.py.err ] || PYTHONHASHSEED=0 python3 $PY $f o/$n.py.map > o/$n.py.dag 2> o/$n.py.err
 [ -f ../sn/new.$n.dag ] && cp ../sn/new.$n.dag o/$n.py.dag && cp ../sn/new.$n.map o/$n.py.map && cp ../sn/new.$n.err o/$n.py.err
 s=$(date +%s%N); timeout 120 ./t_exp $f o/$n.c.map > o/$n.c.dag 2> o/$n.c.err; rc=$?; ms=$(( ($(date +%s%N)-s)/1000000 ))
 r=""; cmp -s o/$n.py.dag o/$n.c.dag || r="$r dag"; cmp -s o/$n.py.map o/$n.c.map || r="$r map"; cmp -s o/$n.py.err o/$n.c.err || r="$r err"
 echo "$n rc=$rc c_ms=$ms ${r:- BYTE_EQ}"
done
echo CMP_DONE
