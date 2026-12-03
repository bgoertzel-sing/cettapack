# w2 (s0_w2_wmtm): the chainer answer depends on the search budget

Per query: PeTTaChainer answer at query budgets 100 (production file), 500, 1000, 2000 (single-query runs), native kernel3 (S1 exporter, `nat`) and native with the S2 exporter fix R1Q (rule ids in evidence sets + memo reset per query). TVs are s/c, full precision.

## Q0 (Inheritance e_nested c_tower) -- stable b500..b2000
- b100: EMPTY
- b500: 0.9999214372739427/0.014180462091315927
- b1000: 0.9999214372739427/0.014180462091315927
- b2000: 0.9999214372739427/0.014180462091315927
- nat: 0.9999394261392662/0.02878386979254043
- r1q: 0.99995652783906019/0.015075030036874337

## Q1 (Inheritance e_savings c_soil) -- MOVES (b500=b1000, b2000 differs)
- b100: 0.9999705729689781/0.001584014126279703
- b500: 0.9999644563949688/0.018113612463929212
- b1000: 0.9999644563949688/0.018113612463929212
- b2000: 0.9999650533338261/0.018113591858878203
- nat: 0.694111350866898/0.09669412901488197
- r1q: 0.66397455407113093/0.081358688605447232

## Q2 (Inheritance e_item c_noisy) -- MOVES b500->b1000
- b100: EMPTY
- b500: 0.6994984910852855/0.10820214121862343
- b1000: 0.7128241182417058/0.9022095799091633
- nat: 0.6932671410528369/0.8916118661697442
- r1q: 0.71755070440131064/0.8846136562379513

## Q3 (Inheritance e_percent c_noisy) -- MOVES b500->b1000
- b100: EMPTY
- b500: 0.7186794384628205/0.11748934175803967
- b1000: 0.6836036114714438/0.4656190088786899
- nat: 0.693349894946191/0.8917223402843917
- r1q: 0.71755110472530581/0.88471766015471043

## Q4 (Inheritance e_resets c_tower) -- stable b500..b2000
- b100: 0.9999856707680543/0.0016164172995856547
- b500: 0.999960346360921/0.01833050243583653
- b1000: 0.999960346360921/0.01833050243583653
- b2000: 0.999960346360921/0.01833050243583653
- nat: 0.9999588636167935/0.03306261858284442
- r1q: 0.99996034636092102/0.018330502435836529

## Q5 (Inheritance e_turning c_tower) -- b500=b1000, b2000 not run
- b100: 0.9999866804247465/0.003709296822108301
- b500: 0.9999625878763025/0.018113827909713217
- b1000: 0.9999625878763025/0.018113827909713217
- nat: 0.9999314400383921/0.024558662106321176
- r1q: 0.99996258787630254/0.018113827909713217

## Q6 (Inheritance e_with c_fermentation) -- MOVES (b500=b1000, b2000 differs)
- b100: EMPTY
- b500: 0.9999655783997523/0.018065099239352178
- b1000: 0.9999655783997523/0.018065099239352178
- b2000: 0.7547429096324133/0.024192590300417385
- b4000: killed rc=137 after 1278 s, no answer
- b8000: timeout rc=124 at 3000 s, no answer
- nat: 0.9314536762970684/0.04184268116578727
- r1q: 0.9999774008787935/0.025888893960524403

## Q7 (Inheritance e_similar c_tower) -- b500=b1000, b2000 not run
- b100: 0.9999845098272977/0.003017356808345859
- b500: 0.999956491085774/0.01544644138526076
- b1000: 0.999956491085774/0.01544644138526076
- nat: 0.9999233395524243/0.021926223604689724
- r1q: 0.999956491085774/0.015446441385260761

## Q8 (Inheritance e_equatorial c_noisy) -- MOVES b500->b1000
- b100: EMPTY
- b500: 0.825024778434121/0.1962736847475135
- b1000: 0.8119136347716633/0.5322129621557905
- nat: 0.6940316330895686/0.8923738760432373
- r1q: 0.7175533242431521/0.88525652620066375

