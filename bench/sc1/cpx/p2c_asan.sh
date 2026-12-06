#!/bin/bash
# p2c: ASan/UBSan (gcc -fsanitize=address,undefined, LSan on) run of the C exporter on the p2c corpus.
# t_exp under ASan per file (output also compared with the cached Python ref of p2c_cmp.sh), then t_exp2 (each file
# exported, another file exported, the first again in one process: REPEAT_EQ) over the corpus in one process.
# usage: p2c_asan.sh [exclude-regex]   (default excludes the exponential test_backward_open_query_results)
D=$(cd "$(dirname "$0")" && pwd); S=/home/openclaw/research-agent/projects/cettapack/scratch
OUT=${OUT:-$S/p2c/cpx/cmp}; A=$OUT/asan; mkdir -p "$A"; X=${1:-open_query_results}
CF="-O1 -g -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=undefined -ffp-contract=off"
gcc $CF -o "$A/t_exp_asan" "$D/t_exp.c" "$D/cpx_exp.c" "$D/cpx_term.c" "$D/cpx_util.c" -lm || { echo BUILD_FAILED; exit 2; }
gcc $CF -o "$A/t_exp2_asan" "$D/t_exp2.c" "$D/cpx_exp.c" "$D/cpx_term.c" "$D/cpx_util.c" -lm || { echo BUILD_FAILED; exit 2; }
export ASAN_OPTIONS=detect_leaks=1:abort_on_error=0 UBSAN_OPTIONS=print_stacktrace=1
LIST=$OUT/corpus.tsv; grep -vE "$X" "$LIST" > "$A/list.tsv"; bad=0; tot=0; files=()
while IFS=$'\t' read -r n f; do s=$(echo "$n" | tr '/:' '__'); r=$OUT/ref/$s; tot=$((tot+1)); files+=("$f")
  "$A/t_exp_asan" "$f" "$A/$s.map" > "$A/$s.dag" 2> "$A/$s.err"; rc=$?
  san=$(grep -cE "ERROR: (Address|Leak)Sanitizer|runtime error" "$A/$s.err"); eq=BYTE_EQ
  cmp -s "$r.dag" "$A/$s.dag" && cmp -s "$r.map" "$A/$s.map" && cmp -s "$r.err" "$A/$s.err" || eq=DIFF
  [ "$rc" != 0 -o "$san" != 0 -o "$eq" != BYTE_EQ ] && bad=$((bad+1))
  echo "$n rc=$rc sanitizer_reports=$san $eq"
done < "$A/list.tsv"
echo "T_EXP_ASAN clean $((tot-bad))/$tot"
"$A/t_exp2_asan" "${files[@]}" > "$A/t_exp2.out" 2> "$A/t_exp2.err"; rc=$?
echo "T_EXP2_ASAN rc=$rc repeat_eq=$(grep -c REPEAT_EQ "$A/t_exp2.out")/${#files[@]} sanitizer_reports=$(grep -cE "ERROR: (Address|Leak)Sanitizer|runtime error" "$A/t_exp2.err")"
