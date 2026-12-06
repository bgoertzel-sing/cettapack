#include "cpx_util.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <math.h>
/* p2c: full 64-bit mix (the old (x*K)>>17 ignored the high word of a PMap key (a<<32|b) for tables < 2^15 slots, so
   every key with the same b probed one chain: pmap_get/put were 92% of a w4 export) */
static size_t hi(uint64_t x, size_t cap){ x^=x>>31; x*=0x7fb5d329728ea185ULL; x^=x>>27; x*=0x81dadef4bc2dd44dULL; x^=x>>33; return (size_t)x&(cap-1); }
static void imap_grow(IMap *m){
  size_t nc=m->cap?m->cap*2:64; int *k=cpx_xmalloc(nc*sizeof(int)), *v=cpx_xmalloc(nc*sizeof(int)); memset(k,0xff,nc*sizeof(int));
  for(size_t i=0;i<m->cap;i++) if(m->k[i]>=0){ size_t j=hi(m->k[i],nc); while(k[j]>=0) j=(j+1)&(nc-1); k[j]=m->k[i]; v[j]=m->v[i]; }
  cpx_xfree(m->k); cpx_xfree(m->v); m->k=k; m->v=v; m->cap=nc;
}
int imap_get(const IMap *m, int key, int d){ if(!m->cap) return d; size_t j=hi(key,m->cap); while(m->k[j]>=0){ if(m->k[j]==key) return m->v[j]; j=(j+1)&(m->cap-1); } return d; }
void imap_put(IMap *m, int key, int val){
  if((m->n+1)*2>m->cap) imap_grow(m);
  size_t j=hi(key,m->cap); while(m->k[j]>=0){ if(m->k[j]==key){ m->v[j]=val; return; } j=(j+1)&(m->cap-1); }
  m->k[j]=key; m->v[j]=val; m->n++;
}
void imap_free(IMap *m){ cpx_xfree(m->k); cpx_xfree(m->v); memset(m,0,sizeof *m); }
int oset_has(const OSet *s, int x){ return imap_get(&s->ix,x,-1)>=0; }
int oset_add(OSet *s, int x){ if(oset_has(s,x)) return 0; imap_put(&s->ix,x,s->n); if(s->n==s->cap){ s->cap=s->cap?s->cap*2:16; s->a=cpx_xrealloc(s->a,s->cap*sizeof(int)); } s->a[s->n++]=x; return 1; }
void oset_free(OSet *s){ cpx_xfree(s->a); imap_free(&s->ix); memset(s,0,sizeof *s); }
void ivec_push(IVec *v, int x){ if(v->n==v->cap){ v->cap=v->cap?v->cap*2:8; v->a=cpx_xrealloc(v->a,v->cap*sizeof(int)); } v->a[v->n++]=x; }
static uint64_t pk(int a, int b){ return ((uint64_t)(uint32_t)a<<32)|(uint32_t)b; }
static void pmap_grow(PMap *m){
  size_t nc=m->cap?m->cap*2:64; uint64_t *k=cpx_xmalloc(nc*8); int *v=cpx_xmalloc(nc*sizeof(int)); memset(k,0xff,nc*8);
  for(size_t i=0;i<m->cap;i++) if(m->k[i]!=~0ULL){ size_t j=hi(m->k[i],nc); while(k[j]!=~0ULL) j=(j+1)&(nc-1); k[j]=m->k[i]; v[j]=m->v[i]; }
  cpx_xfree(m->k); cpx_xfree(m->v); m->k=k; m->v=v; m->cap=nc;
}
int pmap_get(const PMap *m, int a, int b, int d){ if(!m->cap) return d; uint64_t key=pk(a,b); size_t j=hi(key,m->cap); while(m->k[j]!=~0ULL){ if(m->k[j]==key) return m->v[j]; j=(j+1)&(m->cap-1); } return d; }
void pmap_put(PMap *m, int a, int b, int val){
  if((m->n+1)*2>m->cap) pmap_grow(m);
  uint64_t key=pk(a,b); size_t j=hi(key,m->cap); while(m->k[j]!=~0ULL){ if(m->k[j]==key){ m->v[j]=val; return; } j=(j+1)&(m->cap-1); }
  m->k[j]=key; m->v[j]=val; m->n++;
}
void pmap_clear(PMap *m){ cpx_xfree(m->k); cpx_xfree(m->v); memset(m,0,sizeof *m); }
/* repr(float): shortest round-trip digits; fixed notation if -4 <= exp10 < 16, else d.ddde[+-]XX */
void py_repr_double(char *out, double x){
  if(isnan(x)){ strcpy(out,"nan"); return; } if(isinf(x)){ strcpy(out,x<0?"-inf":"inf"); return; }
  char buf[64]; int p;
  for(p=1;p<=17;p++){ snprintf(buf,sizeof buf,"%.*e",p-1,x); if(strtod(buf,NULL)==x) break; }
  /* buf = [-]d.ddde[+-]XX */
  char dig[32]; int nd=0, neg=buf[0]=='-'; const char *q=buf+neg;
  for(;*q&&*q!='e';q++) if(*q>='0'&&*q<='9') dig[nd++]=*q;
  int e=atoi(q+1); while(nd>1&&dig[nd-1]=='0') nd--; dig[nd]=0;
  char *o=out; if(neg) *o++='-';
  if(e>=-4&&e<16){
    if(e<0){ *o++='0'; *o++='.'; for(int i=0;i<-e-1;i++) *o++='0'; for(int i=0;i<nd;i++) *o++=dig[i]; }
    else { for(int i=0;i<=e;i++) *o++= i<nd?dig[i]:'0'; *o++='.'; if(nd>e+1) for(int i=e+1;i<nd;i++) *o++=dig[i]; else *o++='0'; }
    *o=0;
  } else {
    *o++=dig[0]; if(nd>1){ *o++='.'; for(int i=1;i<nd;i++) *o++=dig[i]; }
    sprintf(o,"e%c%02d",e<0?'-':'+',e<0?-e:e);
  }
}
