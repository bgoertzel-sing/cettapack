;@query (P a)
;@shared population (P $x) used 2x, once negated
!(set-base-rate &kb (P $x) (STV 0.5 0.005))
(: carrierP (Implication (P $x) (AuxP $x)) (CTV (STV 0.5 1) (STV 0.5 1)))
(: obsRule1 (Implication (And (P a) (Not (P b))) (Report1 now)) (CTV (STV 0.9 1) (STV 0.1 1)))
(: report1 (Report1 now) (STV 1 1))
