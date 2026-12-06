!(import! &self ../petta_chainer)
!(compileadd cgkb (: r (Implication (Cause c1 $t) (Hit c1e1 $t)) (CTV (STV 0.64 1) (STV 0 1))))
!(compileadd cgkb (: f (Hit c1e1 t1) (STV 1 1)))
!(query 16 cgkb (: $prf (Cause c1 t1) $tv))
