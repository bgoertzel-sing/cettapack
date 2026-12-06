#!/usr/bin/env bash
# One command: regenerate the graphs, run PeTTaChainer master on each, run the
# rational reference, compare. Usage: MASTER=/path/to/PeTTaChainer@33cca343 ./run_all.sh [STEPS]
# MASTER's Python environment (MASTER/.venv by default, or PYTHON=...) must import
# pettachainer, petta and janus_swi.
set -euo pipefail
cd "$(dirname "$0")"
: "${MASTER:?set MASTER to a PeTTaChainer checkout at 33cca3436747}"
PY="${PYTHON:-$MASTER/.venv/bin/python}"
STEPS="${1:-1000}"
test "$(git -C "$MASTER" rev-parse HEAD)" = 33cca3436747b94402a7f83f245c3aec43322ddf || { echo "MASTER is not 33cca343" >&2; exit 2; }
python3 make_graphs.py
mkdir -p out/master out/logs
for g in graphs/*.metta; do
  n=$(basename "$g" .metta)
  MASTER="$MASTER" "$PY" run_master.py "$g" --steps "$STEPS" > "out/logs/$n.stdout" 2> "out/logs/$n.stderr"
  grep '^JSGJSON ' "out/logs/$n.stdout" | sed 's/^JSGJSON //' | python3 -m json.tool > "out/master/$n.json"
  echo "master: $n done"
done
python3 reference.py graphs/*.metta > out/reference.json
python3 compare.py | tee out/comparison.txt
