#include "cpx_term.h"
#include <stdio.h>
#include <stdlib.h>
int cpx_export(const char *text, Buf *dag, Buf *map, Buf *err);
int main(int c, char **v){ FILE *f=fopen(v[1],"rb"); fseek(f,0,2); long n=ftell(f); rewind(f); char *s=malloc(n+1); if(fread(s,1,n,f)!=(size_t)n) return 3; s[n]=0; fclose(f);
  Buf d={0},m={0},e={0}; int r=cpx_export(s,&d,&m,&e); fwrite(d.p,1,d.n,stdout); FILE *o=fopen(v[2],"wb"); fwrite(m.p,1,m.n,o); fclose(o); if(e.n) fwrite(e.p,1,e.n,stderr);
  free(s); free(d.p); free(m.p); free(e.p); return r<0?1:0; }
