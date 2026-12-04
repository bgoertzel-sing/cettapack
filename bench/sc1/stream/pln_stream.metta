;; sc-p1 Do 4: partial-stream fallback (plan #8: fallback never re-runs branches already returned).
;; Native answers are emitted one at a time, each after its guard passes. If a guard fails at answer i,
;; answers 1..i-1 are already delivered: the chainer is run, its stream must start with exactly the
;; delivered prefix (ordered-stream contract), and only the chainer's remainder is emitted. A prefix
;; mismatch is refused (pln-stream-refused), never patched over. Emission = one println! per answer.
(= (pln-emit $a) (println! (answer $a)))
(= (pln-prefix? $P $L)
   (if (== $P ()) True
       (if (== $L ()) False
           (if (== (car-atom $P) (car-atom $L)) (pln-prefix? (cdr-atom $P) (cdr-atom $L)) False))))
(= (pln-drop $P $L) (if (== $P ()) $L (pln-drop (cdr-atom $P) (cdr-atom $L))))
(= (pln-emit-all $L) (if (== $L ()) done (let $_ (pln-emit (car-atom $L)) (pln-emit-all (cdr-atom $L)))))
;; walk native answers $N; $D = delivered so far (reversed is avoided: we append with cons at the end via list rebuild)
(= (pln-snoc $D $a) (if (== $D ()) ($a) (cons-atom (car-atom $D) (pln-snoc (cdr-atom $D) $a))))
(= (pln-stream-walk $N $D $steps $kb $stmt)
   (if (== $N ()) (route native (delivered (pln-len $D)))
       (let $a (car-atom $N)
         (if (pln-guard $a)
             (let $_ (pln-emit $a) (pln-stream-walk (cdr-atom $N) (pln-snoc $D $a) $steps $kb $stmt))
             (pln-stream-fallback $D $steps $kb $stmt)))))
(= (pln-stream-fallback $D $steps $kb $stmt)
   (let $C (pln-chainer-answers $steps $kb $stmt)
     (if (pln-prefix? $D $C)
         (let $_ (pln-emit-all (pln-drop $D $C)) (route partial (delivered (pln-len $D)) (total (pln-len $C))))
         (route refused (delivered (pln-len $D)) (total (pln-len $C))))))
(= (pln-stream-query $steps $kb $stmt $N) (pln-stream-walk $N () $steps $kb $stmt))
(= (pln-len $L) (if (== $L ()) 0 (+ 1 (pln-len (cdr-atom $L)))))
;; plain reference: the chainer stream, emitted the same way
(= (pln-plain-query $steps $kb $stmt) (let $C (pln-chainer-answers $steps $kb $stmt) (let $_ (pln-emit-all $C) (route plain (total (pln-len $C))))))
