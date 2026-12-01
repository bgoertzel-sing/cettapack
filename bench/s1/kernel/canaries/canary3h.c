#include <stdio.h>
#include "tvf3.h"
int main(void){ TV one={1.0,1.0}, f={0.99,0.99}, b0={0.5,1.0e-06}, b={0.5,0.9}, i={0.99,0.99}, LP={0.99,0.99}, LN={0.0,1.0};
 CTV c0=IMPLCTV(b0,b,i), c1=IMPLCTV(b,b,i);
 TV s=MP(one,c0.pos,c0.neg); printf("S0 %.17g %.17g (exp 0.99 0.9899999903938167)\n",s.s,s.c);
 s=MP(AND(f,s),LP,LN); printf("S1 %.17g %.17g (exp 0.9702989999999999 0.9900993367757027)\n",s.s,s.c);
 s=MP(s,c1.pos,c1.neg); printf("S2 %.17g %.17g (exp 0.96089302 0.9894445468413265)\n",s.s,s.c);
 s=MP(s,c1.pos,c1.neg); printf("S3 %.17g %.17g (exp 0.9516751596 0.9886221814612831)\n",s.s,s.c);
 for(int k=0;k<3;k++) s=MP(AND(f,s),LP,LN);
 printf("ANS %.17g %.17g (exp 0.8959832714414285 0.9897979854412593)\n",s.s,s.c); return 0; }
