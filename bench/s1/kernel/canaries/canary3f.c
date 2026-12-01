#include <stdio.h>
#include "tvf3.h"
int main(void){ TV feeds={1.0,1.0}, fd={0.4,0.9}, pd={0.7,0.9}, P={1.0,1.0}, N={0.0,1.0};
 TV uf=MP(AND(feeds,fd),P,N);
 TV o1=OR(pd,uf), o2=OR(OR(OR_ID,pd),uf), o3=OR(uf,pd);
 printf("uf %.17g %.17g\nor(pd,uf) %.17g %.17g\nor(id,pd,uf) %.17g %.17g\nor(uf,pd) %.17g %.17g\nexp 0.8200000000000001 0.9318166197352297\n",uf.s,uf.c,o1.s,o1.c,o2.s,o2.c,o3.s,o3.c); return 0; }
