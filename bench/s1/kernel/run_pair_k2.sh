#!/usr/bin/env bash
# Paired timing for a static compileadd workload (w3, w4): PeTTaChainer (cold cetta process) vs
# export_kb2.py + pln_kernel2 (cold processes, build counted), RUNS rounds, arm order alternating per round
# (odd: chainer first, even: kernel first), as run_w1_k3.sh does for w1. Review 3 finding 1 (S1 vm2): the
# earlier run_s1_popos.sh ran all chainer w3/w4 runs first and all kernel runs afterwards; this replaces that.
# Generalises run_w4_k.sh (left unchanged as the vm2 harness of record) to any workload file and name.
#
# Usage (from the cettapack worktree root, after bench/s0/build_s0_cetta.sh base and an image-base):
#   RUNS=5 TIME_BIN=/usr/bin/time bench/s1/kernel/run_pair_k2.sh OUTDIR WORKLOAD.metta NAME
# NAME is the file name the chainer loads, examples/NAME.metta inside build/s0/image-base. If that file is
# not already the workload (byte-identical), it is copied in before each chainer run and removed after.
# Per round r:
#   chainer/rR/NAME.{time,stdout,stderr,exit}
#   kernel/rR/build.time   gcc -O2 -ffp-contract=off -std=c11 pln_kernel2.c (rebuilt every round, counted)
#   kernel/rR/export.time  export_kb2.py WORKLOAD -> flat KB (ingestion)
#   kernel/rR/kernel.time  pln_kernel2 KB (demand + supply + answers, one cold process)
#   kernel/rR/bench.err    pln_bench KB with BENCH_REPS (in-process query time per batch; NOT part of the
#                          end-to-end kernel time; pln_bench is built once, before round 1, bench_build.time)
# answers.txt: per round, last STV of each chainer answer line vs the kernel's 'Q id ... (STV s c)' lines,
# bit-exact; exit 1 if any round has a count mismatch, a non-exact answer, or a non-zero exit.
set -u
ROOT=$(cd "$(dirname "$0")/../../.." && pwd); K=$ROOT/bench/s1/kernel
OUT=${1:?outdir}; SRC=${2:?workload.metta}; NAME=${3:?name}
RUNS=${RUNS:-5}; TB=${TIME_BIN:-/usr/bin/time}; CC=${CC:-gcc}; TO=${TIMEOUT:-3600}; REPS=${BENCH_REPS:-1000}
IMG=$ROOT/build/s0/image-base
[ -x "$IMG/cetta" ] || { echo "no $IMG/cetta (bench/s0/build_s0_cetta.sh base, then an image-base)" >&2; exit 1; }
[ -f "$SRC" ] || { echo "no workload $SRC" >&2; exit 1; }
SRC=$(cd "$(dirname "$SRC")" && pwd)/$(basename "$SRC")
mkdir -p "$OUT/kernel"; OUT=$(cd "$OUT" && pwd)   # absolute: the chainer arm runs from inside the image
COPY=1; [ -f "$IMG/examples/$NAME.metta" ] && cmp -s "$SRC" "$IMG/examples/$NAME.metta" && COPY=0
{ echo "cettapack_head=$(git -C "$ROOT" rev-parse HEAD 2>/dev/null) dirty=$(git -C "$ROOT" status --porcelain --untracked-files=no | wc -l)"
  echo "workload=$NAME sha256=$(sha256sum "$SRC" | cut -d' ' -f1) copied_into_image=$COPY"
  echo "cetta_sha256=$(sha256sum "$IMG/cetta" | cut -d' ' -f1)"
  echo "kernel_src_sha256=$(sha256sum "$K/pln_kernel2.c" "$K/export_kb2.py" "$K/pln_bench.c" | cut -d' ' -f1 | paste -sd,)"
  echo "cc=$($CC --version | head -n1) python=$(python3 --version 2>&1) host=$(hostname) nproc=$(nproc) date=$(date -u +%FT%TZ) runs=$RUNS bench_reps=$REPS"; } > "$OUT/env.txt"
