#!/bin/bash
# p4b item 2: the chainer on each w2 query alone, at budgets 100 500 1000 2000 4000.
# Single-query programs = the production file's header (every line before the first ";; goal") + one query line with
# its budget replaced, written to IMG/examples/p4b_q<i>_b<B>.metta. Output per run: OUT/q<i>_b<B>.{out,err,rc,time}.
# Runs already done (rc file present) are skipped.
# usage: w2_chain.sh IMG OUT [JOBS] [BUDGETS]   env LD_LIBRARY_PATH (swipl), TMO (s, default 1800), VMEM (KB, default 6000000),
#   QS (query indices to run, default all 14; "until it stops changing": b4000 only where b1000 and b2000 differ)
IMG=$1; OUT=$2; JOBS=${3:-2}; BUDGETS=${4:-"100 500 1000 2000 4000"}; TMO=${TMO:-1800}; VMEM=${VMEM:-6000000}
SRC=$IMG/examples/s0_w2_wmtm.metta; mkdir -p "$OUT"
H=$(grep -n '^;; goal' "$SRC" | head -1 | cut -d: -f1); head -n $((H-1)) "$SRC" > "$OUT/header.metta"
grep '^!(collapse (query ' "$SRC" > "$OUT/queries.txt"; [ "$(wc -l < "$OUT/queries.txt")" = 14 ] || { echo "expected 14 queries" >&2; exit 2; }
jobs=()
for B in $BUDGETS; do for i in $(seq 0 13); do
  f=$IMG/examples/p4b_q${i}_b${B}.metta
  { cat "$OUT/header.metta"; sed -n "$((i+1))p" "$OUT/queries.txt" | sed -E "s/\(query [0-9]+ /(query $B /"; } > "$f"
  case " ${QS:-$(seq -s ' ' 0 13)} " in *" $i "*) ;; *) continue;; esac
  [ -f "$OUT/q${i}_b${B}.rc" ] || jobs+=("$i $B")
done; done
run1(){ i=$1; B=$2; cd "$IMG" || exit 1
  ( ulimit -v "$VMEM"; /usr/bin/time -f '%e s %M KB' -o "$OUT/q${i}_b${B}.time" timeout "$TMO" ./cetta --lang petta --profile extended \
      --space-engine native "examples/p4b_q${i}_b${B}.metta" > "$OUT/q${i}_b${B}.out" 2> "$OUT/q${i}_b${B}.err" ); echo $? > "$OUT/q${i}_b${B}.rc"
  echo "q$i b$B rc=$(cat "$OUT/q${i}_b${B}.rc") $(tail -1 "$OUT/q${i}_b${B}.time")"; }
export -f run1; export IMG OUT TMO VMEM
printf '%s\n' "${jobs[@]}" | xargs -P "$JOBS" -L 1 bash -c 'run1 $0 $1'
echo DONE
