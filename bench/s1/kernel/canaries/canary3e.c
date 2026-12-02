#include <stdio.h>
#include "tvf3.h"
int main(void){ TV f={1.0,0.9}, one={1.0,1.0};
 TV a=AND(AND(f,f),one); TV lift=MP(a,(TV){0.4,0.9},(TV){0.0,1.0});
 TV e=f; TV hi=e.c>=lift.c?e:lift, lo=e.c>=lift.c?lift:e, r=MERGE(hi,lo);
 TV fin=MP(r,(TV){0.6,0.9},(TV){0.0,0.0});
 printf("and %.17g %.17g (exp 1 0.8180941841825868)\nlift %.17g %.17g (exp 0.4 0.8999998799044432)\n",a.s,a.c,lift.s,lift.c);
 printf("rev %.17g %.17g (exp 0.7000001996941009 0.9473683877078889)\nfin %.17g %.17g (exp 0.4200001198164605 0.9335532708383407)\n",r.s,r.c,fin.s,fin.c); return 0; }
