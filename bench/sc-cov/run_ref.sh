#!/bin/sh
# run_ref.sh IMG OUTDIR FILE... : one chainer run per file (FILE relative to IMG, e.g. tests/test_x.metta):
# cov_ref mk -> IMG/<dir>/cov_<name>.metta -> cetta -> OUTDIR/<stem>.out/.err -> OUTDIR/<stem>.ref.json
# Waits while load1 > 8 (load gate, wait time not part of any timing). TMO per file (default 900 s).
IMG=$1; O=$2; shift 2; H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$O"
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:${LD_LIBRARY_PATH:-}
for f in "$@"; do
  d=$(dirname "$f"); b=$(basename "$f" .metta); s=${b#test_}
  while [ "$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1)" -ge 8 ]; do sleep 20; done
  python3 "$H/cov_ref.py" mk "$IMG/$f" "$IMG/$d/cov_$b.metta" > "$O/$s.nq"; python3 "$H/cov_list.py" "$IMG/$f" > "$O/$s.ids" 2>/dev/null
  t0=$(date +%s)
  (cd "$IMG" && CETTA_PETTA_SEARCH_MACHINE=1 timeout ${TMO:-900} ./cetta --lang petta --profile extended --space-engine native "$d/cov_$b.metta" > "$O/$s.out" 2> "$O/$s.err"); rc=$?
  python3 "$H/cov_ref.py" parse "$O/$s.out" "$O/$s.ref.json" > "$O/$s.np"
  echo "$s rc=$rc nq=$(cat "$O/$s.nq") parsed=$(cat "$O/$s.np") sec=$(( $(date +%s) - t0 ))" >> "$O/RUNLOG"
done
echo REF_DONE >> "$O/RUNLOG"
