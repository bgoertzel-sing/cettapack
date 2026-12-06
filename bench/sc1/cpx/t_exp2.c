/* t_exp2 (sc-p1 Do 2b; p2c copy from bench/sc1/cx, frees its buffers for LSan): repeated in-process export: run each
   file twice in one process (plus a different file between), compare with the first output */
#include "cpx_term.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int cpx_export(const char *text, Buf *dag, Buf *map, Buf *err);
static char *rd(const char *p){ FILE *f=fopen(p,"rb"); fseek(f,0,2); long n=ftell(f); rewind(f); char *s=malloc(n+1); if(fread(s,1,n,f)!=(size_t)n) n=0; s[n]=0; fclose(f); return s; }
static void fr(Buf *a, Buf *b, Buf *c){ free(a->p); free(b->p); free(c->p); }
int main(int c, char **v){ int bad=0;
  for(int i=1;i<c;i++){ char *s=rd(v[i]); Buf d1={0},m1={0},e1={0}; cpx_export(s,&d1,&m1,&e1);
    char *o=rd(v[i%(c-1)+1]); Buf x={0},y={0},z={0}; cpx_export(o,&x,&y,&z);
    Buf d2={0},m2={0},e2={0}; cpx_export(s,&d2,&m2,&e2);
    int eq=d1.n==d2.n&&!memcmp(d1.p,d2.p,d1.n)&&m1.n==m2.n&&!memcmp(m1.p,m2.p,m1.n)&&e1.n==e2.n&&(!e1.n||!memcmp(e1.p,e2.p,e1.n));
    printf("%s %s\n",eq?"REPEAT_EQ":"REPEAT_DIFF",v[i]); fflush(stdout); bad|=!eq;
    fr(&d1,&m1,&e1); fr(&x,&y,&z); fr(&d2,&m2,&e2); free(s); free(o); }
  return bad; }
