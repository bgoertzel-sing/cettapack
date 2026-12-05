#!/bin/sh
# S2 paired RUNS=3: build (export+proofs+wrapper gen) timed per round; arms chainer=examples/<n>.metta, kern=examples/s2t3_<n>.metta; same binary, interleaved; per-run timeout 300s
P=/hive/protomega/work/pln-s2; O=$P/tmp/t3p; NAMES="$(cat $P/tmp/k3/w1.names) s0_w2_wmtm s0_w3_benchgen"
: > $O/times.tsv; : > $O/build.tsv
for r in 1 2 3; do
 cd $P
 for n in $NAMES; do s=$(date +%s%N)
  timeout 300 python3 wt/bench/s1/kernel/export_kb3.py tmp/img-s2/examples/$n.metta tmp/t3b/$n.map > tmp/t3b/$n.dag 2>/dev/null; a=$?
  timeout 300 python3 tmp/proof_proto2.py tmp/t3b/$n.dag tmp/t3b/$n.map > tmp/t3b/$n.proto2.out 2>/dev/null; b=$?
  timeout 60 python3 tmp/t3b/p2m_t3b.py $n >/dev/null 2>&1; c=$?
  timeout 60 python3 tmp/t3b/gen_t3b_wrap.py $n >/dev/null 2>&1; d=$?
  ms=$(( ($(date +%s%N)-s)/1000000 ))
  cmp -s tmp/t3b/$n.dag tmp/t3/$n.dag && q=DAGSAME || q=DAGDIFF
  printf "%s\t%s\t%s\t%s%s%s%s\t%s\n" $r $n $ms $a $b $c $d $q >> $O/build.tsv
 done
 cd $P/tmp/img-s2
 for n in $NAMES; do for arm in chainer kern; do
  [ $arm = chainer ] && f=examples/$n.metta || f=examples/s2t3_$n.metta
  s=$(date +%s%N); CETTA_PETTA_SEARCH_MACHINE=1 timeout 300 ./cetta --lang petta --profile extended --space-engine native $f > $O/$n.$arm.r$r.out 2> $O/$n.$arm.r$r.err; rc=$?
  ms=$(( ($(date +%s%N)-s)/1000000 ))
  printf "%s\t%s\t%s\t%s\t%s\n" $r $n $arm $rc $ms >> $O/times.tsv
 done; done
done
echo done > $O/paired.done
