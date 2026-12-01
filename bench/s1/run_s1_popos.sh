#!/bin/bash
# S1 follow-on timing on pop-os: chainer vs demand/supply kernel, RUNS=5 paired, cold processes.
# Usage (from the cettapack worktree root, after bench/s0/build_s0_cetta.sh base):
#   RUNS=5 bench/s1/run_s1_popos.sh OUTDIR
# Produces OUTDIR/{chainer,kernel}/... plus OUTDIR/SUMMARY.txt and OUTDIR/SHA256SUMS.
set -u
ROOT=$(cd "$(dirname "$0")/../.." && pwd); OUT=${1:?OUTDIR}; RUNS=${RUNS:-5}
export TIME_BIN=${TIME_BIN:-/usr/bin/time}; K=$ROOT/bench/s1/kernel; mkdir -p "$OUT/kernel" "$OUT/chainer"
# 1. w4 workload (seed committed in gen_w4.py)
python3 "$ROOT/bench/s1/gen_w4.py" --out "$OUT/s1_w4.metta" || exit 1
# 2. chainer: w3 via the S0 runner, w4 with the same runner command line
RUNS=$RUNS bash "$ROOT/bench/s0/run_workloads.sh" base "$OUT/chainer" w3-benchgen > "$OUT/chainer/w3.log" 2>&1
IMG=$ROOT/build/s0/image-base; cp "$OUT/s1_w4.metta" "$IMG/examples/s1_w4.metta"
for r in $(seq 1 "$RUNS"); do
  ( cd "$IMG" && env CETTA_PETTA_SEARCH_MACHINE=1 "$TIME_BIN" -f '%e %U %S %M' -o "$OUT/chainer/s1_w4.r$r.time" \
      timeout 3600 ./cetta --lang petta --profile extended --space-engine native examples/s1_w4.metta \
      > "$OUT/chainer/s1_w4.r$r.stdout" 2> "$OUT/chainer/s1_w4.r$r.stderr" ); echo $? > "$OUT/chainer/s1_w4.r$r.exit"
done
rm -f "$IMG/examples/s1_w4.metta"
# 3. kernel: build once (timed), then per run ingestion (export) and query phase, separately timed
"$TIME_BIN" -f 'build %e %U %S %M' -o "$OUT/kernel/build.time" gcc -O2 -ffp-contract=off -std=c11 -o "$OUT/kernel/pln_bench" "$K/pln_bench.c"
for w in w3 w4; do
  src=$IMG/examples/s0_w3_benchgen.metta; [ $w = w4 ] && src=$OUT/s1_w4.metta
  for r in $(seq 1 "$RUNS"); do
    "$TIME_BIN" -f '%e %U %S %M' -o "$OUT/kernel/$w.ingest.r$r.time" python3 "$K/export_kb2.py" "$src" "$OUT/kernel/$w.names" > "$OUT/kernel/$w.kb"
    BENCH_REPS=${BENCH_REPS:-1000} "$TIME_BIN" -f '%e %U %S %M' -o "$OUT/kernel/$w.run.r$r.time" \
      "$OUT/kernel/pln_bench" "$OUT/kernel/$w.kb" > "$OUT/kernel/$w.r$r.out" 2> "$OUT/kernel/$w.r$r.err"
  done
done
# 3b. w1 end to end through export_kb3 + pln_kernel3 (paired, arm order alternating; see kernel/run_w1_k3.sh)
RUNS=$RUNS TIME_BIN=$TIME_BIN bash "$K/run_w1_k3.sh" "$OUT/w1" > "$OUT/w1.log" 2>&1
python3 "$K/sum_w1_k3.py" "$OUT/w1" "$RUNS" > "$OUT/w1/SUMMARY.txt"
# 3c. w1 answer check per round: kernel answers vs the example tests / chainer stdout, IEEE-exact (check_w1_k3.py).
W1FAIL=0; : > "$OUT/w1/CHECK.txt"
for r in $(seq 1 "$RUNS"); do
  echo "== r$r" >> "$OUT/w1/CHECK.txt"
  python3 "$K/check_w1_k3.py" "$OUT/w1/kernel/r$r" "$OUT/w1/chainer/r$r" >> "$OUT/w1/CHECK.txt" 2>&1 || W1FAIL=1
done
echo "w1_check_fail=$W1FAIL" >> "$OUT/w1/CHECK.txt"
# 4. answers: kernel TVs vs chainer TVs (last STV of each answer line), bit-exact compare
python3 - "$OUT" <<'PY' > "$OUT/SUMMARY.txt"
import re,sys,glob,os; o=sys.argv[1]; P=r'\(STV ([-0-9.eE]+) ([-0-9.eE]+)\)'
def ch(f): return [tuple(map(float,re.findall(P,l)[-1])) for l in open(f,errors='replace') if l.startswith('((:') and re.findall(P,l)]
def ke(f): return [tuple(map(float,re.findall(P,l)[-1])) for l in open(f) if l.startswith('Q ') and 'STV' in l]
for w,c in (('w3',sorted(glob.glob(o+'/chainer/w3-benchgen/*.r1.stdout'))),('w4',[o+'/chainer/s1_w4.r1.stdout'])):
    a=ch(c[0]) if c and os.path.exists(c[0]) else []; kf=o+'/kernel/%s.r1.out'%w; b=ke(kf) if os.path.exists(kf) else []
    print(w,'chainer answers',len(a),'kernel answers',len(b),'bit-exact',sum(x==y for x,y in zip(a,b)))
for f in sorted(glob.glob(o+'/*/*.time')+glob.glob(o+'/chainer/*/*.time')): print(f[len(o)+1:], open(f).read().strip().splitlines()[-1])
for f in sorted(glob.glob(o+'/kernel/*.err')): print(f[len(o)+1:], ' '.join(l.strip() for l in open(f) if 'BENCH' in l))
PY
( cd "$OUT" && find . -type f ! -name SHA256SUMS ! -name '*.metta' -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
cat "$OUT/SUMMARY.txt" "$OUT/w1/SUMMARY.txt" "$OUT/w1/CHECK.txt"
[ "$W1FAIL" = 0 ] || { echo "W1 ANSWER CHECK FAILED (see $OUT/w1/CHECK.txt)"; exit 1; }
