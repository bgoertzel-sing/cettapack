#!/bin/sh
cd /hive/protomega/work/pln-s2
for n in s0_w2_wmtm s0_w3_benchgen; do s=$(date +%s%N); timeout 300 python3 tmp/proof_proto2.py tmp/t3/$n.dag tmp/t3/$n.map > tmp/t3/$n.proto2.out 2> tmp/t3/$n.proto2.err; r=$?; timeout 60 python3 tmp/t3/proto2metta_t3.py $n > /dev/null 2> tmp/t3/$n.p2m.err; echo "$n proto2_rc=$r p2m_rc=$? ms=$(( ($(date +%s%N)-s)/1000000 ))" >> tmp/t3/p23.log; done
echo done > tmp/t3/p23.done
