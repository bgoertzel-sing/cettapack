;@query (Or (P a0) (P a1) (P a2))
;@shared population (U $x) 3x and refined rule branches 3x
;@refine true
!(set-base-rate &kb (U $x) (STV 0.5 0.005))
(: sharedRule (Implication (U $x) (P $x)) (CTV (STV 0.5 0.005) (STV 0.5 0.005)))
(: ut1 (U train1) (STV 1 1))
(: pt1 (P train1) (STV 1 1))
(: ut0 (U train0) (STV 1 1))
(: pt0 (P train0) (STV 0 1))
(: obsRule1 (Implication (Or (P a0) (P a1) (P a2)) (Report1 now)) (CTV (STV 0.8 1) (STV 0.2 1)))
(: report1 (Report1 now) (STV 1 1))
