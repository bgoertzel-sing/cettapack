cd /hive/protomega/work/pln-s2/tmp/img-s2; . /hive/protomega/work/cetta-toolchain/env.sh 2>/dev/null
s=$(date +%s%N); CETTA_PETTA_SEARCH_MACHINE=1 timeout 300 ./cetta --lang petta --profile extended --space-engine native examples/s2t5_brag.metta > ../brag/pilot.out 2> ../brag/pilot.err; rc=$?
echo "rc=$rc ms=$(( ($(date +%s%N)-s)/1000000 ))" > ../brag/pilot.time
