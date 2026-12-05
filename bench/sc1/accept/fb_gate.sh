#!/bin/sh
# v3.2 fix (e): forced-fallback gate on the acceptance files (acc_<n>.replay.metta, current key/generator).
# Native lookup is disabled (pln-native-answers, pln-native-answers-k and pln-klist return ()), so every query ingests its groups and runs the
# chainer; the stdout must still be byte-identical to plain, same rc. Plain is reused from the acceptance run (r1).
# usage: fb_gate.sh ACC_OUT NAME...   (IMG as in accept.sh)
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples; A=$1; shift; O=$A/fb; mkdir -p $O
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:$LD_LIBRARY_PATH
for n in "$@"; do
  src=$X/acc_$n.replay.metta; fb=$X/acc_$n.replayfb.metta; ref=$A/o/$n.plain.r1.out
  [ -f $src ] && [ -f $ref ] || { echo "$n FB_SKIP (no replay or plain ref)"; continue; }
  sed -e 's/^(= (pln-native-answers-k \$nk \$stmt)$/(= (pln-native-answers-k $nk $stmt) ())\n(= (pln-native-answers-k-off $nk $stmt)/' \
      -e 's/^(= (pln-native-answers \$kb \$stmt)$/(= (pln-native-answers $kb $stmt) ())\n(= (pln-native-answers-off $kb $stmt)/' \
      -e 's/^(= (pln-klist \$nk \$stmt)$/(= (pln-klist $nk $stmt) ())\n(= (pln-klist-off $nk $stmt)/' $src > $fb
  # v3.2 pln-qi reads the kernel list through pln-klist (Do 4 wiring): every native entry point must be disabled
  if ! grep -Eq 'pln-native-answers(-k)?-off|pln-klist-off' $fb || grep -Eq '^\(= \((pln-native-answers(-k)?|pln-klist) \$[a-z]+ \$stmt\)$' $fb; then
    grep -q 'pln-native-answers' $src && echo "$n FB_SUBST_FAILED" || echo "$n FB_NA (chainer-only replay, no native path)"; continue; fi
  s=$(date +%s%N); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout 1800 ./cetta --lang petta --profile extended --space-engine native $fb > $O/$n.fb.out 2> $O/$n.fb.err); rc=$?
  prc=$(grep "^$n plain r1 " $A/log.txt | tail -1 | sed 's/.*rc=\([0-9]*\).*/\1/')
  g=FB_GATE_FAIL; cmp -s $ref $O/$n.fb.out && [ "$rc" = "$prc" ] && g=FB_GATE_PASS
  echo "$n $g rc=$rc plain_rc=$prc ms=$(( ($(date +%s%N)-s)/1000000 )) diff_lines=$(diff $ref $O/$n.fb.out | grep -c '^[<>]')"
done
echo FB_DONE
