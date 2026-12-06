;@query (Or (P a) (P b) (P c))
;@shared population (P $x) used 3x
!(set-base-rate &kb (P $x) (STV 0.3 0.01))
(: carrierP (Implication (P $x) (AuxP $x)) (CTV (STV 0.5 1) (STV 0.5 1)))
(: obsRule1 (Implication (Or (P a) (P b) (P c)) (Report1 now)) (CTV (STV 0.7 1) (STV 0.2 1)))
(: report1 (Report1 now) (STV 1 1))
