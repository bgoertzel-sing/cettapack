#!/bin/sh
# sc-p1 acceptance 8: exporter determinism. For each example, export with the committed exporter (OLD = git HEAD's
# export_kb3.py, or OLD_EXPORTER) and the fixed one (NEW), under PYTHONHASHSEED 0, 1, 2 and random; print dag/map sha.
#   bench/sc1/det_export.sh IMG OUTDIR [names...]
ROOT=$(cd "$(dirname "$0")/../.." && pwd); IMG=${1:?img}; OUT=${2:?out}; shift 2
mkdir -p "$OUT"
NEW=$ROOT/bench/s1/kernel/export_kb3.py
OLD=${OLD_EXPORTER:-$OUT/export_kb3.old.py}
[ -f "$OLD" ] || git -C "$ROOT" show 7e6f5ab:bench/s1/kernel/export_kb3.py > "$OLD"
NAMES=${*:-"deductionrevision flyingraven raveninduction base_rate_acceptance_game_pettachainer direct existential_residual machine_failure_inversion raveninduction_implication_pettachainer smokes stationops_fold_inverse toothbrush s0_w3_benchgen s0_w2_wmtm"}
for n in $NAMES; do for v in old new; do for seed in 0 1 2 random; do
  [ $v = old ] && X=$OLD || X=$NEW
  s=$(date +%s%N)
  PYTHONHASHSEED=$seed timeout 600 python3 "$X" "$IMG/examples/$n.metta" "$OUT/$n.$v.$seed.map" > "$OUT/$n.$v.$seed.dag" 2> "$OUT/$n.$v.$seed.err"; rc=$?
  ms=$(( ($(date +%s%N)-s)/1000000 ))
  printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\n" "$n" $v $seed $rc $ms "$(sha256sum < "$OUT/$n.$v.$seed.dag" | cut -c1-16)" "$(sha256sum < "$OUT/$n.$v.$seed.map" | cut -c1-16)"
done; done; done
echo DET_DONE
