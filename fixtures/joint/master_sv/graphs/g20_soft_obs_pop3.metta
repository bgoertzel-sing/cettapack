;@query (Or (A x1) (A x2) (A x3))
;@shared population (A $x) used 3x; soft reports on each B
!(set-base-rate &kb (A $x) (STV 0.4 0.005))
(: linkAB (Implication (A $x) (B $x)) (CTV (STV 0.8 0.01) (STV 0.2 0.01)))
(: b1 (B x1) (STV 0.9 0.5))
(: b2 (B x2) (STV 0.2 0.3))
(: b3 (B x3) (STV 0.7 0.9))
