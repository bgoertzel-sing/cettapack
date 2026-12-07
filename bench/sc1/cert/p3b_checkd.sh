#!/bin/sh
# p3b_checkd.sh -- start/stop/call the long-lived checker (p3b_checkd.py). POSIX sh.
#   p3b_checkd.sh start DIR     start two daemons at nice 19: DIR/replay (the checker, p3a_replay) and DIR/emit (the
#                               emitter, p3a_emit), separate processes; waits until both are ready (<= 5 s)
#   p3b_checkd.sh stop DIR      stop both
#   p3b_checkd.sh call DIR/MODE ARGS..   one request: prints the line the command line would print, then 'via=checkd'
#                               or, if the daemon is not running or does not answer, runs the command line itself
#                               (same code, a fresh process) and prints 'via=process'
set -u
H=$(cd $(dirname $0) && pwd)
case "$1" in
start) D=$2; for m in replay emit; do mkdir -p $D/$m; rm -f $D/$m/stop $D/$m/ready; nice -n 19 python3 $H/p3b_checkd.py serve $D/$m $m < /dev/null > /dev/null 2> $D/$m.log & done
  i=0; while { [ ! -f $D/replay/ready ] || [ ! -f $D/emit/ready ]; } && [ $i -lt 250 ]; do sleep 0.02; i=$((i+1)); done
  [ -f $D/replay/ready ] && [ -f $D/emit/ready ] && echo "CHECKD_STARTED $D replay=$(cut -d' ' -f2 $D/replay/ready) emit=$(cut -d' ' -f2 $D/emit/ready)" || echo "CHECKD_START_FAILED $D";;
stop) D=$2; for m in replay emit; do [ -f $D/$m/pid ] || continue; touch $D/$m/stop; p=$(cat $D/$m/pid)
    kill -0 $p 2>/dev/null && { echo STOP > $D/$m/req.fifo & sleep 0.05; kill $p 2>/dev/null; }; rm -f $D/$m/ready; done; echo "CHECKD_STOPPED $D";;
call) M=$2; shift 2; mode=$(basename $M)
  if [ -f $M/ready ] && kill -0 $(cat $M/pid) 2>/dev/null; then
    rq=$(mktemp $M/rq.XXXXXXXX); rp=$rq.out; mkfifo $rp; printf '%s\n' "$@" > $rq
    if timeout 5 sh -c "printf '%s\n' '$rq $rp' > $M/req.fifo"; then out=$(timeout 300 cat $rp); else out=; fi
    rm -f $rq $rp
    if [ -n "$out" ]; then echo "$out"; echo via=checkd; exit 0; fi
  fi
  if [ $mode = replay ]; then python3 $H/p3a_replay.py "$@"; else python3 $H/p3a_emit.py "$@" 2>&1 | tail -1; fi; echo via=process;;
*) echo "usage: p3b_checkd.sh start|stop DIR | call DIR/MODE ARGS.." >&2; exit 2;;
esac
