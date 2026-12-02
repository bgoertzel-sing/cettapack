#!/bin/sh
P=/hive/protomega/work/pln-s2; O=$P/tmp/t3/pair; : > $O/build.log; : > $O/runs.log
cd $P
for n in $(cat tmp/k3/w1.names); do
 s=$(date +%s%N)
 timeout 300 python3 wt/bench/s1/kernel/export_kb3.py tmp/img-s2/examples/$n.metta $O/$n.map > $O/$n.dag 2>/dev/null; e1=$?
 timeout 120 python3 tmp/proof_proto2.py $O/$n.dag $O/$n.map > $O/$n.proto2.out 2>/dev/null; e2=$?
 timeout 30 python3 $O/proto2metta_pair.py $n > /dev/null 2>&1; e4=$?
 timeout 30 python3 tmp/t3/gen_t3_wrap.py $n > /dev/null 2>&1; e3=$?
 cmp -s $O/$n.dag tmp/t3/$n.dag && d=SAME || d=DIFF
 echo "$n dag_vs_t3=$d build_rc=$e1/$e2/$e4/$e3 build_ms=$(( ($(date +%s%N)-s)/1000000 ))" >> $O/build.log
done
cd $P/tmp/img-s2
for r in 1 2 3; do for n in $(cat $P/tmp/k3/w1.names); do for a in chainer kern; do
 f=examples/$n.metta; [ $a = kern ] && f=examples/s2t3_$n.metta
 s=$(date +%s%N); CETTA_PETTA_SEARCH_MACHINE=1 timeout 300 ./cetta --lang petta --profile extended --space-engine native $f > $O/$n.$a.r$r.out 2>/dev/null; rc=$?
 echo "r$r $n $a rc=$rc ms=$(( ($(date +%s%N)-s)/1000000 ))" >> $O/runs.log
done; done; done
echo done > $O/ALL.done
