#!/bin/sh
# p4a (t-2026-12-07-cettapack-sc-p4a-w2-intervals): a copy of P3B's script with the paths of this task (wt/p4a, scratch/p4a, t_cc of this tree, main 33f6af8)
# p3a flags off (P2H's flagsoff.sh with P3A outputs added to the forbidden list): this tree's accept_p2f.sh with P2F_EDIT
# unset (so P2H and P3A are off) against main 33f6af8's (git archive of bench/), same image, cold path only, 5 programs.
# MODE=same: both sides run this task's t_cc; MODE=maint: main runs main's t_cc (P2H's build from 33f6af8's source, sha
# 1e3e0fea = P2G's), the tree runs this task's t_cc, and the cache key (which hashes the t_cc executable) is normalized.
. /home/openclaw/research-agent/projects/cettapack/scratch/p4a/env.sh
MODE=${MODE:-same}; TM=$D/main_tcc/t_cc
M=$D/main; rm -rf $M; mkdir -p $M; git -C $P/repos/cettapack archive 33f6af8 bench | tar -x -C $M
X=$D/img_ed/examples; O=$D/flagsoff_$MODE; rm -rf $O; mkdir -p $O
echo "# flagsoff $(date -u +%FT%TZ) mode=$MODE tree=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) main=33f6af8 tcc=$(sha256sum $D/bin/t_cc | cut -c1-16) tcc_main=$(sha256sum $TM | cut -c1-16)"
norm() { sed -e "s#$2#RUN/#g" $1 | if [ $MODE = maint ]; then sed -E 's/[0-9a-f]{32}-[0-9a-f]{16}/KEY/g'; else cat; fi; }
for n in direct smokes machine_failure_inversion toothbrush existential_residual; do
  cmp -s $X/$n.metta $X/$n.metta.orig || { echo "SKIP $n: not the original program"; continue; }
  for t in main tree; do
    if [ $t = main ]; then S=$M/bench/sc1/accept/accept_p2f.sh; TC=$D/bin/t_cc; [ $MODE = maint ] && TC=$TM; else S=$A/accept_p2f.sh; TC=$D/bin/t_cc; fi
    rm -f $X/acc_$n.*; env -u P2F_EDIT -u P2G_REBUILD -u P2G_GENINC -u P2H_CONTRACT -u P3A_CERT -u P3A_TCERT -u P3B_CHECKD -u P3B_CHECKD_DIR TCC=$TC IMG=$D/img_ed P2E_COLD_ONLY=1 sh $S $O/$t.$n $n > $O/$t.$n.out 2>&1
    mkdir -p $O/$t.$n/x; for f in $X/acc_$n.*; do cp $f $O/$t.$n/x/; done
  done
  d=SAME; nf=0
  for f in $O/main.$n/x/*; do b=$(basename $f); g=$O/tree.$n/x/$b; nf=$((nf+1))
    [ -f $g ] || { d="$d MISSING:$b"; continue; }
    norm $f $O/main.$n/ > $O/.a; norm $g $O/tree.$n/ > $O/.b; cmp -s $O/.a $O/.b || d="$d DIFF:$b"; done
  for g in $O/tree.$n/x/*; do [ -f $O/main.$n/x/$(basename $g) ] || d="$d EXTRA:$(basename $g)"; done
  cmp -s $O/main.$n/o/$n.cold.out $O/tree.$n/o/$n.cold.out || d="$d DIFF:cold.out"
  for t in main tree; do grep '^COLD ' $O/$t.$n/log.txt | tr ' ' '\n' | grep -Ev '_ms=|_us=|cpu' > $O/$t.$n.coldfields; done
  cmp -s $O/main.$n.coldfields $O/tree.$n.coldfields || d="$d DIFF:COLD_fields"
  grep -q 'p2g_\|gen_inc=\|GENINC\|REBUILD\|PUTREPLAY\|p2h\|P2H\|p3a\|P3A\|p3b\|P3B\|checkd\|CHECKD\|p4a\|P4A\|CKD_TIMEOUT' $O/tree.$n/log.txt && d="$d P2G_P2H_OR_P3A_OUTPUT"
  ls $O/tree.$n/ccache/p2f 2>/dev/null | grep -q . && d="$d LINEAGE_WRITTEN"
  ls $O/tree.$n/ccache/*/decl.json $O/tree.$n/cache/*/decl.json 2>/dev/null | grep -q . && d="$d DECL_WRITTEN"
  ls $O/tree.$n/ccache/*/cert.json $O/tree.$n/o/*.cert.json 2>/dev/null | grep -q . && d="$d CERT_WRITTEN"
  for t in main tree; do grep -v '^# accept_p2f' $O/$t.$n/log.txt | sed "s#$O/$t.$n/#RUN/#g" | sed -E 's/(_ms|_us)=[0-9.]+/\1=T/g; s/ms=[0-9]+/ms=T/g' | if [ $MODE = maint ]; then sed -E 's/[0-9a-f]{32}-[0-9a-f]{16}/KEY/g'; else cat; fi > $O/$t.$n.lognorm; done
  cmp -s $O/main.$n.lognorm $O/tree.$n.lognorm || d="$d DIFF:log_nontiming"
  echo "FLAGSOFF $n files=$nf $d"
done
rm -f $O/.a $O/.b; echo FLAGSOFF_DONE
