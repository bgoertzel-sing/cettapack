#include <stdio.h>
#include "tvf3.h"
static TV OR(TV i, TV a){ TV r={ (i.s+a.s)-(i.s*a.s), (i.c<=0.0||a.c<=0.0)?0.0:prod_conf(1.0-i.s,ivar(i.s,i.c),1.0-a.s,ivar(a.s,a.c),(i.s+a.s)-(i.s*a.s)) }; return r; }
int main(void){ TV f1={1.0,0.9}, f0={0.0,0.9}, P={1.0,0.9}, N={0.0,1.0};
 TV m1=MP(AND(f1,f1),P,N), m0=MP(AND(f1,f0),P,N);
 TV hi=m1.c>=m0.c?m1:m0, lo=m1.c>=m0.c?m0:m1, r=MERGE(hi,lo);
 TV ids[3]={{0.0,1.0},{0.0,0.9999},{0.0,0.0}};
 for(int k=0;k<3;k++){ TV o1=OR(ids[k],r), o2=OR(r,ids[k]);
  TV a=MP(o1,P,N), b=MP(o2,P,N);
  printf("id(%g,%g) or1 %.17g %.17g -> old %.17g %.17g | or2 -> old %.17g %.17g\n",ids[k].s,ids[k].c,o1.s,o1.c,a.s,a.c,b.s,b.c); }
 printf("exp old 0.2501166485375841 0.9230240245003262\n"); return 0; }
