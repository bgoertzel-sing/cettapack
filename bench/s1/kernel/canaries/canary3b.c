#include <stdio.h>
#include "tvf3.h"
int main(void){ TV f1={1.0,0.9}, f0={0.0,0.9}, P={1.0,0.9}, N={0.0,1.0};
 TV m1=MP(AND(f1,f1),P,N), m0=MP(AND(f1,f0),P,N);
 TV hi=m1.c>=m0.c?m1:m0, lo=m1.c>=m0.c?m0:m1, r=MERGE(hi,lo), old=MP(r,P,N);
 printf("old %.17g %.17g (exp 0.2501166485375841 0.9230240245003262)\n",old.s,old.c); return 0; }
