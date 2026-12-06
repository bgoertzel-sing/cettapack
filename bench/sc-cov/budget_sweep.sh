#!/bin/sh
# budget_sweep.sh IMG OUT "B1 B2 .." FILE... : p2a review-1 finding 2 (condition (c) vs the query budget).
# For each budget B, a copy of FILE with every (query N KB ..) rewritten to (query B KB ..) is run through run_ref.sh
# (same chainer path as the coverage refs) into OUT/b<B>/. Compare with budget_cmp.py.
IMG=$1; O=$2; BS=$3; shift 3; H=$(cd "$(dirname "$0")" && pwd)
for f in "$@"; do
  d=$(dirname "$f"); b=$(basename "$f" .metta)
  for B in $BS; do
    sed -E "s/\(query [0-9]+ /(query $B /g" "$IMG/$f" > "$IMG/$d/bsw${B}_$b.metta"
    sh "$H/run_ref.sh" "$IMG" "$O/b$B" "$d/bsw${B}_$b.metta" >/dev/null 2>&1
    rm -f "$IMG/$d/bsw${B}_$b.metta" "$IMG/$d/cov_bsw${B}_$b.metta"
  done
done
echo SWEEP_DONE >> "$O/SWEEPLOG"
