P=/hive/protomega/work/pln-s2; cd $P/tmp/img-s2; . /hive/protomega/work/cetta-toolchain/env.sh 2>/dev/null
T(){ s=$(date +%s%N); "$@"; r=$?; echo "$r $(( ($(date +%s%N)-s)/1000000 ))"; }
for r in 1 2 3; do
 a=$(T sh -c 'CETTA_PETTA_SEARCH_MACHINE=1 timeout 300 ./cetta --lang petta --profile extended --space-engine native examples/base_rate_acceptance_game_pettachainer.metta > /dev/null 2>&1')
 e=$(T sh -c "timeout 300 python3 $P/tmp/k3/export_kb3s2_R1U.py $P/tmp/brag/brag_q.metta $P/tmp/t3/brag_r1u.map > $P/tmp/t3/brag_r1u.dag 2>/dev/null")
 b=$(T sh -c 'CETTA_PETTA_SEARCH_MACHINE=1 timeout 300 ./cetta --lang petta --profile extended --space-engine native examples/s2t5_brag.metta > /dev/null 2>&1')
 echo "r$r chainer(rc ms)=$a export=$e native=$b" >> $P/tmp/brag/paired.txt
done; echo DONE >> $P/tmp/brag/paired.txt