"$TB" -f '%e %U %S %M' -o "$OUT/kernel/bench_build.time" $CC -O2 -ffp-contract=off -std=c11 -o "$OUT/kernel/pln_bench" "$K/pln_bench.c" -lm
chainer() { local r=$1 d=$OUT/chainer/r$1; mkdir -p "$d"; [ $COPY = 1 ] && cp "$SRC" "$IMG/examples/$NAME.metta"
  ( cd "$IMG" && env CETTA_PETTA_SEARCH_MACHINE=1 "$TB" -f '%e %U %S %M' -o "$d/$NAME.time" \
      timeout "$TO" ./cetta --lang petta --profile extended --space-engine native "examples/$NAME.metta" > "$d/$NAME.stdout" 2> "$d/$NAME.stderr" )
  echo "$?" > "$d/$NAME.exit"; [ $COPY = 1 ] && rm -f "$IMG/examples/$NAME.metta"
  echo "chainer r$r $(date -u +%T) exit=$(cat "$d/$NAME.exit") time=$(tail -1 "$d/$NAME.time") load=$(cut -d' ' -f1-3 /proc/loadavg)"; }
kernel() { local r=$1 d=$OUT/kernel/r$1; mkdir -p "$d"
  "$TB" -f '%e %U %S %M' -o "$d/build.time" $CC -O2 -ffp-contract=off -std=c11 -o "$d/pln_kernel2" "$K/pln_kernel2.c" -lm 2> "$d/build.stderr"; bx=$?
  "$TB" -f '%e %U %S %M' -o "$d/export.time" timeout "$TO" python3 "$K/export_kb2.py" "$SRC" "$d/kb.names" > "$d/kb" 2> "$d/export.stderr"; ex=$?
  "$TB" -f '%e %U %S %M' -o "$d/kernel.time" timeout "$TO" "$d/pln_kernel2" "$d/kb" > "$d/kernel.out" 2> "$d/kernel.stderr"; kx=$?
  echo "$bx $ex $kx" > "$d/exits"
  BENCH_REPS=$REPS "$OUT/kernel/pln_bench" "$d/kb" > "$d/bench.out" 2> "$d/bench.err"
  echo "kernel r$r $(date -u +%T) build_exit=$bx export_exit=$ex kernel_exit=$kx build=$(tail -1 "$d/build.time") export=$(tail -1 "$d/export.time") kernel=$(tail -1 "$d/kernel.time") $(grep -o 'ns_per_batch=[0-9.]*' "$d/bench.err") load=$(cut -d' ' -f1-3 /proc/loadavg)"
  rm -f "$d/pln_kernel2" "$d/kb" "$d/kb.names"; }
for r in $(seq 1 "$RUNS"); do
  if [ $((r % 2)) -eq 1 ]; then chainer "$r"; kernel "$r"; else kernel "$r"; chainer "$r"; fi
done 2>&1 | tee "$OUT/log.txt"
rm -f "$OUT/kernel/pln_bench"
python3 - "$OUT" "$RUNS" "$NAME" <<'PY' | tee "$OUT/answers.txt"
import re,sys,os; o,R,N=sys.argv[1],int(sys.argv[2]),sys.argv[3]; P=r'\(STV ([-0-9.eE]+) ([-0-9.eE]+)\)'
def ch(f): return [tuple(map(float,re.findall(P,l)[-1])) for l in open(f,errors='replace') if l.startswith('((:') and re.findall(P,l)]
def ke(f): return [tuple(map(float,re.findall(P,l)[-1])) for l in open(f) if l.startswith('Q ') and 'STV' in l]
fail=0
for r in range(1,R+1):
    c='%s/chainer/r%d/%s.stdout'%(o,r,N); k='%s/kernel/r%d/kernel.out'%(o,r); bo='%s/kernel/r%d/bench.out'%(o,r)
    a=ch(c) if os.path.exists(c) else []; b=ke(k) if os.path.exists(k) else []; bb=ke(bo) if os.path.exists(bo) else []
    cx=open('%s/chainer/r%d/%s.exit'%(o,r,N)).read().strip(); kx=open('%s/kernel/r%d/exits'%(o,r)).read().split()
    ex=sum(x==y for x,y in zip(a,b)); ok=(len(a)==len(b)>0 and ex==len(a) and cx=='0' and kx==['0','0','0'] and bb==b)
    fail|=not ok
    print('r%d chainer_answers %d kernel_answers %d bit_exact %d chainer_exit %s kernel_exits %s bench_out_same %s %s'%(r,len(a),len(b),ex,cx,','.join(kx),bb==b,'OK' if ok else 'FAIL'))
print('all_rounds_ok' if not fail else 'SOME_ROUND_FAILED')
sys.exit(1 if fail else 0)
PY
exit "${PIPESTATUS[0]}"
