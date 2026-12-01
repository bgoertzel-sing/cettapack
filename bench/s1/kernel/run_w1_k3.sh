#!/usr/bin/env bash
# w1 paired timing: PeTTaChainer (cold cetta process per example) vs export_kb3 + pln_kernel3 (cold, build counted).
# Usage (from the cettapack worktree root, after bench/s0/build_s0_cetta.sh base):
#   RUNS=3 TIME_BIN=/path/gnutime bench/s1/kernel/run_w1_k3.sh OUTDIR
# Rounds are paired; arm order alternates by round (odd: chainer first, even: kernel first).
# Per round, the kernel arm rebuilds pln_kernel3 from source (build.time) and then times, per example,
# export (EXAMPLE.export.time) and kernel evaluation (EXAMPLE.kernel.time) separately.
set -u
ROOT=$(cd "$(dirname "$0")/../../.." && pwd); K=$ROOT/bench/s1/kernel
OUT=${1:?outdir}; RUNS=${RUNS:-3}; TB=${TIME_BIN:-/usr/bin/time}; CC=${CC:-gcc}; TO=${TIMEOUT:-1800}
IMG=$ROOT/build/s0/image-base
[ -x "$IMG/cetta" ] || { echo "no $IMG/cetta (bench/s0/build_s0_cetta.sh base)" >&2; exit 1; }
W1=(deductionrevision flyingraven raveninduction base_rate_acceptance_game_pettachainer direct existential_residual
    machine_failure_inversion raveninduction_implication_pettachainer smokes stationops_fold_inverse toothbrush)
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)   # absolute: the chainer arm runs from inside the image (a relative OUT lost its outputs)
{ echo "cettapack_head=$(git -C "$ROOT" rev-parse HEAD 2>/dev/null)"; echo "cetta_sha256=$(sha256sum "$IMG/cetta" | cut -d' ' -f1)"
  echo "kernel_src_sha256=$(sha256sum "$K/pln_kernel3.c" "$K/tvf3.h" "$K/export_kb3.py" | cut -d' ' -f1 | paste -sd,)"
  echo "cc=$($CC --version | head -n1) host=$(hostname) date=$(date -u +%FT%TZ) runs=$RUNS"; } > "$OUT/env.txt"
chainer() { local r=$1 d=$OUT/chainer/r$1; mkdir -p "$d"
  for n in "${W1[@]}"; do ( cd "$IMG" && env CETTA_PETTA_SEARCH_MACHINE=1 "$TB" -f '%e %U %S %M' -o "$d/$n.time" \
      timeout "$TO" ./cetta --lang petta --profile extended --space-engine native "examples/$n.metta" > "$d/$n.stdout" 2> "$d/$n.stderr" )
    echo "$?" > "$d/$n.exit"; echo "chainer r$r $n exit=$(cat "$d/$n.exit") time=$(tail -1 "$d/$n.time")"; done; }
kernel() { local r=$1 d=$OUT/kernel/r$1; mkdir -p "$d"
  "$TB" -f '%e %U %S %M' -o "$d/build.time" $CC -O2 -ffp-contract=off -o "$d/pln_kernel3" "$K/pln_kernel3.c" -lm 2> "$d/build.stderr"
  echo "kernel r$r build exit=$? time=$(tail -1 "$d/build.time")"
  for n in "${W1[@]}"; do
    "$TB" -f '%e %U %S %M' -o "$d/$n.export.time" timeout "$TO" python3 "$K/export_kb3.py" "$IMG/examples/$n.metta" "$d/$n.map" > "$d/$n.dag" 2> "$d/$n.export.stderr"; ex=$?
    "$TB" -f '%e %U %S %M' -o "$d/$n.kernel.time" timeout "$TO" "$d/pln_kernel3" "$d/$n.dag" > "$d/$n.k3" 2> "$d/$n.kernel.stderr"; kx=$?
    echo "kernel r$r $n export_exit=$ex kernel_exit=$kx export=$(tail -1 "$d/$n.export.time") kernel=$(tail -1 "$d/$n.kernel.time")"; done
  rm -f "$d/pln_kernel3"; }
for r in $(seq 1 "$RUNS"); do
  if [ $((r % 2)) -eq 1 ]; then chainer "$r"; kernel "$r"; else kernel "$r"; chainer "$r"; fi
done 2>&1 | tee "$OUT/log.txt"
