;@query (P c)
;@shared population (P $x) used 3x by an And report and an Or report
!(set-base-rate &kb (P $x) (STV 0.5 0.01))
(: carrierP (Implication (P $x) (AuxP $x)) (CTV (STV 0.5 1) (STV 0.5 1)))
(: obsRule1 (Implication (And (P a) (P b)) (Report1 now)) (CTV (STV 0.8 1) (STV 0.2 1)))
(: report1 (Report1 now) (STV 1 1))
(: obsRule2 (Implication (Or (P b) (P c)) (Report2 now)) (CTV (STV 0.3 1) (STV 0.9 1)))
(: report2 (Report2 now) (STV 1 1))
