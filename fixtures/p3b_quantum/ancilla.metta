;; Fixture 2: clean against dirty ancilla. Two qubits (d a) = (P Q): data d, ancilla a. The gate CX(a -> d) (ancilla
;; controls data) is the identity when the ancilla is clean (|0>, prepared by this program); the rewrite "drop it" is
;; derived under that assumption. A dirty ancilla is supplied by the context (here |+>, prepared by the caller).
;; Printed: probabilities over the joint basis 00 01 10 11 (d a), exact and with the rewrite; the denominator is 2^k.
(= (clean0) (1 0 0))
(= (dirty0) (Hb (1 0 0)))
!(let* (($e (collapse (CXba (clean0)))) ($s (collapse (clean0))) ($pe (prob2 $e)) ($ps (prob2 $s))) (fx ancilla clean exact-vs-rewrite $pe $ps 1))
!(let* (($e (collapse (CXba (dirty0)))) ($s (collapse (dirty0))) ($pe (prob2 $e)) ($ps (prob2 $s))) (fx ancilla dirty exact-vs-rewrite $pe $ps 2))
;; control: CX(a -> d) twice is the identity on every state (an involution): valid for the dirty ancilla too
!(let* (($e (collapse (CXba (CXba (dirty0))))) ($s (collapse (dirty0))) ($pe (prob2 $e)) ($ps (prob2 $s))) (fx ancilla dirty-involution exact-vs-rewrite $pe $ps 2))
