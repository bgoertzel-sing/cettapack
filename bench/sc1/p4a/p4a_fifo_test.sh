#!/bin/sh
# p4a_fifo_test.sh (P4A order item 5, P3B review finding 1): the router's long-lived-checker client never hangs.
# Runs accept_p2f.sh (P2F_EDIT=1, P2H/P3A/P3B on, cold path only) on one program with fake checker daemons that
#   take   read one request line from req.fifo and exit without answering (a daemon that dies after taking a request)
#   stuck  are alive but never read req.fifo
#   dead   whose pid file names a process that has exited
# and P3B_CKD_TMO=2: each run must finish, with the certificate verdict from a fresh process (via=process; for take and
# stuck also ckd_timeout=1), the same verdict as a normal run.
# usage: p4a_fifo_test.sh OUTDIR PROGRAM_NAME     env: IMG TCC FE_CHECK P3A_TCERT (as accept_p2f.sh)
set -u
H=$(cd $(dirname $0) && pwd); ROOT=$(cd $H/../../.. && pwd); O=$1; N=$2; rm -rf $O; mkdir -p $O
FAKE='import os, sys, time
d, b = sys.argv[1:3]
if b == "take":
    fd = os.open(d + "/req.fifo", os.O_RDWR); buf = b""
    while not buf.endswith(b"\n"): buf += os.read(fd, 4096)
    open(d + "/taken", "w").write(buf.decode()); os._exit(1)
time.sleep(3600)'
for b in take stuck dead; do F=$O/fake_$b
  for m in replay emit; do mkdir -p $F/$m; mkfifo $F/$m/req.fifo
    if [ $b = dead ]; then python3 -c 'pass' & p=$!; wait $p; else python3 -c "$FAKE" $F/$m $b & p=$!; fi
    echo $p > $F/$m/pid; echo "$m $p" > $F/$m/ready; done
  s=$(date +%s%N)
  P2F_EDIT=1 P3B_CHECKD_DIR=$F P3B_CKD_TMO=2 P2E_COLD_ONLY=1 timeout 900 sh $ROOT/bench/sc1/accept/accept_p2f.sh $O/run_$b $N > $O/run_$b.out 2> $O/run_$b.err; rc=$?
  ms=$(( ($(date +%s%N)-s)/1000000 ))
  for m in replay emit; do kill $(cat $F/$m/pid) 2>/dev/null; done
  line=$(grep '^P3A_CERT ' $O/run_$b/log.txt | head -1)
  echo "FIFO_TEST $b rc=$rc wall_ms=$ms taken_replay=$([ -f $F/replay/taken ] && echo yes || echo no) taken_emit=$([ -f $F/emit/taken ] && echo yes || echo no) timeouts_logged=$(grep -c CKD_TIMEOUT $O/run_$b.err) | $(echo "$line" | cut -c1-400)"
done
# control: the real long-lived checker, same program
CK=$O/real; sh $ROOT/bench/sc1/cert/p3b_checkd.sh start $CK > /dev/null
P2F_EDIT=1 P3B_CHECKD_DIR=$CK P3B_CKD_TMO=2 P2E_COLD_ONLY=1 timeout 900 sh $ROOT/bench/sc1/accept/accept_p2f.sh $O/run_real $N > $O/run_real.out 2> $O/run_real.err; rc=$?
sh $ROOT/bench/sc1/cert/p3b_checkd.sh stop $CK > /dev/null
echo "FIFO_TEST real rc=$rc | $(grep '^P3A_CERT ' $O/run_real/log.txt | head -1 | cut -c1-400)"
echo FIFO_TEST_DONE
