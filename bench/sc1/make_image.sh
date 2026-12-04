#!/bin/sh
# sc-p1: build the S2 example image (as bench/s0/run_workloads.sh does): PeTTaChainer b0e24f9b pettachainer/metta at the
# root, PeTTa e038e4db lib/lib_*.metta, the generated w2/w3 programs, and the given cetta binary.
#   bench/sc1/make_image.sh IMG CETTA        (CHAINER_REPO, PETTA_REPO, WMTM_FIXTURE override the defaults)
set -eu
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
IMG=${1:?img dir}; CETTA=${2:?cetta binary}
DEPS=${DEPS:-$ROOT/../deps}
CHAINER_REPO=${CHAINER_REPO:-$DEPS/PeTTaChainer}; PETTA_REPO=${PETTA_REPO:-$DEPS/PeTTa}
CHAINER_REV=b0e24f9b9d7106ccabf51917f1703abf3ab8c570; PETTA_REV=e038e4dbb587e48fdb9d14990966108d38fde0b3
WMTM_FIXTURE=${WMTM_FIXTURE:-$DEPS/wmtm/tests/fixtures/synthetic/wmtm_state.json}
WMTM_FIXTURE_SHA256=bf85b582248fd8d2480499e54b00ef2ab8fec48f14f367649805ea69b2ba7875
rm -rf "$IMG"; mkdir -p "$IMG"
git -C "$CHAINER_REPO" archive "$CHAINER_REV" pettachainer/metta | tar -x -C "$IMG" --strip-components=2
git -C "$PETTA_REPO" archive "$PETTA_REV" lib | tar -x -C "$IMG" --wildcards 'lib/lib_*.metta'
cp "$CETTA" "$IMG/cetta"
python3 "$ROOT/bench/s0/gen_workloads.py" --out "$IMG/examples/s0_w2_wmtm.metta" w2-wmtm \
  --fixture "$WMTM_FIXTURE" --fixture-sha256 "$WMTM_FIXTURE_SHA256"
python3 "$ROOT/bench/s0/gen_workloads.py" --out "$IMG/examples/s0_w3_benchgen.metta" w3-benchgen
for f in "$IMG"/examples/s0_*.metta; do echo "generated $(basename "$f") sha256=$(sha256sum "$f" | cut -d' ' -f1)"; done
