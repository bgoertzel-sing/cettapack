#!/bin/bash
# run_py_corpus.sh EXPORTER OUTDIR JOBS : Python export of every p2c corpus file (cmp_before/corpus.tsv), ulimit -v 4.5 GB, timeout 600 s
X=$1; O=$2; J=${3:-2}; mkdir -p $O
one(){ n=$1; f=$2; s=$(echo "$n" | tr '/:' '__'); [ -f $O/$s.rc ] && return; t0=$(date +%s%N)
  ( ulimit -v 4500000; PYTHONHASHSEED=0 timeout 600 python3 $X $f $O/$s.map > $O/$s.dag 2> $O/$s.err ); echo $? > $O/$s.rc; echo $(( ($(date +%s%N)-t0)/1000000 )) > $O/$s.ms; }
export -f one; export X O
tr '\t' ' ' < /home/openclaw/research-agent/projects/cettapack/scratch/p4b/cmp_before/corpus.tsv | xargs -P $J -n 2 bash -c 'one "$0" "$1"'
echo DONE
