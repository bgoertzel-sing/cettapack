#!/bin/bash
# S1 follow-on timing on pop-os: chainer vs demand/supply kernel, RUNS=5 paired, cold processes.
# Usage (from the cettapack worktree root, after bench/s0/build_s0_cetta.sh base):
#   RUNS=5 bench/s1/run_s1_popos.sh OUTDIR
# Every workload is paired per round with the arm order alternating (odd round: chainer first, even: kernel
# first): w1 through kernel/run_w1_k3.sh, w3 and w4 through kernel/run_pair_k2.sh (review 3 finding 1; the
# earlier version ran all chainer w3/w4 runs first, then all kernel runs). The kernel side is rebuilt every
# round and its build, export and query times are recorded separately and all counted.
# Produces OUTDIR/{w1,w3,w4}/..., OUTDIR/SUMMARY.txt (kernel/sum_s1_popos.py, recomputable from the time
# files) and OUTDIR/SHA256SUMS. Exit 1 if any equivalence check fails.
set -u
ROOT=$(cd "$(dirname "$0")/../.." && pwd); OUT=${1:?OUTDIR}; RUNS=${RUNS:-5}
export TIME_BIN=${TIME_BIN:-/usr/bin/time}; K=$ROOT/bench/s1/kernel; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
IMG=$ROOT/build/s0/image-base
# 1. w4 workload (seed committed in gen_w4.py; expected sha256 prefix 45a0711a)
python3 "$ROOT/bench/s1/gen_w4.py" --out "$OUT/s1_w4.metta" || exit 1
sha256sum "$OUT/s1_w4.metta" | grep -q '^45a0711a' || { echo "w4 sha256 mismatch" >&2; exit 1; }
# 2. image-base and the w3 workload, prepared by the S0 runner with RUNS=0 (no chainer runs here)
RUNS=0 bash "$ROOT/bench/s0/run_workloads.sh" base "$OUT/image" w3-benchgen > "$OUT/image.log" 2>&1 || { cat "$OUT/image.log"; exit 1; }
cp "$IMG/examples/s0_w3_benchgen.metta" "$OUT/s0_w3_benchgen.metta"
FAIL=0
# 3. w1 end to end through export_kb3 + pln_kernel3 (paired, alternating; 11 examples timed, 8 in scope)
RUNS=$RUNS bash "$K/run_w1_k3.sh" "$OUT/w1" > "$OUT/w1.log" 2>&1
# 3b. w1 answer check per round: kernel vs the chainer's actual printed values of that round (check_w1_k3.py)
W1FAIL=0; : > "$OUT/w1/CHECK.txt"
for r in $(seq 1 "$RUNS"); do
  echo "== r$r" >> "$OUT/w1/CHECK.txt"
  python3 "$K/check_w1_k3.py" "$OUT/w1/kernel/r$r" "$OUT/w1/chainer/r$r" >> "$OUT/w1/CHECK.txt" 2>&1 || W1FAIL=1
done
echo "w1_check_fail=$W1FAIL" >> "$OUT/w1/CHECK.txt"; [ $W1FAIL = 0 ] || FAIL=1
# 4. w3 and w4, paired and alternating (run_pair_k2.sh), answers bit-exact per round
RUNS=$RUNS bash "$K/run_pair_k2.sh" "$OUT/w3" "$IMG/examples/s0_w3_benchgen.metta" s0_w3_benchgen > "$OUT/w3.log" 2>&1 || FAIL=1
RUNS=$RUNS bash "$K/run_pair_k2.sh" "$OUT/w4" "$OUT/s1_w4.metta" s1_w4 > "$OUT/w4.log" 2>&1 || FAIL=1
# 5. summary from the time files
python3 "$K/sum_s1_popos.py" "$OUT" "$RUNS" > "$OUT/SUMMARY.txt" || FAIL=1
( cd "$OUT" && find . -type f ! -name SHA256SUMS ! -name '*.metta' -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
cat "$OUT/SUMMARY.txt"
[ "$FAIL" = 0 ] || { echo "S1 POP-OS RUN: A CHECK FAILED (see w1/CHECK.txt, w3/answers.txt, w4/answers.txt)"; exit 1; }
