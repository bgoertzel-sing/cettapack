#!/bin/sh
cd /hive/protomega/work/pln-s2
O=tmp/t3; : > $O/proto.log
for n in $(cat tmp/k3/w1.names); do
s=$(date +%s%N); timeout 120 python3 tmp/proof_proto2.py $O/$n.dag $O/$n.map > $O/$n.proto2.out 2> $O/$n.proto2.err; e=$?
python3 $O/proto2metta_t3.py $n 2>> $O/$n.proto2.err; c=$?
cmp -s $O/$n.proofs.metta tmp/k3/$n.proofs.metta && p=SAME_AS_K3 || p=DIFF_K3
echo "$n proto_rc=$e conv_rc=$c ms=$(( ($(date +%s%N)-s)/1000000 )) proofs=$p" >> $O/proto.log
done
echo done > $O/proto.done