## Q9 (Inheritance e_kestrels c_tower) -- b500=b1000, b2000 not run
- b100: 0.9999970400943881/0.02064475208676655
- b500: 0.9999916861947339/0.08017380080108573
- b1000: 0.9999916861947339/0.08017380080108573
- nat: 0.9999812484357139/0.08583203892244193
- r1q: 0.99999168619473389/0.080173800801085729

## Q10 (Inheritance e_nested c_carbon) -- MOVES (b500=b1000, b2000 differs)
- b100: EMPTY
- b500: 0.6495098901566216/0.05892914342995729
- b1000: 0.6495098901566216/0.05892914342995729
- b2000: EMPTY
- nat: 0.5279188737392508/0.053418315197377185
- r1q: 0.64950989015662164/0.058929143429957288

## Q11 (Inheritance e_savings c_panel) -- MOVES b500->b1000
- b100: 0.6776926295540597/0.029506284868927018
- b500: 0.6547365720461712/0.02930031148371541
- b1000: 0.6543662945917971/0.029647488953984294
- nat: 0.44997566526576654/0.054478240307235866
- r1q: 0.44997566526576654/0.054478240307235838

## Q12 (Inheritance e_item c_five) -- MOVES b500->b1000
- b100: EMPTY
- b500: 0.6906550647929057/0.046904506961164286
- b1000: 0.6940908451121343/0.046566460249147214
- nat: 0.707502717786581/0.074260215906869
- r1q: 0.70916130385864962/0.073764577890701649

## Q13 (Inheritance e_percent c_telescope) -- MOVES b500->b1000
- b100: EMPTY
- b500: 0.5737454785522109/0.05957416741902566
- b1000: 0.6299428898066711/0.12883793581151648
- nat: 0.44580241908037166/0.20230757606824673
- r1q: 0.99980323900246981/0.0036887623477468924

## Cost and conclusion
- Wall time (vm2, CeTTa CLI, CETTA_PETTA_SEARCH_MACHINE=1): all 14 queries b500 190.9 s; b1000 585.5 s; all 14 at b2000 timed out (900 s). Single query at b2000: Q4 133 s, Q0 141 s, Q10 260 s, Q1 345 s, Q6 497 s. Q6 at b4000 was killed after 1278 s and at b8000 timed out after 3000 s, with no answer from either.
- Stable through b2000: Q0 and Q4 only. Q1, Q6 and Q10 are equal at b500 and b1000 but move at b2000 (Q6 .99997/.0181 -> .7547/.0242 as it reaches 110 inversions and the note*_impl paths; Q10 .64951/.05893 -> empty). Q2, Q3, Q8, Q11, Q12 and Q13 already move between b500 and b1000.
- So "b500 == b1000" is not a settledness criterion. The chainer's w2 answer is a function of the search budget, and no feasible budget gives a fixed point for Q6.
- Native kernel3 computes the full closure (every reachable path, revised or max-conf as in the rule schema). It equals a chainer value only where the chainer has reached the same closure. No tolerance is picked. Routing (corrected, rev1 F6): the shipped wrappers deny only the 2 statements in search_dep.txt (Q1, Q4), so the other 12 w2 queries go native. None of their native values equals production b100. See the shipped budget table below.

## Shipped budget (b100) vs native R1Q, with routing (rev1 F6, corrected 19:40)

