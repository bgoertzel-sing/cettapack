#!/usr/bin/env bash
# w4 paired timing: PeTTaChainer (cold cetta process) vs export_kb2.py + pln_kernel2 (static Implication/And/CTV fragment).
# Usage (from the cettapack worktree root, after bench/s0/build_s0_cetta.sh base):
#   RUNS=3 TIME_BIN=/path/gnutime bench/s1/kernel/run_w4_k.sh OUTDIR [W4.metta]
# W4.metta defaults to a fresh bench/s1/gen_w4.py output (seed committed in the generator).
# Rounds are paired; arm order alternates (odd: chainer first, even: kernel first). ARMS=kernel|chainer|both (default both).
# Kernel arm per round: build (build.time), ingestion export_kb2 (export.time), demand+supply eval (kernel.time), cold processes.
set -u
ROOT=$(cd "$(dirname "$0")/../../.." && pwd); K=$ROOT/bench/s1/kernel
OUT=${1:?outdir}; RUNS=${RUNS:-3}; TB=${TIME_BIN:-/usr/bin/time}; CC=${CC:-gcc}; TO=${TIMEOUT:-3600}; ARMS=${ARMS:-both}
IMG=$ROOT/build/s0/image-base
[ -x "$IMG/cetta" ] || { echo "no $IMG/cetta (bench/s0/build_s0_cetta.sh base)" >&2; exit 1; }
mkdir -p "$OUT"
W4=${2:-$OUT/s1_w4.metta}; [ -f "$W4" ] || python3 "$ROOT/bench/s1/gen_w4.py" --out "$W4" || exit 1
{ echo "cettapack_head=$(git -C "$ROOT" rev-parse HEAD 2>/dev/null)"; echo "w4_sha256=$(sha256sum "$W4" | cut -d' ' -f1)"
  echo "cetta_sha256=$(sha256sum "$IMG/cetta" | cut -d' ' -f1)"
  echo "kernel_src_sha256=$(sha256sum "$K/pln_kernel2.c" "$K/export_kb2.py" | cut -d' ' -f1 | paste -sd,)"
  echo "cc=$($CC --version | head -n1) host=$(hostname) date=$(date -u +%FT%TZ) runs=$RUNS arms=$ARMS"; } > "$OUT/env.txt"
chainer() { local r=$1 d=$OUT/chainer/r$1; mkdir -p "$d"; cp "$W4" "$IMG/examples/s1_w4.metta"
  ( cd "$IMG" && env CETTA_PETTA_SEARCH_MACHINE=1 "$TB" -f '%e %U %S %M' -o "$d/s1_w4.time" \
      timeout "$TO" ./cetta --lang petta --profile extended --space-engine native examples/s1_w4.metta > "$d/s1_w4.stdout" 2> "$d/s1_w4.stderr" )
  echo "$?" > "$d/s1_w4.exit"; rm -f "$IMG/examples/s1_w4.metta"
  echo "chainer r$r exit=$(cat "$d/s1_w4.exit") time=$(tail -1 "$d/s1_w4.time")"; }
kernel() { local r=$1 d=$OUT/kernel/r$1; mkdir -p "$d"
  "$TB" -f '%e %U %S %M' -o "$d/build.time" $CC -O2 -ffp-contract=off -std=c11 -o "$d/pln_kernel2" "$K/pln_kernel2.c" -lm 2> "$d/build.stderr"; bx=$?
  "$TB" -f '%e %U %S %M' -o "$d/export.time" timeout "$TO" python3 "$K/export_kb2.py" "$W4" "$d/w4.names" > "$d/w4.kb" 2> "$d/export.stderr"; ex=$?
  "$TB" -f '%e %U %S %M' -o "$d/kernel.time" timeout "$TO" "$d/pln_kernel2" "$d/w4.kb" > "$d/w4.out" 2> "$d/kernel.stderr"; kx=$?
  echo "kernel r$r build_exit=$bx export_exit=$ex kernel_exit=$kx build=$(tail -1 "$d/build.time") export=$(tail -1 "$d/export.time") kernel=$(tail -1 "$d/kernel.time")"
  rm -f "$d/pln_kernel2" "$d/w4.kb" "$d/w4.names"; }
for r in $(seq 1 "$RUNS"); do
  if [ $((r % 2)) -eq 1 ]; then a1=chainer; a2=kernel; else a1=kernel; a2=chainer; fi
  for a in $a1 $a2; do [ "$ARMS" = both ] || [ "$ARMS" = "$a" ] && $a "$r"; done
done 2>&1 | tee "$OUT/log.txt"
# answers: last STV of each chainer answer line vs kernel "Q id (STV s c)" lines, bit-exact, per round
python3 - "$OUT" "$RUNS" <<'PY' | tee "$OUT/answers.txt"
import re,sys,os; o,R=sys.argv[1],int(sys.argv[2]); P=r'\(STV ([-0-9.eE]+) ([-0-9.eE]+)\)'
def ch(f): return [tuple(map(float,re.findall(P,l)[-1])) for l in open(f,errors='replace') if l.startswith('((:') and re.findall(P,l)]
def ke(f): return [tuple(map(float,re.findall(P,l)[-1])) for l in open(f) if l.startswith('Q ') and 'STV' in l]
for r in range(1,R+1):
    c='%s/chainer/r%d/s1_w4.stdout'%(o,r); k='%s/kernel/r%d/w4.out'%(o,r)
    a=ch(c) if os.path.exists(c) else []; b=ke(k) if os.path.exists(k) else []
    print('r%d chainer_answers %d kernel_answers %d bit_exact %d'%(r,len(a),len(b),sum(x==y for x,y in zip(a,b))))
PY
