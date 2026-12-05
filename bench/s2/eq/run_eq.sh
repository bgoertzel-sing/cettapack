#!/usr/bin/env bash
# S2 equivalence + paired timing: PeTTaChainer (cold cetta, image-base) vs in-process kernel with chainer fallback
# (cold cetta built with the upstream/ PLN patches). Out-of-scope queries fall back to the chainer inside the same
# process and are timed as part of the inproc arm (no query is dropped).
# Usage (from the cettapack worktree root):
#   RUNS=3 TIME_BIN=/path/gnutime INPROC_IMG=<patched image dir> [INPROC_ENV='VAR=1 ...'] [INPROC_BUILD=<build.time file>] \
#     bench/s2/eq/run_eq.sh OUTDIR [WORKLOADS...]
# ONLY=ex1,ex2 restricts to those example names (pilot runs).
# WORKLOADS default: w1 w2 w3 w4. Rounds are paired; arm order alternates (odd: chainer first, even: inproc first).
# Per example: <arm>/rN/<ex>.{stdout,stderr,exit,time}; inproc stderr carries the routing lines (kernel|chainer per query).
set -u
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
OUT=${1:?outdir}; shift; RUNS=${RUNS:-3}; TB=${TIME_BIN:-/usr/bin/time}; TO=${TIMEOUT:-3600}
BASE=${BASE_IMG:-$ROOT/build/s0/image-base}; INP=${INPROC_IMG:?set INPROC_IMG to the patched cetta image dir}; IENV=${INPROC_ENV:-}
[ -x "$BASE/cetta" ] || { echo "no $BASE/cetta" >&2; exit 1; }; [ -x "$INP/cetta" ] || { echo "no $INP/cetta" >&2; exit 1; }
WL=("$@"); [ ${#WL[@]} -eq 0 ] && WL=(w1 w2 w3 w4)
W1=(deductionrevision flyingraven raveninduction base_rate_acceptance_game_pettachainer direct existential_residual
    machine_failure_inversion raveninduction_implication_pettachainer smokes stationops_fold_inverse toothbrush)
files() { case $1 in w1) printf '%s\n' "${W1[@]}";; w2) echo s0_w2_wmtm;; w3) echo s0_w3_benchgen;; w4) echo s1_w4;; esac; }
mkdir -p "$OUT"
# w4 is generated (bench/s1/gen_w4.py, seed committed; W4_FILE overrides) and staged into each image only for its own run.
W4=${W4_FILE:-$OUT/s1_w4.metta}
case " ${WL[*]} " in *" w4 "*) [ -f "$W4" ] || python3 "$ROOT/bench/s1/gen_w4.py" --out "$W4" || exit 1;; esac
{ echo "cettapack_head=$(${GIT:-/hive/protomega/work/cetta-toolchain/env/bin/git} -C "$ROOT" rev-parse HEAD 2>/dev/null)"
  echo "base_cetta_sha256=$(sha256sum "$BASE/cetta" | cut -d' ' -f1)"; echo "inproc_cetta_sha256=$(sha256sum "$INP/cetta" | cut -d' ' -f1)"
  [ -f "$W4" ] && echo "w4_sha256=$(sha256sum "$W4" | cut -d' ' -f1)"
  echo "inproc_env=$IENV"; [ -n "${INPROC_BUILD:-}" ] && echo "inproc_build_time=$(tail -1 "$INPROC_BUILD")"
  echo "host=$(hostname) date=$(date -u +%FT%TZ) runs=$RUNS workloads=${WL[*]}"; } > "$OUT/env.txt"
arm() { local a=$1 r=$2 img d; [ "$a" = chainer ] && img=$BASE || img=$INP; d=$OUT/$a/r$r; mkdir -p "$d"
  for w in "${WL[@]}"; do for n in $(files "$w"); do
    [ -n "${ONLY:-}" ] && case ",$ONLY," in *",$n,"*) ;; *) continue;; esac
    [ "$n" = s1_w4 ] && cp "$W4" "$img/examples/s1_w4.metta"
    [ -f "$img/examples/$n.metta" ] || { echo "$a r$r $n MISSING" ; continue; }
    ( cd "$img" && env CETTA_PETTA_SEARCH_MACHINE=1 $( [ "$a" = inproc ] && echo "$IENV" ) "$TB" -f '%e %U %S %M' -o "$d/$n.time" \
        timeout "$TO" ./cetta --lang petta --profile extended --space-engine native "examples/$n.metta" > "$d/$n.stdout" 2> "$d/$n.stderr" )
    echo "$?" > "$d/$n.exit"; [ "$n" = s1_w4 ] && rm -f "$img/examples/s1_w4.metta"; echo "$a r$r $n exit=$(cat "$d/$n.exit") time=$(tail -1 "$d/$n.time")"
    done; done; }
for r in $(seq 1 "$RUNS"); do
  if [ $((r % 2)) -eq 1 ]; then arm chainer "$r"; arm inproc "$r"; else arm inproc "$r"; arm chainer "$r"; fi
done 2>&1 | tee "$OUT/log.txt"
