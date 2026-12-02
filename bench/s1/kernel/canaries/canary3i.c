#include <stdio.h>
#include "tvf3.h"
int main(void){ TV one={1.0,1.0}, brv={0.25,0.9}, braven={0.575,0.9473684210526316}, bblack={0.32500000000000007,0.9473684210526316};
 TV ir={0.9,0.9}, bl[2]={{0.8,0.9},{0.0,0.9}}; TV b[2];
 CTV c=IMPLCTV(brv,braven,ir), iv; int ok=INV(brv,braven,c,&iv); TV rv=MP(one,iv.pos,iv.neg);
 printf("ok=%d inv pos %.17g %.17g neg %.17g %.17g\nrv %.17g %.17g (exp 0.391304347826087 0.8008557539288315)\n",ok,iv.pos.s,iv.pos.c,iv.neg.s,iv.neg.c,rv.s,rv.c);
 for(int k=0;k<2;k++){ CTV d=IMPLCTV(brv,bblack,bl[k]); b[k]=MP(rv,d.pos,d.neg); printf("black%d %.17g %.17g (ctv neg %.17g %.17g)\n",k+1,b[k].s,b[k].c,d.neg.s,d.neg.c); }
 TV r=b[0].c>=b[1].c?MERGE(b[0],b[1]):MERGE(b[1],b[0]);
 printf("ANS %.17g %.17g (exp 0.36411477909368595 0.642069567846394)\n",r.s,r.c); return 0; }
