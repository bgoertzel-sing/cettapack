#!/bin/sh
# Do 2a: semi-naive exporter vs Do 8 exporter, byte compare + time, 13 workloads
cd /hive/protomega2/work/tmp/scp1; mkdir -p sn; NEW=/hive/protomega2/work/cettapack/bench/s1/kernel/export_kb3.py
for n in deductionrevision flyingraven raveninduction base_rate_acceptance_game_pettachainer direct existential_residual machine_failure_inversion raveninduction_implication_pettachainer smokes stationops_fold_inverse toothbrush s0_w3_benchgen s0_w2_wmtm; do
 f=img/examples/$n.metta; [ -f $f ] || f=s0/$n.metta
 for v in old new; do X=$NEW; [ $v = old ] && X=export_kb3_do8.py
  s=$(date +%s%N); PYTHONHASHSEED=0 timeout 600 python3 $X $f sn/$v.$n.map > sn/$v.$n.dag 2> sn/$v.$n.err; rc=$?; e=$(( ($(date +%s%N)-s)/1000000 ))
  echo "$n $v rc=$rc ms=$e"
 done
 cmp -s sn/old.$n.dag sn/new.$n.dag && cmp -s sn/old.$n.map sn/new.$n.map && cmp -s sn/old.$n.err sn/new.$n.err && echo "$n BYTE_EQ" || echo "$n DIFF"
done
echo SN_DONE
