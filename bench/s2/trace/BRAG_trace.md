# brag (base_rate_acceptance_game_pettachainer): where the chainer's answers come from (trace6)
Runs: out6/brag.stdout (the example as-is, exit 0; 71 fold-commit lines; stdout minus trace lines byte-identical to the S1
untraced chainer r1) and out6/brag_tv.stdout (the example + !(collapse (accept-tv c)) for the 6 contracts, exit 0).
accepted? c = s(accept-tv c) >= break-even-threshold c; accept-tv = query 800 (nondet, one representative per output group of
the live root pids, backward_proof_store L1207).
collapse(accept-tv) gives exactly one STV per contract:
| contract | root STV | threshold | test |
|---|---|---|---|
| Reliable | (0.9413899955587415, 0.0013475398254442729) | 0.4737 | true |
| Cheap | (0.8554970505106633, 0.0011165040006284807) | 0.36 | true |
| HighVolume | (0.9413899955587415, 0.0013475398254442729) | 0.624? (see example) | true |
| Fast | (0.4956647398110692, 0.0009689956668943943) | 0.3043 | true |
| Local | (0.3161960264382091, 0.0011826825479946757) | 0.2857 | true |
| Fragile | (0.0, 0.0002942041538039228) | 0.314? | false |
Root answers are NOT the committed AcceptContract base-rate fold rows (Fast 0.2, Local 0.098); they are the rule chain
AcceptContract <- MP(signal) <- CTVInversion(prior, <X>ProbePaysOff fold). Fast: MP@L276 <- MP@L274 (signal 0.9 0.8) <-
CTVInversion@L271 over (0.2 c0.0123) and FastProbePaysOff fold 0.29387755106459684 c0.01210175351447665 (commit L268, agg 6).

## Which fold value each root answer consumed (brag_tv.stdout)
In every query the root chain's CTVInversion takes the FINAL <X>ProbePaysOff commit of that query; earlier inversions over
no-evidence / (0.9 c0.000999) / partial snapshots are superseded and do not reach the root answer.
| query | inversion line | <X>ProbePaysOff final commit (line) |
|---|---|---|
| Reliable | L47 | 0.743877551036603 c0.012101753516124815 (L44) |
| Cheap | L116 | 0.6153061224858335 c0.01210175351565391 (L113) |
| HighVolume | L185 | 0.743877551036603 c0.012101753516124815 (L182) = Reliable, bit-exact |
| Fast | L271 | 0.29387755106459684 c0.01210175351447665 (L268) |
| Local | L366 | 0.2295918367727533 c0.012101753514241202 (L363) |
| Fragile | L422 | 0.16530612247837756 c0.01210175351400575 (L419) |
Each query folds a different predicate (agg id 6 is reused, not the value), and HighVolume reproduces Reliable bit-exactly
after two intervening queries => no visible cross-query carry-over into the root answers.
PROVISIONAL: brag root answers = chain over the static final fold, i.e. kernel-matchable once accepted? is parsed (step 1).
To confirm: recompute the final ProbePaysOff folds statically (kernel) and compare bit-exactly.

## Static recompute (bit-exact)
ReliableProbePaysOff final fold (0.743877551036603, 0.012101753516124815) = BaseRateAcc fold (wsum+=s*c, csum+=c;
BaseRateTv = (wsum/csum, csum/(csum+800))) over, IN THIS ORDER: direct signal fact (0.9, 0.8), then 9 x MP child
(0.8, 0.8999999997518513) [reliableObs1-9 through signalRule pos], then MP child (0.1, 0.8999999995588468) [reliableObs10, neg].
| order | result | vs chainer |
|---|---|---|
| signal, 9 pos, 1 neg (KB order) | (0.743877551036603, 0.012101753516124815) | EXACT |
| 9 pos, neg, signal | (0.7438775510366028, 0.012101753516124818) | -2.2e-16 |
| neg, 9 pos, signal | (0.7438775510366028, 0.012101753516124818) | -2.2e-16 |
| signal, neg, 9 pos | (0.7438775510366029, 0.012101753516124818) | -1.1e-16 |
| nominal child values (0.8,0.9) | (0.7438775510204079, 0.012101753519387507) | -1.6e-11 |
=> brag is NOT search-dependent in its root answers: the final fold is a static function of the KB, with a fixed child order
(direct fact first, then rule children in KB insertion order). The kernel must use exactly that order (ulp-level effect).
