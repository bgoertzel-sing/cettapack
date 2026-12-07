;; Fixture 1: two Hadamards on |0>, coherent against a measurement between them (quantum paper Table 4: probability
;; numerators (4,0) against (2,2), denominator 4). Printed: the raw weighted configurations a merge pass combines, and the
;; reference probabilities computed here by the coherent (signed) sum.
!(let $ps (collapse (H1 (H1 (1 0)))) (fx hadamard2 coherent paths $ps))
!(let* (($ps (collapse (H1 (H1 (1 0))))) ($p (prob1 $ps))) (fx hadamard2 coherent prob $p 4))
;; measured: H, then a measurement (outcome m with weight |amp_m|^2, over 2), then H from the basis state m.
;; A configuration is (m x w): measurement record m, final state x, probability numerator w over 4.
(= (mweight $m) (let* (($pre (collapse (H1 (1 0)))) ($a (amp1 $pre $m))) (* $a $a)))
(= (mconf $m $x) (let* (($w (mweight $m)) ($post (collapse (H1 (1 $m)))) ($a (amp1 $post $x)) ($v (* $w (* $a $a)))) ($m $x $v)))
(= (mpx $cs $x) (foldl-atom $cs 0 $acc $c (let ($m $y $w) $c (if (== $y $x) (+ $acc $w) $acc))))
!(let $cs (collapse (mconf (superpose (0 1)) (superpose (0 1)))) (fx hadamard2 measured configs $cs))
!(let* (($cs (collapse (mconf (superpose (0 1)) (superpose (0 1))))) ($p0 (mpx $cs 0)) ($p1 (mpx $cs 1))) (fx hadamard2 measured prob ($p0 $p1) 4))
