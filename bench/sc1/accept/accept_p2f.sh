#!/bin/sh
# p2f (t-2026-12-07-cettapack-sc-p2f-edit-capture-skip): the P2E router (accept_p2e.sh, unchanged below unless P2F_EDIT=1)
# plus, with P2F_EDIT=1, the edit path: on a key MISS for a new version of a program whose previous version verified EQ
# (its lineage: CCACHE/p2f/NAME, written by p2f_lineage.py after that verification), the fast-edit check
# (fe_check check, used through its interface) decides whether the edit is covered. Covered: the capture run is skipped.
# p2f_synth.py builds the new version's capture lines from the previous capture plus the edit, mk_replay writes the
# replay, and the answer is the replay's output (a replay run of the new version: no capture, no plain run before it).
# The plain run starts at the miss as P2E's background verification (nice 19); the replay sha is put only after it
# finished EQ, so a HIT can never serve the new version before that (P2E's ordering: state EQ, then put). DIFF: replay
# and key dropped, KEEP, VERIFY_MISMATCH. Not covered, no lineage, or any P2F step failing: P2E's cold path, unchanged.
#   P2F_EDIT=1 (default 0: the router is accept_p2e.sh's), FE_CHECK (fe_check binary), P2F_FORCE_MISMATCH (names,
#   test only: the synthesized capture keeps the previous version's line for the edited form, i.e. a covered edit whose
#   answer change the reuse misses), P2F_TVPATCH/P2F_COMPILE (p2f_synth.py).
# p2g (t-2026-12-07-cettapack-sc-p2g-edit-fixes), only with P2F_EDIT=1 (P2F_EDIT unset: nothing below changes anything):
#   capexp  the P2F path writes this version's o/NAME.capexp.out (the printed answer; replaced by the rebuilt capture's
#           expansion when the rebuild succeeds), so the round gate never compares against a previous version's file.
#   P2G_REBUILD=1 (default with P2F_EDIT=1; 0 = P2F's behaviour): after a P2F answer is printed, the version's own capture
#           program (gen_lazy's acc_NAME.capture.metta) runs in the background at nice 19, beside the plain verification run.
#           After the verification is EQ, vcommit waits for it; if it exited 0 and its expansion equals the plain output
#           byte for byte (exit status equal to the plain run's: a program whose own test fails is rebuilt only if its
#           capture fails the same way), mk_replay rebuilds the replay from it (all capw writer lines), that replay is what put stores,
#           and the full capture (not synth.out) becomes the next version's lineage capture. Otherwise the synthesized
#           replay is restored and put, as in P2F (REBUILD result=fail why=...). The answer path stays capture-free.
#   P2G_GENINC=1 (default with P2F_EDIT=1): gen_lazy_inc.py (incremental per form, memo CCACHE/p2f/NAME.genmemo) in place
#           of gen_lazy.py; P2G_GENINC_CHECK=1 also runs the full gen_lazy.py after the answer (untimed) and logs
#           GENINC_IDENTITY (every output file byte-identical, run prefix normalized).
# p2h (t-2026-12-07-cettapack-sc-p2h-contracts), only with P2F_EDIT=1 and P2H_CONTRACT=1 (the default with P2F_EDIT=1;
#   P2H_CONTRACT=0 or P2F_EDIT unset: nothing below changes anything):
#   every key lookup passes --decl (bench/sc1/contracts/registry.txt; the program's override is examples/NAME.decl) and
#           the router's context: --require ordered-stream --use closed (the whole-file gate is byte-identical output).
#           The pack declaration (contract, per-rule/fold scope, weight domain, fold order) is part of the key and is
#           checked at load inside t_cc; a pack that does not cover the context is REFUSED (P2H_REFUSED line), the file
#           runs on the chainer (KEEP), and its output is the plain run's.
#   mk_replay gets P2H_DECL (the entry's decl.json): contract-dependent answer comparison, dedup only in the Bool domain.
#   vcommit (background): contracts/p2h_decl.py verify re-derives decl.json independently before put; a mismatch drops the
#           replay and the key as a verification DIFF does (P2H_DECL_MISMATCH).
#   the P2F path carries a lineage only when the declaration's contract, weight and inputs are unchanged (p2f_why=decl_changed).
#   the untimed EXPORTCMP sigcache.py entry gets the declaration too (--decl).
# The P2E description follows.
# p2e (t-2026-12-07-cettapack-sc-p2e-verify-cost): the P2D router (accept_p2d.sh) with
#   item 1  background cold verification (default P2E_COLD_VERIFY=bg; cos decision 2026-12-07),
#   item 2  a cost gate from several paired samples with hysteresis and a no-regression exit (p2e_cost.py),
#   CPU accounting of the cold path (foreground and background, /usr/bin/time user+sys).
# usage: accept_p2e.sh OUTDIR NAME...   env: RUNS (3), IMG, TCC, TMO (1200 s per run), P2E_COLD_VERIFY (bg|par),
#        P2E_FORCE_MISMATCH (names, test only), P2E_VERIFY_DELAY_S (test only), P2E_COST_NMIN/NMAX, P2D_MEMO,
#        P2E_COLD_ONLY (1: cold path only, no probation or rounds; for the cold tables)
# Cold path on a key MISS:
#   bg  (default): the plain program starts at the miss under nice 19 as the background verification. The foreground runs
#       key + export (t_cc cc), proof_proto2, gen_lazy, the capture program, mk_replay and the structural checks
#       (p2d_coldgate.py without a plain output) and prints the expanded capture output as soon as they pass; it never
#       waits for the plain run. The background job then compares the printed output with the plain output byte for byte
#       (and the exit status). EQ: it writes the replay sha into the cache entry (t_cc put). Only from then on can the C
#       key check answer HIT for the replay; before that it answers NOREPLAY and the router runs the chainer. DIFF: the
#       replay is deleted, the cache entry is moved aside (key dropped), a KEEP marker holds this program version on the
#       chainer, and VERIFY_MISMATCH is logged loudly (log.txt and stderr). If a structural check fails, the foreground
#       waits for the plain run and prints its output (KEEP, no put), as P2D did.
#   next (opt-in, item 4): no plain run on the miss. The program's next request finds the key without a replay sha
#       (NOREPLAY), so it runs on the chainer, as it would while bg verification is pending; that chainer run is the
#       verification (its output is compared with the printed cold output, then put or drop as in bg). A miss then costs
#       one chainer run of CPU in total; the price is that the second request is never served by the replay. If a
#       structural check fails, the foreground runs the plain program itself (a second run) and prints its output.
#   par (P2D's default, kept for the P2D-vs-P2E comparison): the plain run is concurrent at normal priority and the
#       answer waits for it; put after the cold gate.
# Cost gate (after the verification finished EQ): probation pairs (plain, then replay + key check, order alternating), each
#   also gated (replay output == plain output, same rc; any difference keeps the file). p2e_cost.py decides after each pair:
#   ROUTE / KEEP / MORE (3..9 pairs; enter on median - 2 se >= 1 + H, H = 0.05). In a live router these are the program's first warm requests, served alternately by the
#   chainer and the verified replay; here they run before the timed rounds so the rounds measure the decided state.
#   Every timed round that serves the replay adds a sample; a routed file whose median falls below 1.00x leaves (KEEP).
set -u
H=$(cd $(dirname $0) && pwd); SC1=$(cd $H/.. && pwd); ROOT=$(cd $SC1/../.. && pwd)
OUT=${1:?outdir}; shift; mkdir -p $OUT/o; OUT=$(cd $OUT && pwd); RUNS=${RUNS:-3}; TMO=${TMO:-1200}; VERIFY=${P2E_COLD_VERIFY:-bg}
IMG=${IMG:?image}; X=$IMG/examples
EXP=$ROOT/bench/s1/kernel/export_kb3.py; KERN=$IMG/cetta; CACHE=$OUT/cache; CCACHE=$OUT/ccache; KEEP=$OUT/ccache/keep; TV=$IMG/tv_formulas.metta
VST=$CCACHE/verify; COST=$CCACHE/cost; mkdir -p $VST $COST
TCC=${TCC:?t_cc}; KEYOPT="--kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt"
[ -n "${P2D_MEMO:-}" ] && KEYOPT="$KEYOPT --memo $P2D_MEMO"
cat $ROOT/bench/s2/inproc/search_dep.txt $ROOT/bench/s2/inproc/search_dep_s2.txt > $OUT/deny.txt
TM=/usr/bin/time
P2F=${P2F_EDIT:-0}; FEC=${FE_CHECK:-}; [ $P2F = 1 ] && [ -z "$FEC" ] && { echo 'P2F_EDIT=1 needs FE_CHECK' >&2; exit 2; }
RB=${P2G_REBUILD:-1}; GI=${P2G_GENINC:-1}; [ $P2F = 1 ] || { RB=0; GI=0; }
PH=${P2H_CONTRACT:-1}; [ $P2F = 1 ] || PH=0; REG=$ROOT/bench/sc1/contracts/registry.txt   # p2h
P3=${P3A_CERT:-1}; [ $P2F = 1 ] || P3=0; CERTD=$ROOT/bench/sc1/cert   # p3a
[ $P3 = 1 ] && [ ! -x "${P3A_TCERT:-}" ] && { echo 'P3A_CERT=1 needs P3A_TCERT (the t_cert witness binary)' >&2; exit 2; }
# p3b: the long-lived checker (bench/sc1/cert/p3b_checkd.py; two processes, the checker and the emitter, each started once).
# P3B_CHECKD=0: a fresh Python process per emit and per replay, as in P3A. P3B_CHECKD_DIR: daemons a runner started for many
# invocations (e2e_run.sh calls this script once per program); otherwise this invocation starts its own and stops them at exit.
CKD=${P3B_CHECKD:-1}; [ $P3 = 1 ] || CKD=0; CKDIR=""
if [ $CKD = 1 ]; then if [ -n "${P3B_CHECKD_DIR:-}" ] && [ -f $P3B_CHECKD_DIR/replay/ready ] && [ -f $P3B_CHECKD_DIR/emit/ready ]; then CKDIR=$P3B_CHECKD_DIR
  else CKDIR=$OUT/checkd; sh $CERTD/p3b_checkd.sh start $CKDIR > $OUT/checkd.start 2>&1; trap 'sh $CERTD/p3b_checkd.sh stop $CKDIR > /dev/null 2>&1' EXIT; fi; fi
