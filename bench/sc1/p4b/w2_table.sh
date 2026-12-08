#!/bin/bash
# p4b item 2: per w2 query and budget, the chainer's answer against the exporter's DAG before and after the fix.
# For each OUT/q<i>_b<B>.out: export IMG/examples/p4b_q<i>_b<B>.metta with the old (main) and the new exporter, the
# closure value = pln_kernel4 --exact on that DAG, and p4b_contain.py on the chainer's printed proofs.
# usage: w2_table.sh IMG CHAIN_OUT OLD_EXPORTER NEW_EXPORTER PLN_KERNEL4 WORK > table.tsv
IMG=$1; C=$2; OLD=$3; NEW=$4; K4=$5; WK=$6; H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$WK"
printf 'q\tbudget\trc\tsecs\tchainer_s\tchainer_c\tproof_old_dag\tproof_new_dag\tclosure_old\tclosure_new\tnew_c>=chainer_c\n'
hx(){ python3 -c "import sys; print(repr(float.fromhex(sys.argv[1])))" "$1"; }
for f in "$C"/q*_b*.rc; do b=$(basename "$f" .rc); i=${b#q}; i=${i%_b*}; B=${b#*_b}
  rc=$(cat "$f"); secs=$(cut -d' ' -f1 "$C/$b.time" 2>/dev/null | tail -1)
  for v in old new; do X=$OLD; [ $v = new ] && X=$NEW
    [ -s "$WK/$b.$v.dag" ] || PYTHONHASHSEED=0 python3 "$X" "$IMG/examples/p4b_$b.metta" "$WK/$b.$v.map" > "$WK/$b.$v.dag" 2> "$WK/$b.$v.err"
    "$K4" "$WK/$b.$v.dag" "$WK/$b.$v.map" --exact > "$WK/$b.$v.k4"
    r=$(grep '^R 0 ' "$WK/$b.$v.k4"); set -- $r
    if [ -z "$r" ]; then eval "cl_$v=NOROOT"; elif [ "$5" = 1 ]; then eval "cl_$v=noproof"; else eval "cl_$v=$(hx $6)/$(hx $7)"; fi
    if [ "$rc" = 0 ]; then python3 "$H/p4b_contain.py" "$WK/$b.$v.dag" "$WK/$b.$v.map" "$C/$b.out" > "$WK/$b.$v.contain"; else echo "CHAINER_RC_$rc" > "$WK/$b.$v.contain"; fi
  done
  st=$(head -1 "$WK/$b.new.contain"); cs=-; cc=-
  case "$st" in CONTAINED*|MISSING*) tv=$(echo "$st" | grep -oE '[0-9.e-]+/[0-9.e-]+ proofchars' | cut -d' ' -f1); cs=${tv%/*}; cc=${tv#*/};; esac
  so=$(head -1 "$WK/$b.old.contain" | cut -d' ' -f1); sn=$(echo "$st" | cut -d' ' -f1)
  ge=-; if [ "$cc" != - ] && [ "${cl_new#*/}" != "$cl_new" ]; then ge=$(python3 -c "import sys; print('yes' if float(sys.argv[1])>=float(sys.argv[2]) else 'NO')" "${cl_new#*/}" "$cc"); elif [ "$cc" != - ]; then ge=NO; fi
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$i" "$B" "$rc" "$secs" "$cs" "$cc" "$so" "$sn" "$cl_old" "$cl_new" "$ge"
done | sort -n -k1,1 -k2,2
