#include <stdio.h>
#include "tvf3.h"
int main(void){ TV bo={0.82,0.99}, bn={0.82,0.99}, obs={0.82,0.9}; CTV c={{1.0,1.0},{0.0,1.0}}, iv; int ok=INV(bo,bn,c,&iv);
 TV orp=MP(obs,iv.pos,iv.neg); TV uf={0.4,0.8999999997704027}; TV dp=ORPROJ(orp,uf);
 printf("inv ok=%d pos %.17g %.17g neg %.17g %.17g\nor %.17g %.17g (exp 0.82 0.8970590810311)\ndefective %.17g %.17g (exp 0.7 0.7962833508893552)\n",ok,iv.pos.s,iv.pos.c,iv.neg.s,iv.neg.c,orp.s,orp.c,dp.s,dp.c); return 0; }
