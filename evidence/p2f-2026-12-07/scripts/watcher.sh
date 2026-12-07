# waits for sets1, then swaps in the guarded p2f_synth.py (prepared as p2f_synth.guard.py), commits it, and starts chain2 under flock
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2f; D=$P/scratch/p2f
while ! grep -q SETS1_DONE $D/sets1.log; do sleep 20; done
cp $D/p2f_synth.guard.py $W/bench/sc1/accept/p2f_synth.py
cd $W && git add bench/sc1/accept/p2f_synth.py bench/sc1/accept/p2f_edit_table.py docs/p2f-edit-capture-skip.md && git commit -q -m "p2f: guard (P2F_GUARD=deletes, default): an edit that changes a TV or adds/changes a query takes the P2E cold path (sets1 with the guard off: such covered edits gave wrong first answers, caught by the verification); table: CPU, replay equality, capture-arm subsets; design doc draft" && echo "committed $(git rev-parse --short HEAD)" > $D/watcher.out
cd $D && flock /tmp/cettapack-bench.lock sh chain2.sh > chain2.out 2>&1
echo WATCHER_DONE >> $D/watcher.out
