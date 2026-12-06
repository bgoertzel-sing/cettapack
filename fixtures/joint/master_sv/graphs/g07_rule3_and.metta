;@query (And (P a0) (P a1) (P a2))
;@shared refined rule branch 1 used 3x
;@refine true
(: sharedRule (Implication (U $x) (P $x)) (CTV (STV 0.5 0.005) (STV 0.5 0.005)))
(: ut1 (U train1) (STV 1 1))
(: pt1 (P train1) (STV 1 1))
(: ut0 (U train0) (STV 1 1))
(: pt0 (P train0) (STV 0 1))
(: u0 (U a0) (STV 1 1))
(: u1 (U a1) (STV 1 1))
(: u2 (U a2) (STV 1 1))
(: obsRule1 (Implication (And (P a0) (P a1) (P a2)) (Report1 now)) (CTV (STV 0.8 1) (STV 0.1 1)))
(: report1 (Report1 now) (STV 1 1))
