#include "cpx_term.h"
#include <stdio.h>
#include <string.h>
int cpx_compile(const char *program, const char *cache, const char *tvlib, const char *deny, char *key_out, char *dag_out, char *map_out, double *ms_sig, double *ms_export);
typedef struct { char sig[65], dyn[65], kb[65], exporter[65], kernel[65], tvlib[65], deny[65]; int n_static, n_query; } Sig;
int cpx_signature(const char *text, const char *tvlib, const char *deny, Sig *o);
char *slurp2(const char *p){ FILE *f=fopen(p,"rb"); fseek(f,0,2); long n=ftell(f); rewind(f); static char b[1<<22]; fread(b,1,n,f); b[n]=0; fclose(f); return b; }
int main(int c, char **v){
  if(!strcmp(v[1],"sig")){ Sig s; cpx_signature(slurp2(v[2]),c>3?v[3]:NULL,NULL,&s); printf("%s %s %d %d\n",s.kb,s.dyn,s.n_static,s.n_query); return 0; }
  char key[80], d[4300], m[4300]; double a,b; int st=cpx_compile(v[2],v[3],NULL,NULL,key,d,m,&a,&b);
  printf("%s %s sig_ms=%.2f export_ms=%.2f %s\n",st==0?"HIT":st==1?"MISS":"ERR",key,a,b,d); return st<0; }
