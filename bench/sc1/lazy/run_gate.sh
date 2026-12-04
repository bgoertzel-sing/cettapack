#!/bin/sh
# usage: run_gate.sh NAME... : whole-file gate (acceptance 7).
#  plain   = chainer-only reference (stdout + rc), reused if $O/NAME.plain.out exists and REUSE_PLAIN=1
#  capture = cold run = the chainer-only program with each static compileadd's results tagged (cap J (...)); expanded, it must equal plain
#  replay  = warm routed file: static compileadd results replayed, queries answered in place, KB ingested lazily
#  route   = warm routed file without replay (static compileadd results not printed)
# gate: routed-exact iff stdout byte-identical to plain and same rc.
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples; O=${O:-/hive/protomega2/work/tmp/scp1/route}; mkdir -p $O
H=$(cd $(dirname $0) && pwd)
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:$LD_LIBRARY_PATH
run() { n=$1; a=$2; f=$3; s=$(date +%s%N); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout 1200 ./cetta --lang petta --profile extended --space-engine native $f > $O/$n.$a.out 2> $O/$n.$a.err); rc=$?; echo $rc > $O/$n.$a.rc
  echo "$n $a rc=$rc ms=$(( ($(date +%s%N)-s)/1000000 )) lines=$(wc -l < $O/$n.$a.out)"; }
gate() { n=$1; a=$2; cmp -s $O/$n.plain.out $O/$n.$a.out && cmp -s $O/$n.plain.rc $O/$n.$a.rc && echo "$n $a GATE_PASS" || echo "$n $a GATE_FAIL (diff lines: $(diff $O/$n.plain.out $O/$n.$a.out | grep -c '^[<>]'))"; }
for n in "$@"; do
 [ "$REUSE_PLAIN" = 1 ] && [ -f $O/$n.plain.out ] && [ -f $O/$n.plain.rc ] || run $n plain $X/$n.metta
 [ "$REUSE_CAPTURE" = 1 ] && [ -f $O/$n.capture.rc ] || run $n capture $X/lz_$n.capture.metta
 python3 $H/mk_replay.py $X/lz_$n $O/$n.capture.out $O/$n.capexp.out
 cmp -s $O/$n.plain.out $O/$n.capexp.out && cmp -s $O/$n.plain.rc $O/$n.capture.rc && echo "$n CAPTURE_EXPANDS_TO_PLAIN" || echo "$n CAPTURE_MISMATCH (diff lines: $(diff $O/$n.plain.out $O/$n.capexp.out | grep -c '^[<>]'))"
 run $n replay $X/lz_$n.replay.metta
 run $n route $X/lz_$n.route.metta
 gate $n replay; gate $n route
 # forced-fallback fixture: native lookup disabled, so every query ingests its groups and runs the chainer
 if [ "$FB" = 1 ]; then
  sed 's/^(= (pln-native-any \$kb \$nk \$stmt)$/(= (pln-native-any $kb $nk $stmt) ())\n(= (pln-native-any-off $kb $nk $stmt)/' $X/lz_$n.replay.metta > $X/lz_$n.replayfb.metta
  grep -c 'pln-native-any-off' $X/lz_$n.replayfb.metta >/dev/null || echo "$n replayfb SUBST_FAILED"
  run $n replayfb $X/lz_$n.replayfb.metta; gate $n replayfb
 fi
done
echo GATE_DONE
