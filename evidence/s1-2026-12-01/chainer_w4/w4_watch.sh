#!/bin/sh
cd /hive/protomega/work/pln-s1
while [ -d /proc/1864333 ]; do sleep 10; done
sleep 3
echo "pilot: $(cat w4_pilot.out | tr '\n' ' ')"
O=out/w4_pilot
echo "exit=$(cat $O/s1_w4.r1.exit 2>/dev/null) time=$(tail -n 1 $O/s1_w4.r1.time 2>/dev/null) stdout_lines=$(wc -l < $O/s1_w4.r1.stdout) stderr_bytes=$(wc -c < $O/s1_w4.r1.stderr)"
head -c 400 $O/s1_w4.r1.stderr; echo
python3 - <<'PY'
import re
P=r'\(STV ([-0-9.eE]+) ([-0-9.eE]+)\)'
L=open('out/w4_pilot/s1_w4.r1.stdout',errors='replace').read().splitlines()
ans=[l for l in L if l.startswith('((:') or l=='()']
ch=[tuple(map(float,re.findall(P,l)[-1])) if re.findall(P,l) else None for l in ans]
k=[tuple(map(float,re.findall(P,l)[-1])) for l in open('kernel/w4.kernel.out') if l.startswith('Q ') and 'STV' in l]
print('chainer answer lines',len(ans),'non-empty',sum(x is not None for x in ch),'kernel answers',len(k))
ok=sum(1 for a,b in zip(ch,k) if a==b); print('bit-exact (in order)',ok,'/',min(len(ch),len(k)))
for i,(a,b) in enumerate(zip(ch,k)):
    if a!=b: print('DIFF',i,a,b)
PY
sha256sum $O/s1_w4.r1.stdout | cut -c1-16
echo WATCH_DONE
