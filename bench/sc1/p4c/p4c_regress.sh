#!/bin/bash
# p4c_regress.sh (P4C item 1, acceptance 3): hash-consing changes no value and no proof text. For every entry of the p2c
# corpus (corpus.tsv as written by bench/sc1/cpx/p2c_cmp.sh), the C exporter (t_exp from this tree) with K3_HASHCONS=0
# (before) and with the default (after); compared: node count, pln_kernel3 --plain query values (node ids removed),
# pln_kernel4 --exact root values (root ids removed), proof_proto2.py proof text. One line per entry, then a count.
# usage: p4c_regress.sh CORPUS_TSV OUTDIR       (ulimit -v is the caller's)
set -u; D=$(cd "$(dirname "$0")" && pwd); WT=$(cd "$D/../../.." && pwd); C=$1; O=$2; mkdir -p "$O/bin" "$O/x"
gcc -O2 -ffp-contract=off -o "$O/bin/t_exp" "$WT/bench/sc1/cpx/t_exp.c" "$WT/bench/sc1/cpx/cpx_exp.c" "$WT/bench/sc1/cpx/cpx_term.c" "$WT/bench/sc1/cpx/cpx_util.c" -lm || exit 2
gcc -O2 -ffp-contract=off -o "$O/bin/k3" "$WT/bench/s1/kernel/pln_kernel3.c" -lm || exit 2
gcc -O2 -ffp-contract=off -o "$O/bin/k4" "$WT/bench/s1/kernel/pln_kernel4.c" -lm || exit 2
PP=$WT/bench/s2/inproc/proof_proto2.py; n=0; ok=0
printf 'program\tnodes_before\tnodes_after\tk3_values\tk4_values\tproof_text\n' > "$O/regress.tsv"
while IFS=$'\t' read -r name f; do s=$(echo "$name" | tr '/:' '__'); b=$O/x/$s.before; a=$O/x/$s.after; n=$((n+1))
  K3_HASHCONS=0 timeout 300 "$O/bin/t_exp" "$f" "$b.map" > "$b.dag" 2> "$b.err"; rb=$?
  timeout 300 "$O/bin/t_exp" "$f" "$a.map" > "$a.dag" 2> "$a.err"; ra=$?
  if [ $rb != 0 ] || [ $ra != 0 ]; then printf '%s\tFAIL(rc %s/%s)\t\t\t\t\n' "$name" $rb $ra >> "$O/regress.tsv"; continue; fi
  for x in "$b" "$a"; do "$O/bin/k3" "$x.dag" "$x.map" --plain 2>&1 | grep '^Q' | awk '{$3=""; print}' > "$x.k3"
    "$O/bin/k4" "$x.dag" "$x.map" --exact 2>&1 | grep '^R' | awk '{$4=""; print}' > "$x.k4"
    python3 "$PP" "$x.dag" "$x.map" > "$x.proof" 2>&1; done
  r3=same; cmp -s "$b.k3" "$a.k3" || r3=DIFF; r4=same; cmp -s "$b.k4" "$a.k4" || r4=DIFF; rp=same; cmp -s "$b.proof" "$a.proof" || rp=DIFF
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$name" "$(head -1 "$b.dag" | cut -d' ' -f2)" "$(head -1 "$a.dag" | cut -d' ' -f2)" $r3 $r4 $rp >> "$O/regress.tsv"
  [ $r3 = same ] && [ $r4 = same ] && [ $rp = same ] && ok=$((ok+1))
done < "$C"
echo "REGRESS entries=$n all_same=$ok" | tee -a "$O/regress.tsv"
