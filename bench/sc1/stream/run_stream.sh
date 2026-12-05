#!/bin/sh
# run the Do 4 fixture arms in the S2 image; check answer lines vs the plain run
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; O=${O:-/hive/protomega2/work/tmp/scp1/stream}; mkdir -p $O
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:$LD_LIBRARY_PATH
G=$(cd $(dirname $0) && pwd)/gen_stream.py
run() { a=$1; s=$(date +%s%N)
 (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout 1200 ./cetta --lang petta --profile extended --space-engine native examples/fx_stream_$a.metta > $O/$a.out 2> $O/$a.err); rc=$?
 grep '^(answer ' $O/$a.out > $O/$a.ans; grep '^(route ' $O/$a.out > $O/$a.route
 echo "$a rc=$rc ms=$(( ($(date +%s%N)-s)/1000000 )) answers=$(wc -l < $O/$a.ans) uniq=$(sort -u $O/$a.ans | wc -l) $(cat $O/$a.route)"; }
python3 $G $IMG/examples/smokes.metta $IMG/examples >/dev/null; run plain
ARMS=$(python3 $G $IMG/examples/smokes.metta $IMG/examples $O/plain.ans)
for a in $ARMS; do [ $a = plain ] || run $a; done
for a in $(echo $ARMS | tr ' ' '\n' | grep -E '^(native|partial)'); do cmp -s $O/plain.ans $O/$a.ans && echo "$a EQ_PLAIN" || echo "$a DIFF_PLAIN"; done
grep -q 'route refused' $O/refuse.route && [ $(wc -l < $O/refuse.ans) -eq 1 ] && echo "refuse REFUSED_OK" || echo "refuse BAD"
echo STREAM_DONE
