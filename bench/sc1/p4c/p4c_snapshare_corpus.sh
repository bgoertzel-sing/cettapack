#!/bin/bash
# p4c_snapshare_corpus.sh: CPX_SNAP_SHARE=1 changes no exported byte on the p2c corpus (dag, map, err; C exporter of
# this tree, hash-consing at its default). usage: p4c_snapshare_corpus.sh CORPUS_TSV OUTDIR
set -u; H=$(cd "$(dirname "$0")" && pwd); WT=$(cd "$H/../../.." && pwd); C=$1; O=$2; mkdir -p "$O"
gcc -O2 -ffp-contract=off -o "$O/t_exp" "$WT/bench/sc1/cpx/t_exp.c" "$WT/bench/sc1/cpx/cpx_exp.c" "$WT/bench/sc1/cpx/cpx_term.c" "$WT/bench/sc1/cpx/cpx_util.c" -lm 2>/dev/null || exit 2
n=0; eq=0
while IFS=$'\t' read -r name f; do n=$((n+1))
  timeout 300 "$O/t_exp" "$f" "$O/a.map" > "$O/a.dag" 2> "$O/a.err"; ra=$?
  CPX_SNAP_SHARE=1 timeout 300 "$O/t_exp" "$f" "$O/b.map" > "$O/b.dag" 2> "$O/b.err"; rb=$?
  d=""; cmp -s "$O/a.dag" "$O/b.dag" || d="$d dag"; cmp -s "$O/a.map" "$O/b.map" || d="$d map"; cmp -s "$O/a.err" "$O/b.err" || d="$d err"; [ $ra != $rb ] && d="$d rc"
  [ -z "$d" ] && { eq=$((eq+1)); d=" BYTE_EQ"; }; echo "$name rc=$ra/$rb$d"
done < "$C"
echo "SNAPSHARE_BYTE_EQ $eq/$n"