[ $PH = 1 ] && KEYOPT="$KEYOPT --decl $REG --require ordered-stream --use closed"
now() { date +%s%N; }
ms() { echo $(( ($(now)-$1)/1000000 )); }
crun() { # crun TAG FILE -> rc ms into $OUT/o/TAG.{out,err}
  s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout $TMO ./cetta --lang petta --profile extended --space-engine native $2 > $OUT/o/$1.out 2> $OUT/o/$1.err); rc=$?
  echo "$rc $(ms $s)"; }
fgt() { $TM -f '%U %S' -a -o $FGC "$@"; }   # foreground cold step with its CPU (user+sys) appended to $FGC
cpums() { [ -s "$1" ] && awk '/^[0-9.]+ [0-9.]+$/ {t+=$1+$2} END {printf "%d", t*1000}' $1 || echo 0; }
loud() { echo "$*" | tee -a $OUT/log.txt; echo "!!! $*" >&2; }
vcommit() { # background (bg) or next-request (next) verification of $n: printed cold output vs the plain run, then put or drop
  set -- $(cat $OUT/o/$n.coldplain.rcms); v=$(python3 $H/p2e_verify.py $n $OUT/o/$n.cold.out $(cat $OUT/o/$n.caprc) $OUT/o/$n.coldplain.out $1); vrc=$?
  if [ $PH = 1 ] && [ $vrc = 0 ]; then   # p2h: the declaration, re-derived independently (background), before put
    pv=$(nice -n 19 python3 $ROOT/bench/sc1/contracts/p2h_decl.py verify $CCACHE/$(cat $OUT/o/$n.key) $REG $X/$n.decl 2>&1); pvr=$?; echo "$pv" | head -1 >> $OUT/o/$n.vlog
    [ $pvr = 0 ] || { vrc=9; v="$v P2H_DECL_MISMATCH"; echo "!!! P2H_DECL_MISMATCH $n: decl.json differs from its independent re-derivation; replay and key dropped" >&2; }; fi
  if [ $P3 = 1 ] && [ $vrc = 0 ]; then   # p3a: the certificate, emitted and replayed independently (background), before put
    [ $P2F = 1 ] && [ -f $OUT/o/$n.rbmode ] && { rebuild_commit; RBDONE=1; }   # the residual is the replay that put will store
    p3a_cert || { vrc=10; v="$v P3A_CERT_REJECT"; echo "!!! P3A_CERT_REJECT $n: $(cat $OUT/o/$n.p3a.why); replay and key dropped" >&2; }; fi
  if [ $vrc = 0 ]; then echo EQ > $VST/$n; [ $P2F = 1 ] && [ -f $OUT/o/$n.rbmode ] && [ -z "${RBDONE:-}" ] && rebuild_commit; $TCC put $X/$n.metta $CCACHE $KEYOPT --replay $X/acc_$n.replay.metta > $OUT/o/$n.put.out; echo "$v put=$(cut -c1-3 $OUT/o/$n.put.out)" >> $OUT/o/$n.vlog
    if [ $P2F = 1 ] && [ $co = 0 ] && [ ! -f $OUT/o/$n.p2hrefused ]; then i=0; while [ ! -f $OUT/o/$n.linready ] && [ $i -lt 3000 ]; do sleep 0.02; i=$((i+1)); done
      nice -n 19 python3 $H/p2f_lineage.py $n $OUT/o/$n.linsnap $CCACHE/p2f/$n $X/$n.metta $IMG $FEC $OUT/o/$n.coldplain.out >> $OUT/o/$n.vlog 2>&1
      [ $PH = 1 ] && p2h_declid $CCACHE/$(cat $OUT/o/$n.key)/decl.json > $CCACHE/p2f/$n.declid; fi
  else echo MISMATCH > $VST/$n; mkdir -p $KEEP; touch $KEEP/$n
    k=$(cat $OUT/o/$n.key); [ -d $CCACHE/$k ] && mv $CCACHE/$k $CCACHE/$k.dropped-$(date +%s)
    for a in replay route skel load; do [ -f $X/acc_$n.$a.metta ] && mv $X/acc_$n.$a.metta $OUT/o/$n.dropped.$a.metta; done
    [ $P2F = 1 ] && [ -f $OUT/o/$n.rcap.pid ] && { kill $(cat $OUT/o/$n.rcap.pid) 2>/dev/null; echo "REBUILD $n result=killed (verification DIFF)" >> $OUT/o/$n.vlog; }
    echo "$v DROPPED replay+key KEEP until next version" >> $OUT/o/$n.vlog
    case $vrc in 9|10) ;; *) echo "!!! VERIFY_MISMATCH $n: printed cold output differs from the plain run; replay and key dropped, program kept on the chainer" >&2;; esac
  fi; RBDONE=; }
