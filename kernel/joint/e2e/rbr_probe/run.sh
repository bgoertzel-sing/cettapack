#!/bin/sh
# review-1 F4: what the pinned CeTTa chainer (b0e24f9b image, IMG) answers on ChainerGame rule shapes.
#   run.sh [IMG]   copies the probes into IMG/rbr_probe (they import ../petta_chainer) and diffs each answer
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:${LD_LIBRARY_PATH:-}
IMG=${1:-/hive/protomega2/work/tmp/scp1/img2}; H=$(cd $(dirname $0) && pwd); mkdir -p $IMG/rbr_probe; cp $H/*.metta $IMG/rbr_probe/
cd $IMG/rbr_probe; for t in $H/*.metta; do f=$(basename $t .metta)
  CETTA_PETTA_SEARCH_MACHINE=1 timeout 300 ../cetta --lang petta --profile extended --space-engine native $f.metta 2>/dev/null | grep -v '^(rules\|^true\|cgkb MAIN' > $f.got
  if cmp -s $f.got $H/$f.expected; then echo "$f same ($(wc -l < $f.got) answers)"; else echo "$f DIFFERS"; fi; done
