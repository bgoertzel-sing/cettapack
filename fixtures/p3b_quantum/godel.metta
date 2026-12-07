;; Fixture 4 (Godel's test): U = Z X Z X on one qubit equals -I, the identity up to the global phase -1. The rewrite
;; "drop U" holds for any readout of the qubit; the exact rewrite "U = -I" holds everywhere. Compile the circuit H; U
;; twice, with a measurement (readout probabilities) and without one (amplitudes), then reuse the readout-only rewrite
;; under coherent control: H(c); controlled-U(c -> t); H(c); read c. There the phase kicks back onto the control.
(= (U1 $t) (Z1 (X1 (Z1 (X1 $t)))))
(= (negate1 ($a $q)) ((* -1 $a) $q))
(= (amps1 $ps) (let* (($a0 (amp1 $ps 0)) ($a1 (amp1 $ps 1))) ($a0 $a1)))
;; compile 1, with a measurement: probabilities over 2
!(let* (($e (prob1 (collapse (U1 (H1 (1 0)))))) ($r (prob1 (collapse (H1 (1 0)))))) (fx godel measured exact-vs-readout-rewrite $e $r 2))
;; compile 2, without a measurement: amplitudes over sqrt2; exact rewrite U = -I, and (for contrast) the readout rewrite
!(let* (($e (amps1 (collapse (U1 (H1 (1 0)))))) ($x (amps1 (collapse (negate1 (H1 (1 0)))))) ($r (amps1 (collapse (H1 (1 0)))))) (fx godel unmeasured exact-vs-exact-rewrite-vs-readout-rewrite $e $x $r 1))
;; reuse under coherent control: (c t) = (P Q); controlled-U applies U to t when c = 1
(= (CU ($a $p $q)) (if (== $p 1) (let ($b $r) (U1 ($a $q)) ($b $p $r)) ($a $p $q)))
(= (CI ($a $p $q)) ($a $p $q))
(= (CNEG ($a $p $q)) (if (== $p 1) ((* -1 $a) $p $q) ($a $p $q)))
(= (ctrl-read $ps) (let* (($p (prob2 $ps))) (let ($p00 $p01 $p10 $p11) $p ((+ $p00 $p01) (+ $p10 $p11)))))
!(let* (($e (ctrl-read (collapse (Ha (CU (Ha (1 0 0))))))) ($r (ctrl-read (collapse (Ha (CI (Ha (1 0 0))))))) ($x (ctrl-read (collapse (Ha (CNEG (Ha (1 0 0)))))))) (fx godel controlled exact-vs-readout-rewrite-vs-exact-rewrite $e $r $x 4))