p3a_cert() { # p3a: emit cert.json into the cache entry (p3a_emit.py, kernel witness via t_cert), then replay it (p3a_replay.py,
  # stdlib only, no kernel or exporter code) in the router context: the entry's files, the registry, override, tv library,
  # the replay file (residual) and the printed output. 0 = ACCEPT. Logs P3A_CERT (and P3A_CERT_REJECT reason) to the vlog.
  K=$CCACHE/$(cat $OUT/o/$n.key); CAPF=$OUT/o/$n.capture.out
  if [ -f $OUT/o/$n.rbmode ]; then CAPF=$OUT/o/$n.synth.out; grep -q "^REBUILD $n result=ok" $OUT/o/$n.vlog 2>/dev/null && CAPF=$OUT/o/$n.rcap.out; fi
  s=$(now); pe=$(ckd_call emit $n --tcert $P3A_TCERT --registry $REG --override $X/$n.decl --tvlib $TV --entry $K --program $X/$n.metta --replay $X/acc_$n.replay.metta --served-out $OUT/o/$n.cold.out --capture $CAPF --qprefix $X/acc_$n --name $n --answers native --out $K/cert.json); per=0; te=$(ms $s)
  inlist $n "${P3A_FORCE_BADCERT:-}" && echo "FORCED_BADCERT $n $(python3 $CERTD/p3a_corrupt.py $K/cert.json)" >> $OUT/o/$n.vlog   # test only
  s=$(now); pr=$(ckd_call replay $n $K/cert.json --entry $K --registry $REG --override $X/$n.decl --tvlib $TV --replay $X/acc_$n.replay.metta --served-out $OUT/o/$n.cold.out); tr=$(ms $s); prr=1; case "$pr" in "P3A_REPLAY ACCEPT "*) prr=0;; esac
  cp $K/cert.json $OUT/o/$n.cert.json 2>/dev/null
  case "$pe" in "P3A_EMIT ok"*) ;; *) per=1;; esac
  echo "P3A_CERT $n emit=$([ $per = 0 ] && echo ok || echo FAIL) replay=$(echo "$pr" | cut -d' ' -f2) emit_wall_ms=$te replay_wall_ms=$tr | $pe | $pr" >> $OUT/o/$n.vlog
  if [ $per = 0 ] && [ $prr = 0 ]; then return 0; fi
  if [ $per != 0 ]; then echo "emit failed: $pe" > $OUT/o/$n.p3a.why; else echo "$pr" | sed 's/^P3A_REPLAY //' > $OUT/o/$n.p3a.why; fi
  echo "P3A_CERT_REJECT $n $(cat $OUT/o/$n.p3a.why)" >> $OUT/o/$n.vlog; return 1; }
ckd_call() { # p3b: ckd_call MODE TAG ARGS.. -> the line p3a_emit.py / p3a_replay.py would print, plus ' via=checkd' (the
  # long-lived process answered) or ' via=process' (no daemon: a fresh process, as in P3A). TAG names the request FIFO.
  # p4a (P3B review finding 1): nothing here can block forever. The request line goes through a read-write open of
  # req.fifo (never blocks, even with no daemon reading). The response read has a timeout: a watchdog writes TIMEOUT into
  # the response FIFO after P3B_CKD_TMO s (default 30); then the FIFO is removed (a late answer cannot reach a later
  # request), CKD_TIMEOUT goes to stderr, and the command line runs (' via=process ckd_timeout=1').
  m=$1; t=$2; shift 2; ckt=
  if [ -n "$CKDIR" ] && [ -f $CKDIR/$m/pid ]; then read -r cpid < $CKDIR/$m/pid
    if kill -0 $cpid 2>/dev/null; then rq=$CKDIR/$m/rq.$t; rp=$CKDIR/$m/rp.$t; [ -p $rp ] || { rm -f $rp; mkfifo $rp; }; printf '%s\n' "$@" > $rq
      ( sleep ${P3B_CKD_TMO:-30}; printf 'TIMEOUT\n' 1<> $rp ) < /dev/null > /dev/null 2>&1 & ckw=$!   # detached: \$(..) must not wait for it
      printf '%s %s\n' $rq $rp 1<> $CKDIR/$m/req.fifo; out=; IFS= read -r out < $rp; kill $ckw 2>/dev/null
      if [ "$out" = TIMEOUT ]; then rm -f $rp; out=; ckt=" ckd_timeout=1"; echo "!!! CKD_TIMEOUT $m $t: no answer from the long-lived checker after ${P3B_CKD_TMO:-30} s; a fresh process runs" >&2; fi
      [ -n "$out" ] && { echo "$out via=checkd"; return 0; }; fi; fi
  if [ $m = replay ]; then echo "$(nice -n 19 python3 $CERTD/p3a_replay.py "$@" 2>&1 | tail -1) via=process$ckt"; else echo "$(nice -n 19 python3 $CERTD/p3a_emit.py "$@" 2>&1 | tail -1) via=process$ckt"; fi; }
