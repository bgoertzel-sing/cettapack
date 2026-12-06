#!/usr/bin/env bash
# p2b: sc1 CeTTa on pop-os = a9b3a811 + 0001-0004 (cetta-base tree, 9c25ad10) + 0005 + 0009 + 0010 + 0013 + 0014
set -euo pipefail
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2b; BASE=$P/wt/s1-popos/build/s0/cetta-base
B=$P/scratch/p2b/build/cetta-sc1; mkdir -p $P/scratch/p2b/build
[ -d $B/.git ] || git -c protocol.file.allow=always clone -q --shared $BASE $B
git -C $B checkout -q -f -B p2b-sc1 9c25ad10e689a71a3bfc65f9cb52394541b5eddc
for p in $W/upstream/cetta-s0/0005-*.patch $W/upstream/cetta-np/0009-*.patch $W/upstream/cetta-np/0010-*.patch $W/upstream/cetta-s2/0013-*.patch $W/upstream/cetta-sc1/0014-*.patch; do
  echo "apply $p"
  if head -1 "$p" | grep -q '^From '; then git -C $B -c user.name=cettapack -c user.email=cettapack@localhost am -q --3way "$p"
  else git -C $B apply "$p" && git -C $B add -A && git -C $B -c user.name=cettapack -c user.email=cettapack@localhost commit -q -m "$(basename $p)"; fi
done
PARENT=$(dirname $B)
[ -e $PARENT/MORK ] || ln -s $P/repos/cettapack/deps/MORK $PARENT/MORK
[ -e $PARENT/PathMap ] || ln -s $P/repos/cettapack/deps/PathMap $PARENT/PathMap
D=$P/scratch/deps/root
export PKG_CONFIG_PATH=$(dirname $(find $P/scratch/deps/swipl10/root -name swipl.pc | head -1)):${PKG_CONFIG_PATH:-}
pkg-config --exists swipl && echo swipl-pc-ok
make -C $B -j4 BUILD=mork CC=gcc ENABLE_LIB_PROLOG=1 PACK_RELATIVE_RELOCS= \
  GMP_CFLAGS="-I$D/usr/include -I$D/usr/include/x86_64-linux-gnu -Wno-error=stringop-overflow -Wno-error=maybe-uninitialized -Wno-error=array-bounds -Wno-error=stringop-overread -Wno-error=restrict" \
  GMP_LDFLAGS="-L$D/usr/lib/x86_64-linux-gnu -L$D/usr/lib -lgmp"
$B/cetta -v || true
git -C $B log --format='%H %s' -1 > $B/.p2b-build-head
sha256sum $B/cetta
echo BUILD_DONE
