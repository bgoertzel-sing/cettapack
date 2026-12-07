| case | edit | injected | printed | verification | lookup right after the answer | probation / rounds: replay arm served by | gates | final |
|---|---|---|---|---|---|---|---|---|
| ctl_sm | e10 | no | p2f=yes 215 ms | EQ | NOREPLAY/PENDING | probes HIT,HIT,HIT; rounds HIT,KEEP | PASS,PASS | state=chainer verify=EQ |
| mm_er | e0 | stale line for form 9 | p2f=yes 207 ms | DIFF + VERIFY_MISMATCH, dropped | NOREPLAY/PENDING | probes -; rounds KEEP,KEEP | PASS,PASS | state=chainer verify=MISMATCH |
| mm_sm | e9 | digit in cap 0 | p2f=yes 215 ms | EQ | NOREPLAY/PENDING | probes HIT,HIT,HIT; rounds HIT,KEEP | PASS,PASS | state=chainer verify=EQ |
| nat_er | e1 | no | p2f=yes 754 ms | DIFF + VERIFY_MISMATCH, dropped | NOREPLAY/PENDING | probes -; rounds KEEP,KEEP | PASS,PASS | state=chainer verify=MISMATCH |
