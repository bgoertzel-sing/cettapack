#include <stdio.h>
#include "tvf3.h"
int main(void){ TV f1={1.0,0.9}, f0={0.0,0.9}, P={1.0,0.9}, N={0.0,1.0};
 TV a1=AND(f1,f1), a0=AND(f1,f0), m1=MP(a1,P,N), m0=MP(a0,P,N);
 TV hi=m1.c>=m0.c?m1:m0, lo=m1.c>=m0.c?m0:m1, r=MERGE(hi,lo);
 printf("and11 %.17g %.17g (exp 1.0 0.8181611546663349)\nand10 %.17g %.17g (exp 0.0 0.8999999999875)\n",a1.s,a1.c,a0.s,a0.c);
 printf("mp1 %.17g %.17g\nmp0 %.17g %.17g\nrev %.17g %.17g (exp 0.2501166485375841 0.9230240565975534)\n",m1.s,m1.c,m0.s,m0.c,r.s,r.c); return 0; }
