;; p2c open-query gate, capture side (inserted by gen_lazy.py into PREFIX.capture.metta when the file has open queries).
;; The kernel is the production in-process one (cettapack_pln_load / cettapack_pln_answers, patch 0013) on the same
;; DAG and map as the replay. pln-capq prints (capq QX KERNEL-LIST CHAINER-ANSWERS) and returns the chainer's answers
;; unchanged and in order, so the capture's other output is the plain program's.
(= (pln-capq-load)
   (if (== (collapse (match &self (pln-capq-loaded) t)) ())
       (let $_ (add-atom &self (pln-capq-loaded))
         (let $r (callPredicate (Predicate (cettapack_pln_load "@DAG@" "@MAP@"))) done))
       done))
(= (pln-capq-klist $nk $stmt)
   (let* (($s (repr $stmt)) ($k (repr $nk)))
     (let $r (callPredicate (Predicate (cettapack_pln_answers $k $s $L))) $L)))
(= (pln-capq $qx $nk $stmt $r)
   (let $_ (pln-capq-load)
     (let $Lc (collapse (pln-capq-klist $nk $stmt))
       (let $_2 (println! (capq $qx $Lc $r)) (superpose $r)))))
