#!/bin/sh
# jsg-integrate e2e: one ChainerGame run end to end through CeTTa with the joint tier routed in process.
#   run_e2e.sh FAMILY SIZE SEED OUTDIR [REPS]
# record (suite drives cg_record:Recorder) -> route (route_prog.py) -> CeTTa run, timed, REPS times
# -> answers.py -> suite scores the answers (cg_record:Replay). Writes OUTDIR/<f>_<s>_s<n>.e2e.json.
# Env: CETTA (CeTTa binary with SWI janus), PYLIB (dir holding libpython3.13.so*), PYHOME (python3.13 prefix with numpy).
set -u
F=$1; S=$2; N=$3; O=$4; REPS=${5:-3}
E=$(cd "$(dirname "$0")" && pwd)
W=/hive/protomega2/work
CGB=${CGB:-$W/deps/cgb/ChainerGame-benchmarks-75f1ca9a95b6394b7fb593642796aff4729230f9/src}
CETTA=${CETTA:-$W/tmp/integ/janus_t/cetta}; PYLIB=${PYLIB:-$W/tmp/integ/janus_t/pylib}; PYHOME=${PYHOME:-$W/toolchain/masterenv}
B=$O/${F}_${S}_s$N; mkdir -p $O
GAME="--family $F --size $S --seed $N --rounds 20 --steps-per-query 16"
( cd $CGB && CG_PROG=$B.rec.metta python3 -m probes.cli run $GAME --backend-class cg_record:Recorder --backend-path $E > $B.rec.out 2>&1 ) || exit 1
python3 $E/route_prog.py $B.rec.metta $B.routed.metta > $B.route.log || exit 1
: > $B.walls
i=0; while [ $i -lt $REPS ]; do
  s=$(date +%s%N)
  env -u PYTHONPATH LD_LIBRARY_PATH=$W/toolchain/env/lib:$PYLIB PYTHONHOME=$PYHOME timeout ${TMO:-1800} \
    $CETTA --lang petta --profile extended --space-engine native $B.routed.metta > $B.routed.out 2> $B.routed.err
  rc=$?; echo "$rc $(( ($(date +%s%N)-s)/1000000 ))" >> $B.walls; i=$((i+1))
done
python3 $E/answers.py $B.routed.out $B.rec.metta.qmap $B.answers.jsonl > $B.routes.json || exit 1
( cd $CGB && CG_ANSWERS=$B.answers.jsonl python3 -m probes.cli run $GAME --backend-class cg_record:Replay --backend-path $E > $B.replay.out 2>&1 ) || exit 1
python3 - "$B" <<'PY'
import json, sys
b = sys.argv[1]
s = json.loads(open(b + ".replay.out").read().strip().splitlines()[-1])
walls = [tuple(map(int, l.split())) for l in open(b + ".walls")]
tier = [l for l in open(b + ".routed.out") if l.startswith("(tier-stats")][-1:]
r = {"run": b.rsplit("/", 1)[1], "learned_error": s.get("learned_error"), "coverage": s.get("coverage"), "keys": s.get("keys"),
     "routes": json.load(open(b + ".routes.json")), "rc": [w[0] for w in walls], "wall_ms": [w[1] for w in walls],
     "tier": tier[0].strip() if tier else None, "replay": s.get("backend_summary")}
open(b + ".e2e.json", "w").write(json.dumps(r) + "\n"); print(json.dumps(r))
PY
