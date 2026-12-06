#!/usr/bin/env bash
# p2c: incremental build of the sc1 CeTTa copy (scratch/p2c/build/cetta-sc1, copied from scratch/p2b/build/cetta-sc1 = a9b3a811 stack
# + 0005 0009 0010 0013 0014; p2c commits on top regenerate 0013/0014 in wt/p2c/upstream). Same make line as build_sc1_popos.sh.
set -euo pipefail
P=/home/openclaw/research-agent/projects/cettapack; B=$P/scratch/p2c/build/cetta-sc1; D=$P/scratch/deps/root
export PKG_CONFIG_PATH=$(dirname $(find $P/scratch/deps/swipl10/root -name swipl.pc | head -1)):${PKG_CONFIG_PATH:-}
make -C $B -j6 BUILD=mork CC=gcc ENABLE_LIB_PROLOG=1 PACK_RELATIVE_RELOCS= \
  GMP_CFLAGS="-I$D/usr/include -I$D/usr/include/x86_64-linux-gnu -Wno-error=stringop-overflow -Wno-error=maybe-uninitialized -Wno-error=array-bounds -Wno-error=stringop-overread -Wno-error=restrict" \
  GMP_LDFLAGS="-L$D/usr/lib/x86_64-linux-gnu -L$D/usr/lib -lgmp"
git -C $B log --format='%H %s' -1 > $B/.p2c-build-head
sha256sum $B/cetta
echo BUILD_DONE
