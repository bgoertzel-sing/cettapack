!(import! &self ../petta_chainer)
!(set-specializing-predicate Symmetric)

!(compileadd kb (: symRule (Implication (And (Symmetric $r) (Inheritance (Product $x $y) $r)) (Inheritance (Product $y $x) $r)) (STV 1.0 0.9)))
!(compileadd kb (: f1 (Inheritance (Product a b) friend) (STV 1.0 0.9)))
!(compileadd kb (: symFriend (Symmetric friend) (STV 1.0 1.0)))
!(compileadd kb (: f2 (Inheritance (Product c d) friend) (STV 1.0 0.9)))
