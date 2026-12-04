;; sc-p1 Do 3: lazy chainer-KB ingest. Groups are imported in order, each at most once,
;; and only when a query falls back to the chainer.
(= (pln-ingest-group $g $p)
   (if (== (collapse (match &self (pln-ingested $g) t)) ())
       (let $_ (add-atom &self (pln-ingested $g)) (let $i (import! &self $p) done))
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
