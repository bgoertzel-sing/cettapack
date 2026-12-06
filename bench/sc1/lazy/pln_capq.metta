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

;; p2c closed-query check (CETTAPACK_P2C_CLOSEDQ, default on with CETTAPACK_P2C): for a query whose statement has no
;; variable, the capture computes the answers pln-qi would print natively (same kernel list, same proof-fact guard, same
;; join and pattern unify as pln_lazy.metta / pln_wrap2.metta; the capture holds the replay's proof facts) and prints
;; (capqc QX NATIVE-ANSWERS CHAINER-ANSWERS) before returning the chainer's answers unchanged. mk_replay.py serves the
;; query natively only if the two printed lists are identical; otherwise the replay calls the chainer for it.
;; Private names (pln-cq-*) so nothing here duplicates a pln_lazy.metta definition.
(= (pln-cq-guard $nk $s $e)
   (let (ans $b $tv) $e
     (if (== (collapse (match &self (pln-proof-k $nk $b $x $y) t)) ())
         (if (== (collapse (match &self (pln-proof-k $nk $s $x2 $y2) t)) ()) False True)
         True)))
(= (pln-cq-okp $nk $s $L)
   (if (== $L ()) 0
       (if (pln-cq-guard $nk $s (car-atom $L)) (+ 1 (pln-cq-okp $nk $s (cdr-atom $L))) 0)))
(= (pln-cq-len $L) (if (== $L ()) 0 (+ 1 (pln-cq-len (cdr-atom $L)))))
(= (pln-cq-join $nk $s $L)
   (let (ans $b (stv $f $c)) (superpose $L)
     (match &self (pln-proof-k $nk $b $atom $prf) (: $prf $atom (STV $f $c)))))
(= (pln-cq-join $nk $s ((ans $b1 (stv $f1 $c1)) (ans $b2 (stv $f2 $c2))))
   (match &self (pln-proof-k $nk $s $atom $prf) (: $prf $atom (CTV (STV $f1 $c1) (STV $f2 $c2)))))
;; printed: (capqc QX N K NATIVE CHAINER), N = kernel entries, K = entries with a proof fact (pln-qi's guard prefix)
(= (pln-capqc $qx $nk $stmt $pat $r)
   (let $_ (pln-capq-load)
     (let* (($s (repr $stmt)) ($Lc (collapse (pln-capq-klist $nk $stmt))) ($L (if (== $Lc ()) () (car-atom $Lc)))
            ($N (pln-cq-len $L)) ($K (pln-cq-okp $nk $s $L))
            ($n (if (or (== $N 0) (< $K $N)) ()
                    (collapse (let $a (superpose (collapse (pln-cq-join $nk $s $L))) (unify $a $pat $pat (empty)))))))
       (let $_2 (println! (capqc $qx $N $K $n $r)) (superpose $r)))))
