#!/bin/sh
# run_kern.sh EXPORTER OUTDIR IMG FILE... : export_kb3-style exporter -> pln_kernel3 per file (FILE relative to IMG).
# PYTHONHASHSEED=0 (the S1 exporter is not hash-seed deterministic, design report). KERNEL = pln_kernel3 binary.
X=$1; O=$2; IMG=$3; shift 3; mkdir -p "$O"; K=${KERNEL:?set KERNEL to a pln_kernel3 binary}
for f in "$@"; do
  b=$(basename "$f" .metta); s=${b#test_}
  if PYTHONHASHSEED=0 timeout ${XTMO:-120} python3 "$X" "$IMG/$f" "$O/$s.map" > "$O/$s.dag" 2> "$O/$s.xerr"; then
    timeout 60 "$K" "$O/$s.dag" > "$O/$s.k3" 2> "$O/$s.kerr" || echo "$s KERNEL_FAIL" >> "$O/KLOG"
  else echo "$s EXPORT_FAIL $(tail -n1 "$O/$s.xerr" | cut -c1-100)" >> "$O/KLOG"; fi
done
echo KERN_DONE >> "$O/KLOG"
