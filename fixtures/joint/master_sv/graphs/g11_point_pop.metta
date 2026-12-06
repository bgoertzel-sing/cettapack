;@query (And (P a) (P b) (Q c))
;@shared population (P $x) at c=1 (a point) used 2x, with an uncertain root
!(set-base-rate &kb (P $x) (STV 0.3 1))
(: carrierP (Implication (P $x) (AuxP $x)) (CTV (STV 0.5 1) (STV 0.5 1)))
(: qc (Q c) (STV 0.6 0.01))
(: obsRule1 (Implication (And (P a) (P b) (Q c)) (Report1 now)) (CTV (STV 0.8 1) (STV 0.1 1)))
(: report1 (Report1 now) (STV 1 1))
