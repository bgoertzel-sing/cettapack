;; p3b quantum soundness fixtures, shared definitions: integer-amplitude path sums in plain MeTTa (no quantum backend).
;; A path is (AMP Q) for one qubit, (AMP P Q) for two (P = qubit a, Q = qubit b). Nondeterminism enumerates the paths;
;; collapse lists them. H is unnormalized (|0> -> |0> + |1>, |1> -> |0> - |1>): every H adds a factor 1/sqrt2 to the
;; amplitude, so after k H's the probability numerators below are over 2^k.
(= (hb 0) (superpose ((0 1) (1 1))))
(= (hb 1) (superpose ((0 1) (1 -1))))
(= (flip $q) (- 1 $q))
(= (H1 ($a $q)) (let ($n $s) (hb $q) ((* $a $s) $n)))
(= (X1 ($a $q)) ($a (flip $q)))
(= (Z1 ($a $q)) (if (== $q 1) ((* -1 $a) $q) ($a $q)))
(= (Ha ($a $p $q)) (let ($n $s) (hb $p) ((* $a $s) $n $q)))
(= (Hb ($a $p $q)) (let ($n $s) (hb $q) ((* $a $s) $p $n)))
(= (Xa ($a $p $q)) ($a (flip $p) $q))
(= (Xb ($a $p $q)) ($a $p (flip $q)))
(= (Za ($a $p $q)) (if (== $p 1) ((* -1 $a) $p $q) ($a $p $q)))
(= (Zb ($a $p $q)) (if (== $q 1) ((* -1 $a) $p $q) ($a $p $q)))
(= (CXab ($a $p $q)) (if (== $p 1) ($a $p (flip $q)) ($a $p $q)))
(= (CXba ($a $p $q)) (if (== $q 1) ($a (flip $p) $q) ($a $p $q)))
;; the coherent (signed) sum of the paths that end in one basis state, and the probability numerators
(= (amp1 $ps $x) (foldl-atom $ps 0 $acc $t (let ($a $q) $t (if (== $q $x) (+ $acc $a) $acc))))
(= (amp2 $ps $x $y) (foldl-atom $ps 0 $acc $t (let ($a $p $q) $t (if (and (== $p $x) (== $q $y)) (+ $acc $a) $acc))))
(= (prob1 $ps) (let* (($a0 (amp1 $ps 0)) ($a1 (amp1 $ps 1)) ($p0 (* $a0 $a0)) ($p1 (* $a1 $a1))) ($p0 $p1)))
(= (prob2 $ps) (let* (($a (amp2 $ps 0 0)) ($b (amp2 $ps 0 1)) ($c (amp2 $ps 1 0)) ($d (amp2 $ps 1 1))
                      ($pa (* $a $a)) ($pb (* $b $b)) ($pc (* $c $c)) ($pd (* $d $d))) ($pa $pb $pc $pd)))