rebuild_commit() { # p2g: after verification EQ of a P2F-answered version: the rebuilt capture's replay replaces the synthesized one
  if [ "$(cat $OUT/o/$n.rbmode)" = rebuild ]; then i=0; while [ ! -f $OUT/o/$n.rcap.rcms ] && [ $i -lt $(( (TMO + 120) * 50 )) ]; do sleep 0.02; i=$((i+1)); done
    set -- $(cat $OUT/o/$n.rcap.rcms 2>/dev/null || echo "- -"); rrc=$1; rms=$2; why=""; mkrc=-
    prc_=$(cut -d' ' -f1 $OUT/o/$n.coldplain.rcms 2>/dev/null)   # a failing program's capture is used only if it fails as the plain run did
    if [ "$rrc" != - ] && [ "$rrc" != 124 ] && [ "$rrc" = "$prc_" ]; then env $(cat $OUT/o/$n.p2hdecl 2>/dev/null) python3 $SC1/lazy/mk_replay.py $X/acc_$n $OUT/o/$n.rcap.out $OUT/o/$n.rcapexp.out > $OUT/o/$n.rcap.mk.log 2>&1; mkrc=$?
      [ $mkrc = 0 ] || why="mk_replay rc=$mkrc"; [ -z "$why" ] && ! cmp -s $OUT/o/$n.rcapexp.out $OUT/o/$n.coldplain.out && why="expansion != plain"
    else why="capture rc=$rrc plain rc=$prc_"; fi
    if [ -z "$why" ]; then cp $OUT/o/$n.rcapexp.out $OUT/o/$n.capexp.out; python3 $H/mk_skel.py $X/acc_$n.replay.metta $X/acc_$n.skel.metta $X/acc_$n.load.metta > /dev/null 2>&1
      i=0; while [ ! -f $OUT/o/$n.linready ] && [ $i -lt 3000 ]; do sleep 0.02; i=$((i+1)); done; cp $OUT/o/$n.rcap.out $OUT/o/$n.linsnap/capture.out; res=ok; src=rebuild
    else [ $mkrc = - ] || for a in replay skel load; do cp $OUT/o/$n.synth.$a.metta $X/acc_$n.$a.metta; done; res=fail; src=synth; fi
    echo "REBUILD $n result=$res${why:+ why=$(echo $why | tr ' ' _)} capture_rc=$rrc capture_ms=$rms capture_cpu_ms=$(cpums $OUT/o/$n.rcpu) capw_lines=$(grep -c '^(capw' $OUT/o/$n.rcap.out 2>/dev/null) synth_capw_lines=$(grep -c '^(capw' $OUT/o/$n.synth.out)" >> $OUT/o/$n.vlog
  else src=synth; fi
  cp $X/acc_$n.replay.metta $OUT/o/$n.put.replay.metta; echo "PUTREPLAY $n src=$src sha=$(sha256sum $X/acc_$n.replay.metta | cut -c1-16) synth_sha=$(sha256sum $OUT/o/$n.synth.replay.metta | cut -c1-16)" >> $OUT/o/$n.vlog; }
