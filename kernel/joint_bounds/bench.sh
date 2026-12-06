#!/bin/sh
# Acceptance 3: per-query time, C vs the exact Python paths. Refuses at load1 > 8.
# Usage: ./bench.sh OUTDIR FIXTURE...
set -e
cd "$(dirname "$0")"
out=$1; shift
load=$(cut -d' ' -f1 /proc/loadavg)
if [ "$(echo "$load > 8" | awk '{print ($1 > $3)}')" = 1 ]; then echo "load1 $load > 8: refusing"; exit 1; fi
command -v make >/dev/null && make -s || test -x build/jb_bench
echo "load_before $load"
python3 bench.py "$out" "$@"
./build/jb_bench "$out/cases.txt" > "$out/bench_c.txt"
tail -3 "$out/bench_c.txt"
python3 bench_summary.py "$out"
echo "load_after $(cut -d' ' -f1 /proc/loadavg)"
