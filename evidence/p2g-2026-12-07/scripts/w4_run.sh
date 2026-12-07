# p2g w4 lineage (run in parallel with run_all.sh's other steps, own image img_w4, not under the bench flock: a w4 version
# takes 25-60 min, mostly background verification + capture rebuild at nice 19). P2E arm on v1 only. TMO 3600 s.
. /home/openclaw/research-agent/projects/cettapack/scratch/p2g/env.sh
env IMG=$D/img_w4 TMO=3600 RUNS_AFTER=0 WORKCHECK=0 NB=0 MAXTRY=10 P2E_ARM_VERSIONS=1 sh $A/p2g_chain.sh $D/chains_w4/s1_w4 s1_w4 3 > $D/chains_w4/s1_w4.log 2>&1
echo "w4 rc=$? $(date -u +%T)" >> $D/chains_w4/done.txt
