#include <stdio.h>
#include "tvf3.h"
int main(void){ TV one={1.0,1.0}, P={1.0,1.0}, N={0.0,1.0}, EP={0.95,0.9};
 TV ec=MP(one,EP,N); printf("EC %.17g %.17g (exp 0.95 0.899999998460563)\n",ec.s,ec.c);
 TV cat={1.0,0.99}; TV ch[3]={{0.02,0.9},{0.03,0.9},{0.6,0.9}};
 for(int r=2;r<=3;r++){ TV o=OR_ID; for(int j=0;j<r;j++) o=OR(o,AND(cat,ch[j]));
  TV kwd=MP(o,P,N); TV owe1=MP(ORPROJ(ec,o),P,N), owe2=MP(ORPROJ(ec,kwd),P,N);
  printf("r%d orfold %.17g %.17g KWD %.17g %.17g\n   OWE(proj raw) %.17g %.17g | OWE(proj kwd) %.17g %.17g\n",r-1,o.s,o.c,kwd.s,kwd.c,owe1.s,owe1.c,owe2.s,owe2.c); }
 printf("exp r1 KWD 0.0494 0.9010944415002473 OWE 0.9474016410687987 0.8948358186906257\nexp r2 KWD 0.61976 0.9043600864574071 OWE 0.8685041026719965 0.7430346472921185\n"); return 0; }
