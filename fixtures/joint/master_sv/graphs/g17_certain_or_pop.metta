;@query (And (P a) (P b))
;@shared population (P $x) used 2x; Or observed with certainty
!(set-base-rate &kb (P $x) (STV 0.35 0.005))
(: carrierP (Implication (P $x) (AuxP $x)) (CTV (STV 0.5 1) (STV 0.5 1)))
(: obsRule1 (Implication (Or (P a) (P b)) (Report1 now)) (CTV (STV 1 1) (STV 0 1)))
(: report1 (Report1 now) (STV 1 1))
