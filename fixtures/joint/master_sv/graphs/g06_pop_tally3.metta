;@query (Or (P a) (P b) (P c))
;@shared population (P $x) from 3 positive, 1 negative training member, used 3x
(: carrierP (Implication (P $x) (AuxP $x)) (CTV (STV 0.5 1) (STV 0.5 1)))
(: t1 (P t1) (STV 1 1))
(: t2 (P t2) (STV 1 1))
(: t3 (P t3) (STV 1 1))
(: t0 (P t0) (STV 0 1))
(: obsRule1 (Implication (Or (P a) (P b) (P c)) (Report1 now)) (CTV (STV 0.6 1) (STV 0.2 1)))
(: report1 (Report1 now) (STV 1 1))
