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
;; v3.2: always the KB-keyed join (proof facts are pln-proof-k for every file)
(= (pln-native-any $kb $nk $stmt) (pln-native-answers-k $nk $stmt))
;; v3.2 (review 2 finding 2): Do 4 partial-stream rule wired into pln-qi. The kernel's answer list is
;; walked in order; each entry's guard is that a KB-keyed proof fact exists for it (deny-listed statements
;; have none). All guards pass: the native answers, as before. Guard fails at entry 1: full chainer fallback,
;; as before (pln-fell-back). Guard fails at entry K+1 > 1: the K guarded native answers form the prefix;
;; the chainer runs once (after lazy ingest) and its stream must start with that prefix. pln-qi returns
;; its answers as one value, so nothing has left the call yet: the result is the chainer's whole stream,
;; and the prefix check is recorded as (pln-partial KB STMT K N) or (pln-stream-refused KB STMT K N).
;; Before v3.2 such a query silently returned only the guarded subset.
(= (pln-klist $nk $stmt)
   (let* (($s (repr $stmt)) ($k (repr $nk)))
     (let $r (callPredicate (Predicate (cettapack_pln_answers $k $s $L))) $L)))
(= (pln-guard-k $nk $s $e)
   (let (ans $b $tv) $e
     (if (== (collapse (match &self (pln-proof-k $nk $b $x $y) t)) ())
         (if (== (collapse (match &self (pln-proof-k $nk $s $x2 $y2) t)) ()) False True)
         True)))
(= (pln-ok-prefix $nk $s $L)
   (if (== $L ()) 0
       (if (pln-guard-k $nk $s (car-atom $L)) (+ 1 (pln-ok-prefix $nk $s (cdr-atom $L))) 0)))
(= (pln-take $k $L) (if (or (== $k 0) (== $L ())) () (cons-atom (car-atom $L) (pln-take (- $k 1) (cdr-atom $L)))))
(= (pln-list-len $L) (if (== $L ()) 0 (+ 1 (pln-list-len (cdr-atom $L)))))
(= (pln-list-prefix? $P $L)
   (if (== $P ()) True
       (if (== $L ()) False
           (if (== (car-atom $P) (car-atom $L)) (pln-list-prefix? (cdr-atom $P) (cdr-atom $L)) False))))
(= (pln-qi-full-fallback $steps $kb $pat $stmt $ps)
   (let $_2 (pln-ingest-upto 0 $ps) (let $_3 (add-atom &self (pln-fell-back $kb $stmt)) (query $steps $kb $pat))))
(= (pln-qi-partial $steps $kb $nk $pat $stmt $ps $s $L $K $N)
   (let $D (collapse (pln-join-k $nk $s (pln-take $K $L)))
     (let $_2 (pln-ingest-upto 0 $ps)
       (let $C (collapse (query $steps $kb $pat))
         (let $_3 (if (pln-list-prefix? $D $C)
                      (add-atom &self (pln-partial $kb $stmt $K $N))
                      (add-atom &self (pln-stream-refused $kb $stmt $K $N)))
           (superpose $C))))))
(= (pln-qi $steps $kb $nk $pat $stmt $ps)
   (let $_ (pln-ensure-loaded)
     (let* (($s (repr $stmt)) ($Lc (collapse (pln-klist $nk $stmt))) ($L (if (== $Lc ()) () (car-atom $Lc))) ($N (pln-list-len $L)) ($K (pln-ok-prefix $nk $s $L)))
       (if (or (== $N 0) (== $K 0))
           (pln-qi-full-fallback $steps $kb $pat $stmt $ps)
           (if (< $K $N)
               (pln-qi-partial $steps $kb $nk $pat $stmt $ps $s $L $K $N)
               (let $n (collapse (pln-join-k $nk $s $L))
                 (if (== $n ())
                     (pln-qi-full-fallback $steps $kb $pat $stmt $ps)
                     (let $a (superpose $n) (unify $a $pat $pat (empty))))))))))
;; capture (cold): run a static compileadd and tag its results; replay (warm) prints the same results.
(= (pln-cap $j $rs) (cap $j $rs))
;; p2a (iii): open query router rule. gen_lazy.py emits pln-qo for a query whose statement has a variable:
;; no native answer is tried; the deferred compileadds are ingested and the chainer answers, marked (pln-open KB STMT).
(= (pln-qo $steps $kb $pat $stmt $ps)
   (let $_2 (pln-ingest-upto 0 $ps) (let $_3 (add-atom &self (pln-open $kb $stmt)) (query $steps $kb $pat))))
