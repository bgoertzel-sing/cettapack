#!/bin/sh
# cmp_exp.sh PY_EXPORTER T_EXP OUTDIR FILE... : python export_kb3 vs the C exporter (t_exp, bench/sc1/cpx):
# byte compare of dag / map / stderr per file (p2a follow-up (i): 13 S2 workloads + w4, and the suite files).
PY=$1; C=$2; O=$3; shift 3; mkdir -p "$O"
for f in "$@"; do
  n=$(basename "$f" .metta)
  PYTHONHASHSEED=0 timeout ${XTMO:-300} python3 "$PY" "$f" "$O/$n.py.map" > "$O/$n.py.dag" 2> "$O/$n.py.err"; prc=$?
  s=$(date +%s%N); timeout ${XTMO:-300} "$C" "$f" "$O/$n.c.map" > "$O/$n.c.dag" 2> "$O/$n.c.err"; rc=$?; ms=$(( ($(date +%s%N)-s)/1000000 ))
  r=""; cmp -s "$O/$n.py.dag" "$O/$n.c.dag" || r="$r dag"; cmp -s "$O/$n.py.map" "$O/$n.c.map" || r="$r map"; cmp -s "$O/$n.py.err" "$O/$n.c.err" || r="$r err"
  echo "$n py_rc=$prc c_rc=$rc c_ms=$ms ${r:- BYTE_EQ}" >> "$O/CMPLOG"
done
echo CMP_DONE >> "$O/CMPLOG"
