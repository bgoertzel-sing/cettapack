!(import! &self ../petta_chainer)

!(compileadd smokesKb (: friendSmokingRule (Implication (And (Inheritance (Product $x $y) friend) (Inheritance $x (IntSet smokes))) (Inheritance $y (IntSet smokes))) (STV 0.4 0.9)))
!(compileadd smokesKb (: smokesAnna (Inheritance Anna (IntSet smokes)) (STV 1.0 0.9)))
!(compileadd smokesKb (: friendSmokingRule (Implication (And (Inheritance (Product $x $y) friend) (Inheritance $x (IntSet smokes))) (Inheritance $y (IntSet smokes))) (STV 0.4 0.9)))
!(compileadd smokesKb (: smokesAnna (Inheritance Anna (IntSet smokes)) (STV 1.0 0.9)))
