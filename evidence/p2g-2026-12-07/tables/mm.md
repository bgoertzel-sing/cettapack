| case | edit | injected | printed | verification | lookup right after the answer | probation / rounds: replay arm served by | gates | capexp vs plain per round (p2g) | KEEP lines | final |
|---|---|---|---|---|---|---|---|---|---|---|
| ctl_sm | e10 | no | p2f=yes 17929 ms | EQ | NOREPLAY/PENDING | probes HIT,HIT,HIT,HIT,HIT; rounds KEEP,KEEP,KEEP | PASS,PASS,PASS | EQ,EQ,EQ | after probation (cost) | state=chainer verify=EQ |
| mm_er | e0 | stale line for form 9 | p2f=yes 518 ms | DIFF + VERIFY_MISMATCH, dropped | NOREPLAY/PENDING | probes -; rounds KEEP,KEEP,KEEP | PASS,PASS,PASS | DIFF,DIFF,DIFF | none | state=chainer verify=MISMATCH |
| mm_sm | e9 | digit in cap 0 | p2f=yes 243 ms | EQ | NOREPLAY/PENDING | probes HIT,HIT,HIT; rounds HIT,HIT,HIT | PASS,PASS,PASS | EQ,EQ,EQ | none | state=routed verify=EQ |
| nat_er | e1 | no | p2f=yes 1399 ms | DIFF + VERIFY_MISMATCH, dropped | NOREPLAY/PENDING | probes -; rounds KEEP,KEEP,KEEP | PASS,PASS,PASS | DIFF,DIFF,DIFF | none | state=chainer verify=MISMATCH |
