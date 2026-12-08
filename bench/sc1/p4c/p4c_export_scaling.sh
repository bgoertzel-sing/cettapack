#!/bin/bash
# p4c_export_scaling.sh (P4C section 3): C export time and peak memory against the family size (gen_w4.py --paths P),
# with CPX_SNAP_SHARE unset (main's behaviour) and =1, under a memory cap; the two exports must be byte-identical when
# both finish. usage: p4c_export_scaling.sh OUTDIR "10 20 40 100" CAP_KB
set -u; H=$(cd "$(dirname "$0")" && pwd); WT=$(cd "$H/../../.." && pwd); O=$1; PS=$2; CAP=$3; mkdir -p "$O"
gcc -O2 -ffp-contract=off -o "$O/t_exp" "$WT/bench/sc1/cpx/t_exp.c" "$WT/bench/sc1/cpx/cpx_exp.c" "$WT/bench/sc1/cpx/cpx_term.c" "$WT/bench/sc1/cpx/cpx_util.c" -lm 2>/dev/null || exit 2
echo "# export scaling $(date -u +%FT%TZ) head=$(git -C "$WT" rev-parse --short HEAD) cap_kb=$CAP load=$(cut -d' ' -f1 /proc/loadavg)"
for p in $PS; do f=$O/w4p$p.metta; python3 "$WT/bench/s1/gen_w4.py" --paths $p --out "$f"; n=$(grep -c '^!(compileadd' "$f")
  for sh_ in 0 1; do s=$(date +%s%N)
    ( ulimit -v $CAP; if [ $sh_ = 1 ]; then export CPX_SNAP_SHARE=1; fi; CPX_MAX_MB=$((CAP/1024)) /usr/bin/time -f '%M' "$O/t_exp" "$f" "$O/p$p.s$sh_.map" > "$O/p$p.s$sh_.dag" 2> "$O/p$p.s$sh_.err" ); rc=$?
    echo "paths=$p compileadds=$n snap_share=$sh_ rc=$rc ms=$(( ($(date +%s%N)-s)/1000000 )) maxrss_kb=$(tail -1 "$O/p$p.s$sh_.err") $(head -1 "$O/p$p.s$sh_.dag") err=$(grep -m1 CPX_ "$O/p$p.s$sh_.err")"; done
  if [ -s "$O/p$p.s0.dag" ] && [ "$(head -1 "$O/p$p.s0.dag")" != "N 0" ]; then cmp -s "$O/p$p.s0.dag" "$O/p$p.s1.dag" && cmp -s "$O/p$p.s0.map" "$O/p$p.s1.map" && echo "paths=$p snap_share byte-identical: yes" || echo "paths=$p snap_share byte-identical: NO"; fi
  rm -f "$f"; done
