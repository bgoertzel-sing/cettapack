; jsg-integrate e2e: the routed program's library (route_prog.py). The joint tier runs in process
; (jsg_route.pl -> jsg_tier.py through SWI janus); each answer prints with its route tag.
(= (jsg-rules $s)      (let $_ (callPredicate (Predicate (jsg_rules $s $n))) $n))
(= (jsg-tell $s)       (let $_ (callPredicate (Predicate (jsg_tell $s $n))) $n))
(= (jsg-observe $c $s) (let $_ (callPredicate (Predicate (jsg_observe $c $s $n))) $n))
(= (jsg-stats)         (let $_ (callPredicate (Predicate (jsg_stats $s))) (tier-stats $s)))

; one round: the tier answers every key; a declined key goes to the chainer
(= (jsg-round $case $keys $budget)
   (let $_ (callPredicate (Predicate (jsg_ask $case $keys $r)))
        (collapse (jsg-answer (superpose $r) $budget))))
(= (jsg-answer (answer $k $route $p) $b) (answer $k $route $p))
(= (jsg-answer (answer $k $route $p $lo $hi) $b) (answer $k $route $p $lo $hi))   ; bounded: point + sound interval
(= (jsg-answer (decline $k $why) $b) (jsg-fallback $k $why $b))

; DECLINE fallback: compile the deferred statements filed so far, then ask the chainer
(= (jsg-flush)
   (collapse (match &self (jsg-pending $i $s)
      (if (== (collapse (match &self (jsg-compiled $i) x)) ())
          (let $_ (compileadd cgkb $s) (add-atom &self (jsg-compiled $i)))
          done))))
(= (jsg-fallback $k $why $b)
   (let $_ (jsg-flush) (answer $k chainer $why (collapse (query $b cgkb (: $prf $k $tv))))))
