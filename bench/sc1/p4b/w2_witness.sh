#!/bin/bash
# p4b: per w2 run with a chainer answer, the containment verdict on this branch's DAG and the TV the DAG gives the
# chainer's own proof (witness mode of p4b_contain.py, then pln_kernel4 --exact), next to the chainer's printed TV.
# usage: w2_witness.sh CHAIN_OUT WORK(w2_table.sh's, with *.new.dag/map) PLN_KERNEL4 > w2_witness.tsv
C=$1; WK=$2; K4=$3; H=$(cd "$(dirname "$0")" && pwd)
printf 'q\tbudget\tcontainment\tchainer_tv\twitness_tv\tequal\n'
for f in "$C"/q*_b*.rc; do b=$(basename "$f" .rc); [ "$(cat "$f")" = 0 ] || continue
  v=$(python3 "$H/p4b_contain.py" "$WK/$b.new.dag" "$WK/$b.new.map" "$C/$b.out" 0 "$WK/$b.wit.dag" | head -1)
  case "$v" in CONTAINED*) ;; *) continue;; esac
  ct=$(grep -oE 'STV [0-9.e-]+ [0-9.e-]+\)\)\)$' "$C/$b.out" | tail -1 | sed -E 's/STV ([^ ]+) ([^)]+).*/\1\/\2/')
  r=$("$K4" "$WK/$b.wit.dag" "$WK/$b.new.map" --exact | grep '^R 0 '); set -- $r
  wt=$(python3 -c "import sys; print(repr(float.fromhex(sys.argv[1]))+'/'+repr(float.fromhex(sys.argv[2])) if sys.argv[3]=='0' else 'empty')" "$6" "$7" "$5")
  q=${b#q}; q=${q%_b*}; B=${b#*_b}
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$q" "$B" "$(echo "$v" | cut -d' ' -f1)" "$ct" "$wt" "$([ "$ct" = "$wt" ] && echo yes || echo no)"
done | sort -n -k1,1 -k2,2
