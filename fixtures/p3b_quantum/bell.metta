;; Fixture 3: the Bell state against the product of its marginals. Bell = CX(a -> b) H(a) |00>; joint probabilities over
;; 00 01 10 11. Its marginals are uniform, so the product of the marginals is uniform: equal under the observation
;; "marginals", different under the joint distribution. Everything over denominator 4.
(= (bellp) (let $ps (collapse (CXab (Ha (1 0 0)))) (prob2 $ps)))
(= (marg-a ($p00 $p01 $p10 $p11)) ((+ $p00 $p01) (+ $p10 $p11)))
(= (marg-b ($p00 $p01 $p10 $p11)) ((+ $p00 $p10) (+ $p01 $p11)))
(= (scale2 ($x $y $z $w)) ((* 2 $x) (* 2 $y) (* 2 $z) (* 2 $w)))
;; joint over 4 from marginals over 2 each: P(x,y) = ma(x) mb(y)
(= (product ($a0 $a1) ($b0 $b1)) ((* $a0 $b0) (* $a0 $b1) (* $a1 $b0) (* $a1 $b1)))
!(let* (($j (bellp)) ($j4 (scale2 $j))) (fx bell bell joint $j4 4))
!(let* (($j (bellp)) ($ma (marg-a $j)) ($mb (marg-b $j))) (fx bell bell marginals $ma $mb 2))
!(let* (($j (bellp)) ($pr (product (marg-a $j) (marg-b $j)))) (fx bell product joint $pr 4))
!(let* (($j (bellp)) ($pr (product (marg-a $j) (marg-b $j))) ($ma (marg-a $pr)) ($mb (marg-b $pr))) (fx bell product marginals $ma $mb 4))
