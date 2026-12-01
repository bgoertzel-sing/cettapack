#include <stdio.h>
#include "tvf3.h"
int main(void){ TV a={0.1,1.0e-06}, b={0.9999969000075777,0.22500060062513516}, i1={1.0,0.9};
 CTV c=IMPLCTV(a,b,i1); printf("implctv neg %.17g %.17g (exp 0.9999965555639752 2.5e-07)\n",c.neg.s,c.neg.c);
 CTV iv; CTV in={{1.0,0.9},{0.9999965555639752,2.5e-07}}; int ok=INV(a,b,in,&iv);
 printf("inv ok=%d pos %.17g %.17g (exp 0.10000031000020324 1e-06) neg %.17g %.17g (exp 0.0 1e-06)\n",ok,iv.pos.s,iv.pos.c,iv.neg.s,iv.neg.c);
 TV a2=b, z={0.0,0.0}, i2={0.6,0.9}; CTV c2=IMPLCTV(a2,z,i2); printf("implctv2 neg %.17g %.17g (exp 0.0 0.0)\n",c2.neg.s,c2.neg.c);
 return 0; }