Production runs w2 at query budget 100. The committed w2 wrappers (bench/s2/eq/*/gen_*_wrap*.py) read bench/s2/inproc/search_dep.txt, which denies only 2 w2 statements; search_dep_s2.txt (12 w2 statements) exists but is not wired in. Columns: 'shipped route' = search_dep.txt; 'with s2 list' = search_dep_s2.txt.

| Q | shipped route | with s2 list | b100 (production) | native R1Q | R1Q == b100? | R1Q == b1000? |
|---|---|---|---|---|---|---|
| Q0 | native | chainer | EMPTY | 0.99995652783906019/0.015075030036874337 | no (b100 empty) | no |
| Q1 | chainer | chainer | 0.9999705729689781/0.001584014126279703 | 0.66397455407113093/0.081358688605447232 | no | no |
| Q2 | native | chainer | EMPTY | 0.71755070440131064/0.8846136562379513 | no (b100 empty) | no |
| Q3 | native | chainer | EMPTY | 0.71755110472530581/0.88471766015471043 | no (b100 empty) | no |
| Q4 | chainer | chainer | 0.9999856707680543/0.0016164172995856547 | 0.99996034636092102/0.018330502435836529 | no | bit-equal |
| Q5 | native | native | 0.9999866804247465/0.003709296822108301 | 0.99996258787630254/0.018113827909713217 | no | bit-equal |
| Q6 | native | chainer | EMPTY | 0.9999774008787935/0.025888893960524403 | no (b100 empty) | no |
| Q7 | native | native | 0.9999845098272977/0.003017356808345859 | 0.999956491085774/0.015446441385260761 | no | bit-equal |
| Q8 | native | chainer | EMPTY | 0.7175533242431521/0.88525652620066375 | no (b100 empty) | no |
| Q9 | native | native | 0.9999970400943881/0.02064475208676655 | 0.99999168619473389/0.080173800801085729 | no | bit-equal |
| Q10 | native | native | EMPTY | 0.64950989015662164/0.058929143429957288 | no (b100 empty) | bit-equal |
| Q11 | native | chainer | 0.6776926295540597/0.029506284868927018 | 0.44997566526576654/0.054478240307235838 | no | no |
| Q12 | native | chainer | EMPTY | 0.70916130385864962/0.073764577890701649 | no (b100 empty) | no |
| Q13 | native | chainer | EMPTY | 0.99980323900246981/0.0036887623477468924 | no (b100 empty) | no |

Findings:
- No w2 query has a native value equal to production b100.
- As shipped (search_dep.txt), 12 queries are answered natively (Q0, Q2, Q3, Q5, Q6, Q7, Q8, Q9, Q10, Q11, Q12, Q13), so w2 output changes against production on all 12. Most of them are empty at b100, or differ in c.
- With search_dep_s2.txt, native would cover only Q5, Q7, Q9, Q10. These are bit-equal to the chainer at b1000 but still differ from b100.
- Options (decision for the reviewer/andy, not taken here): (a) route all of w2 to the chainer, which keeps output identical; (b) ship w2 at budget >= 1000 with the s2 deny list, so native matches the reference on the native-routed queries. Cost of b1000 for all 14 queries: 585.5 s, against 190.9 s at b500.

## Q0 trace (rev1 F6): native differs from the chainer at every budget

- The chainer's value is the same at b500, b1000 and b2000: 0.9999214372739427/0.014180462091315927. It is bit-equal to dag child 28 (C by ii:inh_promoted), i.e. the inheritance-implication fold of 2 proofs via promoted <- tracking <- under <- mem_nested.
- Native R1Q is 0.99995652783906019/0.015075030036874337. That is dag child 31 (ii:inh_clear via inh_carbon <- node 29), where node 29 = V 'inverted note8_impl'. The kernel takes the max-conf child, which is 31.
- Child 31's subtree is depth ~10 and has 6+ inversions. In the whole b1000 trace the chainer inverts note8_impl only once, and in none of the 14 collapse answers. So the chainer never finishes the path to child 31 inside its search. The native kernel does, because it works on the full closure.
- Cause: search reach (native = full closure), not a combination-rule mismatch. Child 28 is bit-equal, so the rule matches.
- Routing: Q0 is on search_dep_s2.txt but not on search_dep.txt, and search_dep.txt is the list the shipped wrappers read. So Q0 is answered natively as shipped, with child 31's value, while production b100 is EMPTY. With the s2 list wired in, it would go to the chainer.
- Source: notes.txt 2026-12-01 23:47-23:52 (w2cmp), dag/map from tmp/k3 (R1Q exporter).
