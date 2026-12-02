#!/bin/sh
# Reproduce the S1 traced firing counts (docs/PLN_KERNEL_S1.md section 1).
# Usage: CHAINER_SRC=<PeTTaChainer clone> OUT=<dir> sh bench/s1/trace/run_trace.sh
# Applies patches 0001-0005 on top of PeTTaChainer b0e24f9b in a throwaway branch,
# runs w1-w3 once through the unchanged S0 runner (RUNS=1), then tallies.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../.." && pwd)
: "${CHAINER_SRC:?set CHAINER_SRC to a PeTTaChainer clone}"; OUT=${OUT:-$ROOT/../s1trace-out}
GIT=${GIT:-git}
$GIT -C "$CHAINER_SRC" checkout -q -B s1-trace b0e24f9b9d7106ccabf51917f1703abf3ab8c570
$GIT -C "$CHAINER_SRC" -c user.name=s1 -c user.email=s1@local am -q "$HERE"/000*.patch
REV=$($GIT -C "$CHAINER_SRC" rev-parse HEAD)
mkdir -p "$OUT"; cd "$ROOT"
CHAINER_REPO="$CHAINER_SRC" CHAINER_REV="$REV" RUNS=1 bash bench/s0/run_workloads.sh s1trace "$OUT"
cd "$OUT" && python3 "$HERE/tally_fires.py" "$OUT" && python3 "$HERE/fold_tally.py" "$OUT"
# Gate: drop (cpu-fire|cpu-out|fold-fire) lines; the rest must equal the untraced stdout.
