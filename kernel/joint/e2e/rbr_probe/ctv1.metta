!(import! &self ../petta_chainer)
!(compileadd cgkb (: r1 (Implication (Young gary p1) (Cold gary p1)) (CTV (STV 1 1) (STV 0 1))))
!(compileadd cgkb (: f1 (Young gary p1) (STV 0.75 1)))
!(query 16 cgkb (: $prf (Cold gary p1) $tv))
