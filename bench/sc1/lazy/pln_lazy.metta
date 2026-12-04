;; sc-p1 Do 3: lazy chainer-KB ingest. Groups are imported in order, each at most once,
;; and only when a query falls back to the chainer.
;; v3: a group file holds (= (pln-deferred G J) (compileadd ...)) for J = 0..N-1; ingest imports the
;; definitions, then calls them in file order. Each group runs at most once.
(= (pln-run-deferred $g $j $n)
   (if (< $j $n)
       (let $_ (collapse (pln-deferred $g $j)) (pln-run-deferred $g (+ $j 1) $n))
       done))
(= (pln-ingest-group $g $pn)
   (if (== (collapse (match &self (pln-ingested $g) t)) ())
       (let $_ (add-atom &self (pln-ingested $g))
         (let ($p $n) $pn (let $i (import! &self $p) (pln-run-deferred $g 0 $n))))
       done))
(= (pln-ingest-upto $i $ps)
   (if (== $ps ()) done
       (let $_ (pln-ingest-group $i (car-atom $ps)) (pln-ingest-upto (+ $i 1) (cdr-atom $ps)))))
(= (pln-query-lazy $steps $kb $stmt $ps)
   (let $n (pln-native-answers $kb $stmt)
     (if (== $n ()) (let $_ (pln-ingest-upto 0 $ps) (route chainer (pln-chainer-answers $steps $kb $stmt))) (route native $n))))
(= (pln-query-lazy-k $steps $nk $kb $stmt $ps)
   (let $n (pln-native-answers-k $nk $stmt)
     (if (== $n ()) (let $_ (pln-ingest-upto 0 $ps) (route chainer (pln-chainer-answers $steps $kb $stmt))) (route native $n))))
;; sc-p1 v3 print-faithful routing (route.metta): load the kernel on first use, answer in place.
(= (pln-ensure-loaded)
   (if (== (collapse (match &self (pln-loaded) t)) ())
       (let $_ (add-atom &self (pln-loaded))
         (let ($d $m) (pln-load-args) (let $r (callPredicate (Predicate (cettapack_pln_load $d $m))) done)))
       done))
(= (pln-native-any $kb $nk $stmt)
   (if (== $nk $kb) (pln-native-answers $kb $stmt) (pln-native-answers-k $nk $stmt)))
(= (pln-qi $steps $kb $nk $pat $stmt $ps)
   (let $_ (pln-ensure-loaded)
     (let $n (pln-native-any $kb $nk $stmt)
       (if (== $n ())
           (let $_2 (pln-ingest-upto 0 $ps) (let $_3 (add-atom &self (pln-fell-back $kb $stmt)) (query $steps $kb $pat)))
           (let $a (superpose $n) (unify $a $pat $pat (empty)))))))
;; capture (cold): run a static compileadd and tag its results; replay (warm) prints the same results.
(= (pln-cap $j $rs) (cap $j $rs))