inlist() { for x in $2; do [ "$x" = "$1" ] && return 0; done; return 1; }
p2h_declid() { sed -n 's/.*"contract": "\([^"]*\)", "decl_inputs": "\([0-9a-f]*\)".*"weight": "\([^"]*\)".*/\1 \2 \3/p' $1 2>/dev/null; }   # p2h: contract, inputs, weight
CO=$(grep -v '^#' $ROOT/bench/s2/inproc/chainer_only.txt)
echo "# accept_p2f.sh p2f=$P2F fe_check=$([ -n "$FEC" ] && sha256sum $FEC | cut -c1-16) $(date -u +%FT%TZ) host=$(hostname) nproc=$(nproc) load=$(cut -d' ' -f1-3 /proc/loadavg) RUNS=$RUNS verify=$VERIFY nmin=${P2E_COST_NMIN:-3} nmax=${P2E_COST_NMAX:-9} h=${P2E_COST_H:-0.05} cetta=$(sha256sum $KERN | cut -c1-16) tcc=$(sha256sum $TCC | cut -c1-16) head=$(git -C $ROOT rev-parse --short HEAD) dirty=$(git -C $ROOT status --porcelain | grep -v '^??' | wc -l)" | tee -a $OUT/log.txt
for n in "$@"; do
  co=0; for c in $CO; do [ $c = $n ] && co=1; done
  FGC=$OUT/o/$n.fgcpu; BGC=$OUT/o/$n.bgcpu; : > $FGC; rm -rf $OUT/o/$n.linsnap $OUT/o/$n.linready $OUT/o/$n.p2f.json; [ $P2F = 1 ] && rm -f $OUT/o/$n.rbmode $OUT/o/$n.rcap.* $OUT/o/$n.rcapexp.out $OUT/o/$n.rcpu $OUT/o/$n.synth.*.metta $OUT/o/$n.put.replay.metta $OUT/o/$n.geninc.*; rm -f $BGC $OUT/o/$n.fgdone $OUT/o/$n.coldplain.rcms $OUT/o/$n.vdone $OUT/o/$n.vlog $VST/$n $COST/$n.json; [ $PH = 1 ] && rm -f $OUT/o/$n.p2hrefused $OUT/o/$n.p2hdecl; MKENV=""
  # p2g: a KEEP marker left by an older version (e.g. its verification DIFF) does not hold this newer version on the chainer
  # (P2E's rounds already compare mtimes; the probe, the cost gate and FINAL tested only for the file)
  if [ $P2F = 1 ] && [ -f $KEEP/$n ] && [ $X/$n.metta -nt $KEEP/$n ]; then rm -f $KEEP/$n; echo "KEEP_STALE $n removed (older version's marker)" | tee -a $OUT/log.txt; fi
  # ---------------- cold path (key MISS) ----------------
  s0=$(now); echo PENDING > $VST/$n
  NICE=""; [ $VERIFY = bg ] && NICE="nice -n 19"
  # the plain run (bg: background verification at low priority; par: P2D's concurrent check)
  PP=""; [ $VERIFY = next ] || { ( [ $VERIFY = bg ] && [ -n "${P2E_VERIFY_DELAY_S:-}" ] && sleep $P2E_VERIFY_DELAY_S
    s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 $TM -f '%U %S' -o $BGC $NICE timeout $TMO ./cetta --lang petta --profile extended --space-engine native $X/$n.metta > $OUT/o/$n.coldplain.out 2> $OUT/o/$n.coldplain.err); prc=$?
    echo "$prc $(ms $s)" > $OUT/o/$n.coldplain.rcms.t; mv $OUT/o/$n.coldplain.rcms.t $OUT/o/$n.coldplain.rcms
    [ $VERIFY = bg ] || exit 0
    while [ ! -f $OUT/o/$n.fgdone ]; do sleep 0.02; done
    if [ "$(cat $OUT/o/$n.fgdone)" = OK ]; then vcommit
    else echo REFUSED > $VST/$n; echo "VERIFY $n result=NA (structural check failed; plain output printed)" >> $OUT/o/$n.vlog; fi
    echo $(ms $s0) > $OUT/o/$n.vdone ) & PP=$!; }
  s=$(now); r=$(fgt $TCC cc $X/$n.metta $CCACHE $KEYOPT); t_key=$(ms $s); set -- $r; kst=$1; echo $2 > $OUT/o/$n.key
  [ "$kst" = MISS ] || [ "$kst" = REFUSED ] || echo "WARN $n first C lookup was $kst"
  DAG=$5; p2hr=-; p2hus=-
  if [ $PH = 1 ]; then p2hr=$(echo "$r" | sed -n 's/.* p2h=\([^ ]*\).*/\1/p'); p2hus=$(echo "$r" | sed -n 's/.* p2h_us=\([^ ]*\).*/\1/p')
    MKENV="P2H_DECL=$(dirname $DAG)/decl.json"; echo "$MKENV" > $OUT/o/$n.p2hdecl
    if [ "$kst" = REFUSED ]; then co=1; touch $OUT/o/$n.p2hrefused; mkdir -p $KEEP; touch $KEEP/$n
      echo "P2H_REFUSED $n at load: $p2hr (the pack's declaration does not cover the router's context ordered-stream/closed); the file runs on the chainer" | tee -a $OUT/log.txt; fi; fi
  DAG=$5; MAP=$(dirname $DAG)/kb.map; [ "${P2G_GENINC_CHECK:-0}" = 1 ] && [ $GI = 1 ] && { ln -f $DAG $OUT/o/$n.geninc.dag; ln -f $MAP $OUT/o/$n.geninc.map; }; exp_c=$(echo $r | sed 's/.*export_ms=\([0-9.]*\).*/\1/'); sig_c=$(echo $r | sed 's/.*sig_ms=\([0-9.]*\).*/\1/')
  # p2f: the fast-edit check against the previous verified version (lineage), if any
  p2f=no; why_p2f=off; t_fe=0; LIN=$CCACHE/p2f/$n
  if [ $P2F = 1 ]; then why_p2f=no_lineage
    if [ $co = 1 ]; then why_p2f=chainer_only
    elif [ $PH = 1 ] && [ -d $LIN/rec ] && [ "$(p2h_declid $(dirname $DAG)/decl.json)" != "$(cat $CCACHE/p2f/$n.declid 2>/dev/null)" ]; then why_p2f=decl_changed
    elif [ -d $LIN/rec ]; then s=$(now); fc=$(fgt $FEC check $LIN/rec $X/$n.metta); t_fe=$(ms $s); echo "$fc" > $OUT/o/$n.fecheck
      set -- $fc; if [ "${2:-}" = covered ]; then p2f=yes; why_p2f=covered; else why_p2f=$(echo "$fc" | sed -n 's/.*reason=\([^ ]*\).*/\1/p'); why_p2f=not_covered:${why_p2f:-check_failed}; fi
    fi
  fi
  s=$(now); fgt python3 $ROOT/bench/s2/inproc/proof_proto2.py $DAG $MAP > $OUT/o/$n.proto2.out 2> $OUT/o/$n.proto2.err; t_proofs=$(ms $s)
  if [ $GI = 1 ] && [ $co = 0 ]; then mkdir -p $CCACHE/p2f; s=$(now); fgt env P2D_IMG=$IMG GENINC_MEMO=$CCACHE/p2f/$n.genmemo python3 $H/gen_lazy_inc.py $X/$n.metta $DAG $MAP $OUT/o/$n.proto2.out $X/acc_$n > $OUT/o/$n.gen.log 2>$OUT/o/$n.geninc.err; t_gen=$(ms $s); cat $OUT/o/$n.geninc.err >> $OUT/o/$n.gen.log
  else s=$(now); fgt env P2D_IMG=$IMG python3 $SC1/lazy/gen_lazy.py $X/$n.metta $DAG $MAP $OUT/o/$n.proto2.out $X/acc_$n > $OUT/o/$n.gen.log 2>&1; t_gen=$(ms $s); fi
  t_syn=0; t_ans=0; ans_rc=-; syn=-
  if [ $p2f = yes ]; then
    # p2f: capture lines from the previous capture plus the edit (no capture run), replay, then the replay run answers
    s=$(now); inj=0; inlist $n "${P2F_FORCE_MISMATCH:-}" && inj=1; syn=$(fgt env P2F_INJECT_STALE=$inj python3 $H/p2f_synth.py $LIN $X/acc_$n $X/$n.metta $IMG $OUT/o/$n.synth.out); src=$?; t_syn=$(ms $s); echo "$syn" > $OUT/o/$n.p2f.json
    if inlist $n "${P2F_FORCE_MISMATCH:-}"; then echo "FORCED_MISMATCH $n p2f synth $(echo $syn | tr -d ' ' | cut -c1-200)" | tee -a $OUT/log.txt; fi
    if [ $src = 0 ]; then s=$(now); fgt env $MKENV python3 $SC1/lazy/mk_replay.py $X/acc_$n $OUT/o/$n.synth.out > $OUT/o/$n.mk.log 2>&1; mk_rc=$?; t_mk=$(ms $s)
      fgt python3 $H/mk_skel.py $X/acc_$n.replay.metta $X/acc_$n.skel.metta $X/acc_$n.load.metta > /dev/null 2>&1
    else mk_rc=-; t_mk=0; fi
    if [ $src = 0 ] && [ $mk_rc = 0 ] && ! grep -Eq '\((cap|capq|capqc|capw|capw-end)[[:space:])]' $X/$n.metta; then
      s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 $TM -f '%U %S' -a -o $FGC timeout $TMO ./cetta --lang petta --profile extended --space-engine native $X/acc_$n.replay.metta > $OUT/o/$n.p2fans.out 2> $OUT/o/$n.p2fans.err); ans_rc=$?; t_ans=$(ms $s)
      if [ $ans_rc != 124 ] && ! grep -Eq '^\((cap|capq|capqc|capw|capw-end) ' $OUT/o/$n.p2fans.out; then
        cp $OUT/o/$n.p2fans.out $OUT/o/$n.cold.out; cap_rc=$ans_rc; t_cap=0
        # p2g item 1: this version's capexp.out (never the previous version's); p2g item 2: rebuild mode for vcommit
        rm -f $OUT/o/$n.capexp.out; cp $OUT/o/$n.p2fans.out $OUT/o/$n.capexp.out
        for a in replay skel load; do cp $X/acc_$n.$a.metta $OUT/o/$n.synth.$a.metta; done
        [ $RB = 1 ] && echo rebuild > $OUT/o/$n.rbmode || echo synth > $OUT/o/$n.rbmode
      else p2f=fallback; why_p2f="replay_run_rc=$ans_rc"; fi
    else p2f=fallback; why_p2f="synth=$src,mk_replay=$mk_rc$(grep -Eq '\((cap|capq|capqc|capw|capw-end)[[:space:])]' $X/$n.metta && echo ,tag_head)"; fi
    [ $p2f = fallback ] && echo "P2F_FALLBACK $n $why_p2f (P2E cold path follows)" | tee -a $OUT/log.txt
  fi
  if [ $p2f = yes ]; then :
  elif [ $co = 1 ]; then
    cp $X/$n.metta $X/acc_$n.replay.metta; cp $X/$n.metta $X/acc_$n.route.metta
    s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 $TM -f '%U %S' -a -o $FGC timeout $TMO ./cetta --lang petta --profile extended --space-engine native $X/$n.metta > $OUT/o/$n.capture.out 2> $OUT/o/$n.capture.err); cap_rc=$?; t_cap=$(ms $s); t_mk=0; mk_rc=0
    cp $OUT/o/$n.capture.out $OUT/o/$n.capexp.out
  else
    s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 $TM -f '%U %S' -a -o $FGC timeout $TMO ./cetta --lang petta --profile extended --space-engine native $X/acc_$n.capture.metta > $OUT/o/$n.capture.out 2> $OUT/o/$n.capture.err); cap_rc=$?; t_cap=$(ms $s)
    if inlist $n "${P2E_FORCE_MISMATCH:-}"; then python3 $H/p2e_force_mismatch.py $n $OUT/o/$n.capture.out | tee -a $OUT/log.txt; fi
    s=$(now); fgt env $MKENV python3 $SC1/lazy/mk_replay.py $X/acc_$n $OUT/o/$n.capture.out $OUT/o/$n.capexp.out > $OUT/o/$n.mk.log 2>&1; mk_rc=$?; t_mk=$(ms $s)
    fgt python3 $H/mk_skel.py $X/acc_$n.replay.metta $X/acc_$n.skel.metta $X/acc_$n.load.metta > /dev/null 2>&1
  fi
  echo $cap_rc > $OUT/o/$n.caprc
  pl_ms=-; pl_rc=-; t_wait=0
  if [ $VERIFY = par ]; then s=$(now); wait $PP; t_wait=$(ms $s); set -- $(cat $OUT/o/$n.coldplain.rcms); pl_rc=$1; pl_ms=$2
    s=$(now); g=$(fgt python3 $H/p2d_coldgate.py $n $X/$n.metta $OUT/o/$n.capture.out $cap_rc $mk_rc $OUT/o/$n.capexp.out $OUT/o/$n.cold.out $OUT/o/$n.coldplain.out $pl_rc); grc=$?; t_gate=$(ms $s)
  elif [ $p2f = yes ]; then t_gate=0; grc=0; g="COLDGATE $n struct=OK plain=NA printed=p2f_replay replay_rc=$ans_rc"; echo OK > $OUT/o/$n.fgdone
  else s=$(now); g=$(fgt python3 $H/p2d_coldgate.py $n $X/$n.metta $OUT/o/$n.capture.out $cap_rc $mk_rc $OUT/o/$n.capexp.out $OUT/o/$n.cold.out); grc=$?; t_gate=$(ms $s)
    if [ $grc = 0 ]; then echo OK > $OUT/o/$n.fgdone
    elif [ $VERIFY = next ]; then echo FAIL > $OUT/o/$n.fgdone; echo REFUSED > $VST/$n; s=$(now)
      (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 $TM -f '%U %S' -a -o $FGC timeout $TMO ./cetta --lang petta --profile extended --space-engine native $X/$n.metta > $OUT/o/$n.coldplain.out 2> $OUT/o/$n.coldplain.err); prc=$?; t_wait=$(ms $s)
      echo "$prc $t_wait" > $OUT/o/$n.coldplain.rcms; pl_rc=$prc; pl_ms=$t_wait; cp $OUT/o/$n.coldplain.out $OUT/o/$n.cold.out; g="$g plain_from=second_run"
      echo "VERIFY $n result=NA (structural check failed; plain output printed)" >> $OUT/o/$n.vlog
    else echo FAIL > $OUT/o/$n.fgdone; s=$(now); while [ ! -f $OUT/o/$n.coldplain.rcms ]; do sleep 0.02; done; t_wait=$(ms $s)
      set -- $(cat $OUT/o/$n.coldplain.rcms); pl_rc=$1; pl_ms=$2; cp $OUT/o/$n.coldplain.out $OUT/o/$n.cold.out; g="$g plain_from=background_run"; fi
  fi
  # the answer is printed here (cold.out): the cold wall time ends
  t_cold=$(ms $s0); fg_cpu=$(cpums $FGC)
  if [ $p2f = yes ] && [ $RB = 1 ]; then   # p2g item 2: the version's full capture, in the background (nice 19), after the answer
    ( s=$(now); cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 $TM -f '%U %S' -o $OUT/o/$n.rcpu nice -n 19 sh -c 'echo $$ > '$OUT/o/$n.rcap.pid'; exec timeout '$TMO' ./cetta --lang petta --profile extended --space-engine native '$X/acc_$n.capture.metta > $OUT/o/$n.rcap.out 2> $OUT/o/$n.rcap.err
      echo "$? $(ms $s)" > $OUT/o/$n.rcap.rcms.t; mv $OUT/o/$n.rcap.rcms.t $OUT/o/$n.rcap.rcms ) &
  fi
  if [ $P2F = 1 ] && [ $co = 0 ] && [ $grc = 0 ]; then S=$OUT/o/$n.linsnap; mkdir -p $S
    if [ $p2f = yes ]; then cp $OUT/o/$n.synth.out $S/capture.out; else cp $OUT/o/$n.capture.out $S/capture.out; fi
    cp $X/$n.metta $S/prog.metta; [ -f $X/acc_$n.capture.metta ] && cp $X/acc_$n.capture.metta $S/capture.metta
    for q in closedq openq writeq; do [ -f $X/acc_$n.$q.json ] && cp $X/acc_$n.$q.json $S/$q.json; done; touch $OUT/o/$n.linready; fi
  if [ $VERIFY = par ]; then s=$(now); [ $grc = 0 ] && $TCC put $X/$n.metta $CCACHE $KEYOPT --replay $X/acc_$n.replay.metta >> $OUT/log.txt; [ $grc = 0 ] && echo EQ > $VST/$n; t_put=$(ms $s); else t_put=bg; fi
  echo "$g" | tee -a $OUT/log.txt
  if [ $grc != 0 ]; then mkdir -p $KEEP; touch $KEEP/$n; [ $VERIFY = bg ] || echo REFUSED > $VST/$n; echo "KEEP $n after cold (cold gate)" | tee -a $OUT/log.txt; fi
  # a lookup right after the answer (live-router race): served only if the key check says HIT, and a HIT requires EQ
  if [ $VERIFY != par ]; then
    vs0=$(cat $VST/$n); if [ -f $KEEP/$n ]; then pst=KEEP; else pr=$($TCC cc $X/$n.metta $CCACHE $KEYOPT --replay $X/acc_$n.replay.metta); pst=${pr%% *}; fi
    vs1=$(cat $VST/$n); viol=no; [ "$pst" = HIT ] && [ "$vs0" != EQ ] && [ "$vs1" != EQ ] && viol=YES
    echo "PENDINGPROBE $n verify_state_before=$vs0 sigst=$pst verify_state_after=$vs1 served=$([ "$pst" = HIT ] && echo replay || echo chainer) violation=$viol" | tee -a $OUT/log.txt
  fi
  # harness only: wait for the background job before the timed rounds, so that it cannot disturb their timings
  if [ $VERIFY = next ] && [ "$(cat $VST/$n)" = PENDING ]; then
    # the next request: served by the chainer (NOREPLAY above); its run is the verification
    set -- $(crun $n.coldplain $X/$n.metta); echo "$1 $2" > $OUT/o/$n.coldplain.rcms; nx_ms=$2; vcommit; echo "NEXTREQ $n served=chainer ms=$nx_ms verify=$(cat $VST/$n)" | tee -a $OUT/log.txt
  fi
  s=$(now); [ -n "$PP" ] && wait $PP; t_bgwait=$(ms $s); [ -f $OUT/o/$n.coldplain.rcms ] && { set -- $(cat $OUT/o/$n.coldplain.rcms); pl_rc=$1; pl_ms=$2; }; bg_cpu=$(cpums $BGC)
  vdone=$(cat $OUT/o/$n.vdone 2>/dev/null || echo -)
  p2gf=""; if [ $P2F = 1 ]; then   # p2g fields (P2F_EDIT=1 only)
    rbl=$(grep '^REBUILD ' $OUT/o/$n.vlog 2>/dev/null | tail -1); pul=$(grep '^PUTREPLAY ' $OUT/o/$n.vlog 2>/dev/null | tail -1); gil=$(grep '^GENINC ' $OUT/o/$n.geninc.err 2>/dev/null | tail -1)
    p2gf=" p2g_rebuild=$(echo "$rbl" | sed -n 's/.* result=\([^ ]*\).*/\1/p') p2g_rebuild_ms=$(echo "$rbl" | sed -n 's/.* capture_ms=\([^ ]*\).*/\1/p') p2g_put_src=$(echo "$pul" | sed -n 's/.* src=\([^ ]*\).*/\1/p') p2g_capexp=$([ -f $OUT/o/$n.capexp.out ] && { cmp -s $OUT/o/$n.capexp.out $OUT/o/$n.cold.out && echo eq_printed || echo other; } || echo none) gen_inc=$(echo "$gil" | sed -n 's/.* mode=\([^ ]*\).*/\1/p')"
    [ $PH = 1 ] && p2gf="$p2gf p2h_load=$p2hr p2h_load_us=$p2hus p2h_verify=$(sed -n 's/^P2H_VERIFY \([A-Z]*\).*/\1/p' $OUT/o/$n.vlog 2>/dev/null | tail -1)"
    [ $P3 = 1 ] && p2gf="$p2gf p3a_cert=$(sed -n 's/^P3A_CERT [^ ]* emit=\([a-zA-Z]*\) replay=\([A-Z_]*\).*/\1:\2/p' $OUT/o/$n.vlog 2>/dev/null | tail -1) p3a_emit_ms=$(sed -n 's/^P3A_CERT .* emit_wall_ms=\([0-9]*\).*/\1/p' $OUT/o/$n.vlog 2>/dev/null | tail -1) p3a_replay_ms=$(sed -n 's/^P3A_CERT .* replay_wall_ms=\([0-9]*\).*/\1/p' $OUT/o/$n.vlog 2>/dev/null | tail -1)"
    if [ "${P2G_GENINC_CHECK:-0}" = 1 ] && [ $GI = 1 ] && [ $co = 0 ]; then   # untimed: full gen_lazy.py vs gen_lazy_inc.py, every output file
      R=$OUT/o/$n.geninc.ref; rm -rf $R; mkdir -p $R; env P2D_IMG=$IMG python3 $SC1/lazy/gen_lazy.py $X/$n.metta $OUT/o/$n.geninc.dag $OUT/o/$n.geninc.map $OUT/o/$n.proto2.out $R/acc_$n > $R/gen.log 2>&1
      # (hard links taken at the miss: a verification DIFF moves the cache entry aside before this untimed check runs)
      gid=$(python3 $H/p2g_geninc_cmp.py $R/acc_$n $X/acc_$n - - $OUT/o/$n.geninc.dag=$DAG $OUT/o/$n.geninc.map=$MAP); rm -f $OUT/o/$n.geninc.dag $OUT/o/$n.geninc.map; echo "GENINC_IDENTITY $n $gid" | tee -a $OUT/log.txt; p2gf="$p2gf geninc_identity=${gid%% *}"; rm -rf $R; fi
  fi
  if [ $VERIFY != par ]; then cat $OUT/o/$n.vlog | tee -a $OUT/log.txt; grep -q DROPPED $OUT/o/$n.vlog && { if grep -q '^P3A_CERT_REJECT ' $OUT/o/$n.vlog; then loud "P3A_CERT_REJECT $n certificate rejected by the replayer; replay and key DROPPED; KEEP $n until its next version"; else loud "VERIFY_MISMATCH $n printed cold output != plain; replay and key DROPPED; KEEP $n until its next version"; fi; }; fi
  echo "COLD $n chainer_only=$co verify=$VERIFY p2f=$p2f p2f_why=$why_p2f fe_ms=$t_fe synth_ms=$t_syn answer_run_ms=$t_ans answer_rc=$ans_rc synth=$(echo "$syn" | tr -d ' ') key_miss_ms=$t_key key_sig_inner_ms=$sig_c cexport_inner_ms=$exp_c proofs_ms=$t_proofs gen_ms=$t_gen capture_ms=$t_cap capture_rc=$cap_rc mkreplay_ms=$t_mk mkreplay_rc=$mk_rc plain_cold_ms=$pl_ms plain_cold_rc=$pl_rc plain_wait_ms=$t_wait gate_ms=$t_gate put_ms=$t_put cold_wall_ms=$t_cold fg_cpu_ms=$fg_cpu bg_cpu_ms=$bg_cpu verify_done_ms=$vdone verify_state=$(cat $VST/$n) harness_bgwait_ms=$t_bgwait$p2gf" | tee -a $OUT/log.txt
  # evidence only (untimed): the C export equals the python export_kb3.py export
  r=$(python3 $SC1/sigcache.py $X/$n.metta --cache $CACHE --exporter $EXP --kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt $([ $PH = 1 ] && echo "--decl $REG --require ordered-stream")); set -- $r
  e=EQ; cmp -s $3 $DAG || e=DIFF_DAG; cmp -s $4 $MAP || e="$e DIFF_MAP"; echo "EXPORTCMP $n c_vs_py=$e" | tee -a $OUT/log.txt
  # ---------------- cost gate: probation pairs ----------------
  CS=$COST/$n.json
  if [ -n "${P2E_COLD_ONLY:-}" ]; then echo "FINAL $n state=cold_only verify=$(cat $VST/$n)" | tee -a $OUT/log.txt; continue; fi
  if [ ! -f $KEEP/$n ]; then
    why=""; [ $co = 1 ] && why="chainer-only workload"; grep -Eq 'kept 0( |$)|queries 0( |$)' $OUT/o/$n.gen.log && why="no native answer possible"
    [ "$(cat $VST/$n)" = EQ ] || why="verification not EQ"
    if [ -n "$why" ]; then mkdir -p $KEEP; touch $KEEP/$n; echo "KEEP $n before probation ($why)" | tee -a $OUT/log.txt
    else i=0; d=MORE
      while [ $d = MORE ]; do
        if [ $((i % 2)) = 0 ]; then ORD="plain replay"; else ORD="replay plain"; fi
        for a in $ORD; do
          if [ $a = plain ]; then set -- $(crun $n.probe$i.plain $X/$n.metta); prc=$1; pms=$2
          else s=$(now); cr=$($TCC cc $X/$n.metta $CCACHE $KEYOPT --replay $X/acc_$n.replay.metta); kms=$(ms $s); kst=${cr%% *}
            set -- $(crun $n.probe$i.replay $X/acc_$n.replay.metta); rrc=$1; rms=$2; fi
        done
        g=PASS; { [ "$kst" = HIT ] && cmp -s $OUT/o/$n.probe$i.plain.out $OUT/o/$n.probe$i.replay.out && [ $prc = $rrc ]; } || g=FAIL
        python3 $H/p2e_cost.py $CS add $pms $rms $kms probe$i
        echo "PROBE $n i=$i order=$(echo $ORD | tr ' ' ,) plain_ms=$pms replay_ms=$rms key_ms=$kms sigst=$kst gate=$g" | tee -a $OUT/log.txt
        if [ $g != PASS ]; then d=KEEP; mkdir -p $KEEP; touch $KEEP/$n; echo "KEEP $n after probation (probe gate FAIL)" | tee -a $OUT/log.txt; break; fi
        dl=$(python3 $H/p2e_cost.py $CS decide); d=${dl%% *}; echo "COSTDEC $n after=probe$i $dl" | tee -a $OUT/log.txt
        i=$((i+1))
      done
      [ $d = KEEP ] && [ ! -f $KEEP/$n ] && { mkdir -p $KEEP; touch $KEEP/$n; echo "KEEP $n after probation (cost)" | tee -a $OUT/log.txt; }
    fi
  fi
  # ---------------- warm rounds ----------------
  r=1; while [ $r -le $RUNS ]; do
    if [ $co = 1 ]; then ARMS="plain replay"; else ARMS="plain replay route skel load"; fi
    [ $((r % 2)) = 0 ] && ARMS=$(echo $ARMS | tr ' ' '\n' | tac | tr '\n' ' ')
    for a in $ARMS; do
      f=$X/acc_$n.$a.metta; [ $a = plain ] && f=$X/$n.metta
      [ $a != plain ] && [ ! -f $f ] && f=$X/$n.metta   # dropped replay: the arm runs the chainer
      sst=-; if [ $a = replay ] && [ -f $KEEP/$n ]; then
        s=$(now); i=0; while [ $i -lt 1000 ]; do [ -f $KEEP/$n ] && [ ! $X/$n.metta -nt $KEEP/$n ]; i=$((i+1)); done; kus=$(ms $s)
        if [ -f $KEEP/$n ] && [ ! $X/$n.metta -nt $KEEP/$n ]; then sst=KEEP; f=$X/$n.metta; fi; vs=0; echo "${sst} keep-marker us_per_check=$kus" > $OUT/o/$n.r$r.sig
      fi
      if [ $a = replay ] && [ "$sst" != KEEP ]; then s=$(now); cr=$($TCC cc $X/$n.metta $CCACHE $KEYOPT --replay $f); vs=$(ms $s); sst=${cr%% *}; echo "$cr" > $OUT/o/$n.r$r.sig
        [ "$sst" = HIT ] && [ "$(cat $VST/$n)" != EQ ] && { loud "VIOLATION $n r$r key HIT while verify_state=$(cat $VST/$n); served the chainer"; sst=HIT_UNVERIFIED; }
        [ "$sst" = HIT ] || f=$X/$n.metta; elif [ $a != replay ]; then vs=0; fi
      set -- $(crun $n.$a.r$r $f); [ $a = replay ] && { rp1=$2; vs1=$vs; sst1=$sst; }; [ $a = plain ] && pl1=$2
      echo "$n $a r$r rc=$1 ms=$2 sig_ms=$vs lines=$(wc -l < $OUT/o/$n.$a.r$r.out) sigst=$sst$([ "$sst" = KEEP ] && echo " keep_us=$kus")" | tee -a $OUT/log.txt
    done
    g=FAIL; cmp -s $OUT/o/$n.plain.r$r.out $OUT/o/$n.replay.r$r.out && [ "$(grep "^$n plain r$r " $OUT/log.txt | tail -1 | sed 's/.*rc=\([0-9]*\).*/\1/')" = "$(grep "^$n replay r$r " $OUT/log.txt | tail -1 | sed 's/.*rc=\([0-9]*\).*/\1/')" ] && g=PASS
    c=-; [ -f $OUT/o/$n.capexp.out ] && { cmp -s $OUT/o/$n.plain.r$r.out $OUT/o/$n.capexp.out && c=EQ || c=DIFF; }
    p=-; [ -f $OUT/o/$n.cold.out ] && { cmp -s $OUT/o/$n.plain.r$r.out $OUT/o/$n.cold.out && p=EQ || p=DIFF; }
    echo "GATE $n r$r replay_vs_plain=$g capture_expanded_vs_plain=$c cold_printed_vs_plain=$p" | tee -a $OUT/log.txt
    if [ ! -f $KEEP/$n ]; then
      if [ $g != PASS ] || [ "$c" = DIFF ] || [ "$sst1" != HIT ]; then mkdir -p $KEEP; touch $KEEP/$n; echo "KEEP $n after r$r (gate/key: gate=$g capexp=$c sigst=$sst1)" | tee -a $OUT/log.txt
      else python3 $H/p2e_cost.py $CS add $pl1 $rp1 $vs1 r$r; dl=$(python3 $H/p2e_cost.py $CS decide); echo "COSTDEC $n after=r$r $dl" | tee -a $OUT/log.txt
        [ "${dl%% *}" = KEEP ] && { mkdir -p $KEEP; touch $KEEP/$n; echo "KEEP $n after r$r (cost: no-regression exit)" | tee -a $OUT/log.txt; }
      fi
    fi
    r=$((r+1))
  done
  echo "FINAL $n state=$([ -f $KEEP/$n ] && echo chainer || echo routed) verify=$(cat $VST/$n)" | tee -a $OUT/log.txt
done
echo ACCEPT_DONE | tee -a $OUT/log.txt
