#!/bin/bash
# p2c: C exporter (cpx_exp.c via t_exp) vs Python exporter (export_kb3.py at the worktree) on the p2c corpus.
# One line per file: "<name> rc=<C rc> c_ms=<ms> py_ms=<ms> BYTE_EQ|<what differs>", then a count.
# Python outputs are cached per (exporter sha, input sha) under $OUT/ref (NOCACHE=1 re-runs them); PYJOBS parallel.
# usage: p2c_cmp.sh [name-filter-regex]
D=$(cd "$(dirname "$0")" && pwd); WT=$(cd "$D/../../.." && pwd)
S=/home/openclaw/research-agent/projects/cettapack/scratch
OUT=${OUT:-$S/p2c/cpx/cmp}; mkdir -p "$OUT/ref" "$OUT/c"
PY=$WT/bench/s1/kernel/export_kb3.py; PYT=${PYT:-600}; CT=${CT:-300}; PYJOBS=${PYJOBS:-6}
gcc -O2 -ffp-contract=off -Wall -o "$OUT/t_exp" "$D/t_exp.c" "$D/cpx_exp.c" "$D/cpx_term.c" "$D/cpx_util.c" -lm || { echo BUILD_FAILED; exit 2; }
# corpus: name<TAB>path
LIST=$OUT/corpus.tsv; : > "$LIST"
while read -r f; do [ -n "$f" ] && printf 'suite:%s\t%s\n' "${f%.metta}" "$S/p2b/img/$f" >> "$LIST"; done < "$S/p2c/suite_files.txt"
for n in base_rate_acceptance_game_pettachainer deductionrevision direct existential_residual flyingraven machine_failure_inversion raveninduction raveninduction_implication_pettachainer s0_w2_wmtm s0_w3_benchgen smokes stationops_fold_inverse toothbrush; do
  printf '1a:%s\t%s\n' "$n" "$S/p2b-v2/img/examples/$n.metta" >> "$LIST"; done
printf 'w4\t%s\n' "$S/p2b/w4.metta" >> "$LIST"
for f in "$S"/p2c/fbx/*.metta; do printf 'fbx:%s\t%s\n' "$(basename "$f" .metta)" "$f" >> "$LIST"; done
for f in "$S"/p2c/fbx9/*.metta; do printf 'fbx9:%s\t%s\n' "$(basename "$f" .metta)" "$f" >> "$LIST"; done
[ -n "$1" ] && { grep -E "$1" "$LIST" > "$LIST.f"; mv "$LIST.f" "$LIST"; }
PYSHA=$(sha256sum "$PY" | cut -c1-16)
key(){ echo "$PYSHA-$(sha256sum "$1" | cut -c1-16)"; }
pyrun(){ # name path -> ref/<safe>.{dag,map,err,rc,ms,key}
  local n=$1 f=$2 s; s=$(echo "$n" | tr '/:' '__'); local r=$OUT/ref/$s k; k=$(key "$f")
  [ -z "$NOCACHE" ] && [ -f "$r.key" ] && [ "$(cat "$r.key")" = "$k" ] && return
  local t0=$(date +%s%N); PYTHONHASHSEED=0 timeout "$PYT" python3 "$PY" "$f" "$r.map" > "$r.dag" 2> "$r.err"; echo $? > "$r.rc"
  echo $(( ($(date +%s%N)-t0)/1000000 )) > "$r.ms"; echo "$k" > "$r.key"; }
export -f pyrun key; export OUT PY PYSHA PYT NOCACHE
tr '\t' ' ' < "$LIST" | xargs -P "$PYJOBS" -n 2 bash -c 'pyrun "$0" "$1"'
neq=0; tot=0
while IFS=$'\t' read -r n f; do
  s=$(echo "$n" | tr '/:' '__'); r=$OUT/ref/$s; c=$OUT/c/$s; tot=$((tot+1))
  t0=$(date +%s%N); timeout "$CT" "$OUT/t_exp" "$f" "$c.map" > "$c.dag" 2> "$c.err"; rc=$?; ms=$(( ($(date +%s%N)-t0)/1000000 ))
  prc=$(cat "$r.rc"); d=""
  if [ "$prc" != 0 ]; then d=" PY_FAILED(rc=$prc)"; else
    cmp -s "$r.dag" "$c.dag" || d="$d dag"; cmp -s "$r.map" "$c.map" || d="$d map"; cmp -s "$r.err" "$c.err" || d="$d err"; fi
  [ "$rc" != 0 ] && d="$d C_RC"
  [ -z "$d" ] && d=" BYTE_EQ" || neq=$((neq+1))
  echo "$n rc=$rc c_ms=$ms py_ms=$(cat "$r.ms")$d"
done < "$LIST"
echo "BYTE_EQ $((tot-neq))/$tot"
