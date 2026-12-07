#!/bin/sh
# p2g flags off: this tree's accept_p2f.sh with P2F_EDIT unset against main ec282a1's accept_p2f.sh (git archive), same image,
# cold path only, 5 programs. Compares every file the run leaves in examples/ (replay, route, skel, load, capture, gen outputs,
# query tables, logs) after replacing each run's own dir by RUN, the printed output (cold.out), and the COLD line's non-timing
# fields; any P2G field or lineage dir on the tree side is a difference.
. /home/openclaw/research-agent/projects/cettapack/scratch/p2g/env.sh
M=$D/main; rm -rf $M; mkdir -p $M; git -C $P/repos/cettapack archive ec282a1 bench | tar -x -C $M
X=$D/img_ed/examples; O=$D/flagsoff; rm -rf $O; mkdir -p $O
echo "# flagsoff $(date -u +%FT%TZ) tree=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) main=ec282a1"
for n in direct smokes machine_failure_inversion toothbrush existential_residual; do
  cmp -s $X/$n.metta $X/$n.metta.orig || { echo "SKIP $n: not the original program"; continue; }
  for t in main tree; do
    if [ $t = main ]; then S=$M/bench/sc1/accept/accept_p2f.sh; else S=$A/accept_p2f.sh; fi
    rm -f $X/acc_$n.*; env -u P2F_EDIT -u P2G_REBUILD -u P2G_GENINC IMG=$D/img_ed P2E_COLD_ONLY=1 sh $S $O/$t.$n $n > $O/$t.$n.out 2>&1
    mkdir -p $O/$t.$n/x; for f in $X/acc_$n.*; do cp $f $O/$t.$n/x/; done
  done
  d=SAME; nf=0
  for f in $O/main.$n/x/*; do b=$(basename $f); g=$O/tree.$n/x/$b; nf=$((nf+1))
    [ -f $g ] || { d="$d MISSING:$b"; continue; }
    sed "s#$O/main.$n/#RUN/#g" $f > $O/.a; sed "s#$O/tree.$n/#RUN/#g" $g > $O/.b; cmp -s $O/.a $O/.b || d="$d DIFF:$b"; done
  for g in $O/tree.$n/x/*; do [ -f $O/main.$n/x/$(basename $g) ] || d="$d EXTRA:$(basename $g)"; done
  cmp -s $O/main.$n/o/$n.cold.out $O/tree.$n/o/$n.cold.out || d="$d DIFF:cold.out"
  for t in main tree; do grep '^COLD ' $O/$t.$n/log.txt | tr ' ' '\n' | grep -Ev '_ms=|_us=|cpu' > $O/$t.$n.coldfields; done
  cmp -s $O/main.$n.coldfields $O/tree.$n.coldfields || d="$d DIFF:COLD_fields"
  grep -q 'p2g_\|gen_inc=\|GENINC\|REBUILD\|PUTREPLAY' $O/tree.$n/log.txt && d="$d P2G_OUTPUT"
  ls $O/tree.$n/ccache/p2f 2>/dev/null | grep -q . && d="$d LINEAGE_WRITTEN"
  for t in main tree; do grep -v '^# accept_p2f' $O/$t.$n/log.txt | sed "s#$O/$t.$n/#RUN/#g" | sed -E 's/(_ms|_us)=[0-9.]+/\1=T/g; s/ms=[0-9]+/ms=T/g' > $O/$t.$n.lognorm; done
  cmp -s $O/main.$n.lognorm $O/tree.$n.lognorm || d="$d DIFF:log_nontiming"
  echo "FLAGSOFF $n files=$nf $d"
done
rm -f $O/.a $O/.b; echo FLAGSOFF_DONE
