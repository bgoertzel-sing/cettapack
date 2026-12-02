#include <stdio.h>
#include "tvf3.h"
static TV fold(int k, const TV *ch, double m, TV prior){ double w=0.0, ms=0.0;
 for(int j=0;j<k;j++){ double mass=(m*1.0)*ch[j].c; w=w+(ch[j].s*mass); ms=ms+mass; }
 TV ev={ w/ms, mn(1.0,ms) }; return MERGE(prior,ev); }
int main(void){ TV prior={1.0/4,0.9};
 TV rav[2]={{0.9,0.9},{0.9,0.9}}, blk[2]={{0.8,0.9},{0.0,0.9}};
 TV r=fold(2,rav,1.0/2,prior), b=fold(2,blk,1.0/2,prior);
 printf("raven %.17g %.17g (exp 0.575 0.9473684210526316)\nblack %.17g %.17g (exp 0.32500000000000007 0.9473684210526316)\n",r.s,r.c,b.s,b.c); return 0; }
