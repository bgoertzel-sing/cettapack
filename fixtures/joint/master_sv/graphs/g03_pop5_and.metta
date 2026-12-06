;@query (And (P a) (P b) (P c) (P d) (P e))
;@shared population (P $x) used 5x
!(set-base-rate &kb (P $x) (STV 0.7 0.0025))
(: carrierP (Implication (P $x) (AuxP $x)) (CTV (STV 0.5 1) (STV 0.5 1)))
(: obsRule1 (Implication (And (P a) (P b) (P c) (P d) (P e)) (Report1 now)) (CTV (STV 0.9 1) (STV 0.3 1)))
(: report1 (Report1 now) (STV 1 1))
