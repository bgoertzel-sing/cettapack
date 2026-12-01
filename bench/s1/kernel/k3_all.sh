#!/bin/sh
# k3_all.sh: export each w1 example to an op DAG, evaluate with pln_kernel3, list node/query/answer counts.
# Answer check: python3 check_w1_k3.py OUTDIR [CHAINER_DIR]. Needs pln_kernel3 built next to this script.
# Usage: EXAMPLES=<PeTTaChainer b0e24f9b metta/examples> REFDIR=<dir with <ex>.r1.stdout chainer runs> [OUTDIR=...] k3_all.sh
K=$(cd "$(dirname "$0")" && pwd)
E=${EXAMPLES:?set EXAMPLES to PeTTaChainer b0e24f9b metta/examples}
R=${REFDIR:?set REFDIR to the dir with per-example chainer <ex>.r1.stdout}
O=${OUTDIR:-./out_k3}; mkdir -p "$O"
for f in "$R"/*.r1.stdout; do n=$(basename "$f" .r1.stdout)
  if ! timeout 20 python3 "$K/export_kb3.py" "$E/$n.metta" "$O/$n.map" > "$O/$n.dag" 2> "$O/$n.err"; then echo "$n EXPORT_FAIL $(tail -n1 "$O/$n.err" | cut -c1-120)"; continue; fi
  "$K/pln_kernel3" "$O/$n.dag" > "$O/$n.k3" 2>> "$O/$n.err" || { echo "$n KERNEL_FAIL rc=$?"; continue; }
  echo "$n nodes=$(head -n1 "$O/$n.dag" | cut -d' ' -f2) queries=$(grep -c '^Q' "$O/$n.map") answers=$(grep -c '^Q' "$O/$n.k3") none=$(grep -c none "$O/$n.k3")"
done
