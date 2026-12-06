/* cpx_term.c: hash-consed terms, parser and printer for the in-process exporter (sc-p1 Do 2b). */
#include "cpx_term.h"
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef struct { int kind, len, off; uint64_t h; } Node;  /* kind 0 sym (off into chars), 1 tup (off into kids) */
static Node *nd; static int nn, ncap;
static char *chars; static size_t nch, chcap;
static T *kids; static size_t nk, kcap;
static int *ht; static size_t hcap;                         /* open addressing, -1 empty */
static void xcheck(void);
static uint64_t hmix(uint64_t h, uint64_t x){ h^=x+0x9e3779b97f4a7c15ULL+(h<<6)+(h>>2); return h*0xff51afd7ed558ccdULL; }
static uint64_t hstr(const char *s, size_t n){ uint64_t h=1469598103934665603ULL; for(size_t i=0;i<n;i++){ h^=(unsigned char)s[i]; h*=1099511628211ULL; } return h; }
void cpx_term_reset(void){ free(nd); free(chars); free(kids); free(ht); nd=0; chars=0; kids=0; ht=0; nn=ncap=0; nch=chcap=nk=kcap=hcap=0; }
static void grow_ht(void){
  size_t nc=hcap?hcap*2:4096; int *h=malloc(nc*sizeof(int)); memset(h,0xff,nc*sizeof(int));
  for(int i=0;i<nn;i++){ size_t j=nd[i].h&(nc-1); while(h[j]>=0) j=(j+1)&(nc-1); h[j]=i; }
  free(ht); ht=h; hcap=nc;
}
static int same(int i, int kind, const void *p, int len){
  if(nd[i].kind!=kind||nd[i].len!=len) return 0;
  return kind==0 ? (!len||memcmp(chars+nd[i].off,p,len)==0) : (!len||memcmp(kids+nd[i].off,p,len*sizeof(T))==0);
}
static T intern(int kind, const void *p, int len, uint64_t h){
  if((size_t)(nn+1)*2>hcap) grow_ht();
  size_t j=h&(hcap-1);
  while(ht[j]>=0){ if(nd[ht[j]].h==h && same(ht[j],kind,p,len)) return ht[j]; j=(j+1)&(hcap-1); }
  if(nn==ncap){ ncap=ncap?ncap*2:4096; nd=realloc(nd,ncap*sizeof(Node)); if(!nd) abort(); xcheck(); }
  Node *x=&nd[nn]; x->kind=kind; x->len=len; x->h=h;
  if(kind==0){ if(nch+len+1>chcap){ chcap=(nch+len+1)*2; chars=realloc(chars,chcap); } x->off=(int)nch; if(len) memcpy(chars+nch,p,len); chars[nch+len]=0; nch+=len+1; }
  else { if(nk+len>kcap){ kcap=(nk+len)*2+16; kids=realloc(kids,kcap*sizeof(T)); } x->off=(int)nk; if(len) memcpy(kids+nk,p,len*sizeof(T)); nk+=len; }
  ht[j]=nn; return nn++;
}
T cpx_sym(const char *s, size_t n){ return intern(0,s,(int)n,hstr(s,n)); }
T cpx_tup(const T *xs, int n){ uint64_t h=0x51ed270b27a3c4f1ULL^(uint64_t)n; for(int i=0;i<n;i++) h=hmix(h,nd[xs[i]].h); return intern(1,xs,n,h); }
int cpx_is_tup(T t){ return nd[t].kind==1; }
int cpx_len(T t){ return nd[t].kind==1?nd[t].len:0; }
T cpx_at(T t, int i){ return kids[nd[t].off+i]; }
const char *cpx_name(T t){ return nd[t].kind==0?chars+nd[t].off:NULL; }
int cpx_isv(T t){ return nd[t].kind==0 && nd[t].len>0 && chars[nd[t].off]=='$'; }
int cpx_hasv(T t){ if(cpx_isv(t)) return 1; if(nd[t].kind==1) for(int i=0;i<nd[t].len;i++) if(cpx_hasv(cpx_at(t,i))) return 1; return 0; }
typedef struct XH { struct XH *p, *n; size_t sz, pad; } XH;   /* 32-byte header keeps 16-byte alignment */
static XH xroot={&xroot,&xroot,0,0};
int cpx_track; size_t cpx_xlimit; void (*cpx_xoom)(void);
static size_t xbytes;   /* live tracked bytes + term store bytes */
static size_t tbytes(void){ return (size_t)ncap*sizeof(Node)+chcap+kcap*sizeof(T)+hcap*sizeof(int); }
static void xcheck(void){ if(cpx_xlimit&&cpx_xoom&&xbytes+tbytes()>cpx_xlimit){ void (*f)(void)=cpx_xoom; cpx_xoom=0; f(); } }
void *cpx_xmalloc(size_t n){
  if(!cpx_track) return malloc(n?n:1);
  XH *h=malloc(sizeof(XH)+n); if(!h) abort(); h->n=xroot.n; h->p=&xroot; xroot.n->p=h; xroot.n=h; h->sz=n; xbytes+=n; xcheck(); return h+1;
}
void *cpx_xrealloc(void *q, size_t n){
  if(!cpx_track) return realloc(q,n?n:1);
  if(!q) return cpx_xmalloc(n);
  XH *h=(XH*)q-1, *pp=h->p, *nn=h->n; size_t o=h->sz; XH *h2=realloc(h,sizeof(XH)+n); if(!h2) abort(); pp->n=h2; nn->p=h2;
  h2->sz=n; xbytes+=n; xbytes-=o; xcheck(); return h2+1;
}
void cpx_xfree(void *q){
  if(!q) return;
  if(!cpx_track){ free(q); return; }
  XH *h=(XH*)q-1; h->p->n=h->n; h->n->p=h->p; xbytes-=h->sz; free(h);
}
void cpx_xrelease(void){ XH *h=xroot.n; while(h!=&xroot){ XH *n=h->n; free(h); h=n; } xroot.n=xroot.p=&xroot; xbytes=0; }
void buf_put(Buf *b, const char *s, size_t n){ if(b->n+n+1>b->cap){ b->cap=(b->n+n+1)*2; b->p=cpx_xrealloc(b->p,b->cap); } memcpy(b->p+b->n,s,n); b->n+=n; b->p[b->n]=0; }
void buf_puts(Buf *b, const char *s){ buf_put(b,s,strlen(s)); }
void buf_free(Buf *b){ cpx_xfree(b->p); b->p=0; b->n=b->cap=0; }
void cpx_S(Buf *b, T t){
  if(nd[t].kind==0){ buf_put(b,chars+nd[t].off,nd[t].len); return; }
  buf_put(b,"(",1); for(int i=0;i<nd[t].len;i++){ if(i) buf_put(b," ",1); cpx_S(b,cpx_at(t,i)); } buf_put(b,")",1);
}
/* tokenizer = export_kb3 tok(): drop ';' to end of line, tokens '(' ')' and runs of non-space non-paren */
static int issp(char c){ return c==' '||c=='\t'||c=='\n'||c=='\r'||c=='\f'||c=='\v'; }
int cpx_parse(const char *s, T **forms){
  size_t L=strlen(s), sp=0, scap=64; T **st=malloc(scap*sizeof(T*)); int *sn=malloc(scap*sizeof(int)), *sc=malloc(scap*sizeof(int));
  st[0]=NULL; sn[0]=0; sc[0]=0;   /* level 0 collects top-level lists only (symbols there are dropped, as `top` filters lists) */
  for(size_t i=0;i<L;){
    char c=s[i];
    if(c==';'){ while(i<L&&s[i]!='\n') i++; continue; }
    if(issp(c)){ i++; continue; }
    if(c=='('){ if(++sp==scap){ scap*=2; st=realloc(st,scap*sizeof(T*)); sn=realloc(sn,scap*sizeof(int)); sc=realloc(sc,scap*sizeof(int)); } st[sp]=NULL; sn[sp]=0; sc[sp]=0; i++; continue; }
    T t;
    if(c==')'){ if(sp==0){ i++; continue; } t=cpx_tup(st[sp],sn[sp]); free(st[sp]); sp--; i++; }
    else { size_t j=i; while(j<L&&!issp(s[j])&&s[j]!='('&&s[j]!=')'&&s[j]!=';') j++; t=cpx_sym(s+i,j-i); i=j; if(sp==0) continue; }
    if(sn[sp]==sc[sp]){ sc[sp]=sc[sp]?sc[sp]*2:8; st[sp]=realloc(st[sp],sc[sp]*sizeof(T)); } st[sp][sn[sp]++]=t;
  }
  while(sp>0){ T t=cpx_tup(st[sp],sn[sp]); free(st[sp]); sp--; if(sn[sp]==sc[sp]){ sc[sp]=sc[sp]?sc[sp]*2:8; st[sp]=realloc(st[sp],sc[sp]*sizeof(T)); } st[sp][sn[sp]++]=t; }
  *forms=st[0]; int n=sn[0]; free(st); free(sn); free(sc); return n;
}
