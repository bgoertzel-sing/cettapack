/* cpx_exp.c: C port of bench/s1/kernel/export_kb3.py (sc-p1 Do 2b, in-process export).
   Output (dag text, map text, UNSUPPORTED lines) must be byte-identical to the Python exporter. */
#include "cpx_term.h"
#include "cpx_util.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
enum { K_ONE, K_AND, K_OR, K_EX, K_KEX, K_ERES };
typedef struct { T nm; int kind; T ant; T *parts; int np; T head; int has_ctv; double P[2], N[2]; int has_stv; double sv[2]; T xvars, xbody; } Rule;
typedef struct { T key; T nm; double s, c; } Fact;
typedef struct { T pat; double s, c; } BR;
/* derivation: kind DK_*, r = rule (or NULL), ri = int payload (proj index), mii fact; gb = list of terms; ga = term or -1 */
enum { DK_MP, DK_INV, DK_EX, DK_KEX, DK_ERES, DK_PROJ, DK_MII };
typedef struct { int kind; Rule *r; int ri; Fact mf; IVec gb; T ga; } Der;
typedef struct { Der *d; int n, cap; } DerList;
typedef struct {
  T name; Fact *f; int nf, cf; IMap fix;            /* facts: insertion-ordered dict term -> Fact */
  Rule **r; int nr, cr; BR *br; int nbr;
  double pc; int has_pc; int base; T subj;          /* base kb index (-1 = self), subj (-1 = none) */
  IMap dix; DerList *dl; int ndl, cdl; IVec dkeys;  /* der: term -> DerList (insertion-ordered keys) */
  OSet at; IMap lift; int grounded;
} KBs;
static KBs *KB; static int nkb, ckb; static IMap kbix;  /* name symbol -> index */
static int kb_new(T name){
  int i=imap_get(&kbix,name,-1); if(i>=0) return i;
  if(nkb==ckb){ ckb=ckb?ckb*2:16; KB=realloc(KB,ckb*sizeof(KBs)); }
  memset(&KB[nkb],0,sizeof(KBs)); KB[nkb].name=name; KB[nkb].base=-1; KB[nkb].subj=-1; imap_put(&kbix,name,nkb); return nkb++;
}
static void fact_set(KBs *k, T key, T nm, double s, double c){
  int i=imap_get(&k->fix,key,-1);
  if(i<0){ if(k->nf==k->cf){ k->cf=k->cf?k->cf*2:16; k->f=realloc(k->f,k->cf*sizeof(Fact)); } i=k->nf++; imap_put(&k->fix,key,i); }
  k->f[i].key=key; k->f[i].nm=nm; k->f[i].s=s; k->f[i].c=c;
}
static Fact *fact_get(KBs *k, T key){ int i=imap_get(&k->fix,key,-1); return i<0?NULL:&k->f[i]; }
static void rule_push(KBs *k, Rule *r){ if(k->nr==k->cr){ k->cr=k->cr?k->cr*2:8; k->r=realloc(k->r,k->cr*sizeof(Rule*)); } k->r[k->nr++]=r; }
static void br_push(KBs *k, T p, double s, double c){ k->br=realloc(k->br,(k->nbr+1)*sizeof(BR)); k->br[k->nbr].pat=p; k->br[k->nbr].s=s; k->br[k->nbr].c=c; k->nbr++; }
static void kb_copy_facts(KBs *dst, KBs *src){ for(int i=0;i<src->nf;i++) fact_set(dst,src->f[i].key,src->f[i].nm,src->f[i].s,src->f[i].c); }
static DerList *der_get(KBs *k, T a){ int i=imap_get(&k->dix,a,-1); return i<0?NULL:&k->dl[i]; }
static DerList *der_at(KBs *k, T a){
  int i=imap_get(&k->dix,a,-1); if(i>=0) return &k->dl[i];
  if(k->ndl==k->cdl){ k->cdl=k->cdl?k->cdl*2:16; k->dl=realloc(k->dl,k->cdl*sizeof(DerList)); }
  i=k->ndl++; memset(&k->dl[i],0,sizeof(DerList)); imap_put(&k->dix,a,i); ivec_push(&k->dkeys,a); return &k->dl[i];
}
static Der *der_push(DerList *L){ if(L->n==L->cap){ L->cap=L->cap?L->cap*2:4; L->d=realloc(L->d,L->cap*sizeof(Der)); } Der *d=&L->d[L->n++]; memset(d,0,sizeof *d); d->ga=-1; return d; }
/* tests */
typedef struct { int kb; T kbname; T pat; char *exp; } Test;
static Test *tests; static int ntests, ctests;
/* UNSUPPORTED lines: kept as a set of strings, emitted sorted */
static char **uns; static int nuns, cuns;
static void unsup(const char *s){ for(int i=0;i<nuns;i++) if(!strcmp(uns[i],s)) return; if(nuns==cuns){ cuns=cuns?cuns*2:8; uns=realloc(uns,cuns*sizeof(char*)); } uns[nuns++]=strdup(s); }
/* symbols used */
static T s_compileadd, s_colon, s_impl, s_and, s_or, s_exists, s_kex, s_eres, s_stv, s_ctv, s_inh, s_ecl, s_eslot, s_sbr, s_spc, s_query, s_collapse, s_test, s_member, s_not, s_dx, s_hyp;
static T SY(const char *s){ return cpx_sym(s,strlen(s)); }
static void syms(void){
  s_compileadd=SY("compileadd"); s_colon=SY(":"); s_impl=SY("Implication"); s_and=SY("And"); s_or=SY("Or"); s_exists=SY("Exists");
  s_kex=SY("KnownExistential"); s_eres=SY("ExistentialResidual"); s_stv=SY("STV"); s_ctv=SY("CTV"); s_inh=SY("Inheritance");
  s_ecl=SY("ExistentialClaim"); s_eslot=SY("exists-slot"); s_sbr=SY("set-base-rate"); s_spc=SY("set-concept-prior-confidence");
  s_query=SY("query"); s_collapse=SY("collapse"); s_test=SY("test"); s_member=SY("Member"); s_not=SY("Not"); s_dx=SY("$x"); s_hyp=SY("HYP*");
}
static double fl(T t){ return strtod(cpx_name(t),NULL); }   /* Python float(str) for plain decimal tokens */
static T head0(T t){ return cpx_is_tup(t)&&cpx_len(t)>0 ? cpx_at(t,0) : -1; }
/* ---- sub / match ---- */
typedef struct { T v[16]; T x[16]; int n; } Bind;   /* small binding list (rules bind few vars) */
static T bget(const Bind *b, T v){ for(int i=0;i<b->n;i++) if(b->v[i]==v) return b->x[i]; return -1; }
static T sub(T x, const Bind *b){
  if(cpx_isv(x)){ T y=bget(b,x); return y<0?x:y; }
  if(!cpx_is_tup(x)) return x;
  int n=cpx_len(x); T tmp[64]; T *ys=n<=64?tmp:malloc(n*sizeof(T)); int ch=0;
  for(int i=0;i<n;i++){ ys[i]=sub(cpx_at(x,i),b); ch|=ys[i]!=cpx_at(x,i); }
  T r=ch?cpx_tup(ys,n):x; if(ys!=tmp) free(ys); return r;
}
static int match(T p, T g, Bind *b){      /* returns 1 and extends b, or 0 (b may be partially extended: caller copies) */
  if(cpx_isv(p)){ T y=bget(b,p); if(y>=0) return y==g; if(b->n==16) abort(); b->v[b->n]=p; b->x[b->n]=g; b->n++; return 1; }
  if(cpx_is_tup(p)){
    if(!cpx_is_tup(g)||cpx_len(p)!=cpx_len(g)) return 0;
    for(int i=0;i<cpx_len(p);i++) if(!match(cpx_at(p,i),cpx_at(g,i),b)) return 0;
    return 1;
  }
  return p==g;
}
/* ---- program -> KBs, tests ---- */
static void S2(Buf *b, T t){ b->n=0; if(b->p) b->p[0]=0; cpx_S(b,t); if(!b->p) buf_puts(b,""); }
static void stv2(T tv, double *o){ o[0]=fl(cpx_at(tv,1)); o[1]=fl(cpx_at(tv,2)); }
static void test_push(int kb, T kbname, T pat, const char *exp){
  if(ntests==ctests){ ctests=ctests?ctests*2:16; tests=realloc(tests,ctests*sizeof(Test)); }
  tests[ntests].kb=kb; tests[ntests].kbname=kbname; tests[ntests].pat=pat; tests[ntests].exp=strdup(exp); ntests++;
}
static int isclass(char c){ return (c>='0'&&c<='9')||c=='.'||c=='e'||c=='-'; }
static void stv_findall(const char *s, Buf *o){   /* repr(re.findall(r'STV ([0-9.e-]+) ([0-9.e-]+)', s)) */
  buf_puts(o,"["); int first=1; size_t L=strlen(s);
  for(size_t i=0;i+4<=L;){
    if(strncmp(s+i,"STV ",4)){ i++; continue; }
    size_t a=i+4, j=a; while(j<L&&isclass(s[j])) j++;
    if(j==a||j>=L||s[j]!=' '){ i++; continue; }
    size_t c=j+1, k=c; while(k<L&&isclass(s[k])) k++;
    if(k==c){ i++; continue; }
    if(!first) buf_puts(o,", "); first=0;
    buf_puts(o,"('"); buf_put(o,s+a,j-a); buf_puts(o,"', '"); buf_put(o,s+c,k-c); buf_puts(o,"')"); i=k;
  }
  buf_puts(o,"]");
}
/* Python repr() of a parsed term (str or nested tuple of str), for KB names that are tuples (context KBs). */
static void py_repr_term(Buf *b, T t){
  if(!cpx_is_tup(t)){ const char *s=cpx_name(t); char q=(strchr(s,'\'')&&!strchr(s,'"'))?'"':'\''; buf_put(b,&q,1);
    for(;*s;s++){ if(*s=='\\'||*s==q) buf_put(b,"\\",1); buf_put(b,s,1); } buf_put(b,&q,1); return; }
  int n=cpx_len(t); buf_puts(b,"("); for(int i=0;i<n;i++){ if(i) buf_puts(b,", "); py_repr_term(b,cpx_at(t,i)); } if(n==1) buf_puts(b,","); buf_puts(b,")"); }
static const char *kbstr(T t, Buf *b){ if(!cpx_is_tup(t)) return cpx_name(t); b->n=0; py_repr_term(b,t); buf_put(b,"",1); return b->p; }
/* p2a step 0: every query form (bare, collapse, test) sees the KB at its own position: a KB "<kb>@q<i>" with a copy
   of the facts, rules, base rates and prior confidence. mk=0 (collapse/test): an unknown KB stays unknown (-1 ->
   UNSUPPORTED query-kb), as before step 0. Mirrors export_kb3.py snap(). */
static int snap(T kbname, int mk, T *keyp){
  if(!mk && imap_get(&kbix,kbname,-1)<0){ *keyp=kbname; return -1; }
  int k0=kb_new(kbname); char key[512]; Buf kb_={0}; snprintf(key,sizeof key,"%s@q%d",kbstr(kbname,&kb_),ntests); buf_free(&kb_);
  int ks=kb_new(SY(key)); KBs *d=&KB[ks], *s=&KB[k0];
  kb_copy_facts(d,s); for(int i=0;i<s->nr;i++) rule_push(d,s->r[i]); for(int i=0;i<s->nbr;i++) br_push(d,s->br[i].pat,s->br[i].s,s->br[i].c);
  d->pc=s->has_pc?s->pc:1e-06; d->has_pc=1; *keyp=SY(key); return ks;
}
static void load_program(T *top, int ntop){
  Buf b={0}, e={0};
  for(int fi=0;fi<ntop;fi++){
    T f=top[fi]; int n=cpx_len(f); if(n==0) continue; T f0=cpx_at(f,0);
    if(f0==s_compileadd && n==3 && cpx_is_tup(cpx_at(f,2)) && head0(cpx_at(f,2))==s_colon){
      int ki=kb_new(cpx_at(f,1)); T c=cpx_at(f,2); T nm=cpx_at(c,1), body=cpx_at(c,2), tv=cpx_at(c,3);
      if(cpx_is_tup(nm)){ S2(&b,nm); nm=SY(b.p); }
      if(cpx_is_tup(body) && head0(body)==s_impl){
        Rule *r=calloc(1,sizeof(Rule)); T ant=cpx_at(body,1); r->nm=nm; r->ant=ant; r->xvars=r->xbody=-1;
        if(head0(tv)==s_ctv){ r->has_ctv=1; stv2(cpx_at(tv,1),r->P); stv2(cpx_at(tv,2),r->N); }
        if(head0(tv)==s_stv){ r->has_stv=1; stv2(tv,r->sv); }
        T a0=head0(ant); int kind=a0==s_and?K_AND:a0==s_or?K_OR:a0==s_exists?K_EX:a0==s_kex?K_KEX:a0==s_eres?K_ERES:K_ONE; r->kind=kind;
        if(kind==K_KEX||kind==K_ERES){ T a2=cpx_at(ant,2); r->xvars=cpx_at(ant,1); r->xbody=a2;
          if(head0(a2)==s_and){ r->np=cpx_len(a2)-1; r->parts=malloc((r->np+1)*sizeof(T)); for(int i=0;i<r->np;i++) r->parts[i]=cpx_at(a2,i+1); }
          else { r->np=1; r->parts=malloc(sizeof(T)); r->parts[0]=a2; } }
        else if(kind==K_AND||kind==K_OR){ r->np=cpx_len(ant)-1; r->parts=malloc((r->np+1)*sizeof(T)); for(int i=0;i<r->np;i++) r->parts[i]=cpx_at(ant,i+1); }
        else { r->np=1; r->parts=malloc(sizeof(T)); r->parts[0]= kind==K_EX?cpx_at(ant,2):ant; }
        T h=cpx_at(body,2);
        if(head0(h)==s_exists){ Bind bb={0}; T vs=cpx_at(h,1); char num[16];
          for(int i=0;i<cpx_len(vs);i++){ snprintf(num,sizeof num,"%d",i); T sl[2]={s_eslot,SY(num)}; bb.v[bb.n]=cpx_at(vs,i); bb.x[bb.n]=cpx_tup(sl,2); bb.n++; }
          T hh[2]={s_ecl,sub(cpx_at(h,2),&bb)}; h=cpx_tup(hh,2); }
        r->head=h; rule_push(&KB[ki],r);
      } else if(head0(tv)==s_stv && !cpx_hasv(body)){ double v[2]; stv2(tv,v); fact_set(&KB[ki],body,nm,v[0],v[1]); }
      else { S2(&b,body); char t[100]; snprintf(t,sizeof t,"compileadd-shape %.60s",b.p); unsup(t); }
    } else if(f0==s_sbr){ int ki=kb_new(cpx_at(f,1)); double v[2]; stv2(cpx_at(f,3),v); br_push(&KB[ki],cpx_at(f,2),v[0],v[1]); }
    else if(f0==s_spc){ int ki=kb_new(cpx_at(f,1)); KB[ki].pc=fl(cpx_at(f,2)); KB[ki].has_pc=1; }
    else if(f0==s_query && n==4 && cpx_is_tup(cpx_at(f,3)) && head0(cpx_at(f,3))==s_colon){
      T key; int ks=snap(cpx_at(f,2),1,&key); test_push(ks,key,cpx_at(cpx_at(f,3),2),"['from-r1-stdout']");
    } else if(f0==s_collapse && n==2 && head0(cpx_at(f,1))==s_query && cpx_len(cpx_at(f,1))==4 && head0(cpx_at(cpx_at(f,1),3))==s_colon){
      T q=cpx_at(f,1), key; int ks=snap(cpx_at(q,2),0,&key); test_push(ks,key,cpx_at(cpx_at(q,3),2),"[]");
    } else if(f0==s_test && n>1 && cpx_is_tup(cpx_at(f,1)) && (head0(cpx_at(f,1))==s_query || (head0(cpx_at(f,1))==s_collapse && head0(cpx_at(cpx_at(f,1),1))==s_query))){
      T q=head0(cpx_at(f,1))==s_query?cpx_at(f,1):cpx_at(cpx_at(f,1),1); S2(&b,cpx_at(f,2)); e.n=0; stv_findall(b.p,&e);
      T key; int ks=snap(cpx_at(q,2),0,&key); test_push(ks,key,cpx_at(cpx_at(q,3),2),e.p);
    }
  }
  buf_free(&b); buf_free(&e);
}
/* ---- base rates ---- */
typedef struct { int ok; double s, c; } TV2;
static double c2n(double c){ return (c*800)/(1-(c<0.9999?c:0.9999)); }
static TV2 pymerge(TV2 a, TV2 b){ double n1=c2n(a.c), n2=c2n(b.c), c=n1+n2; TV2 r={1,((a.s*n1)+(b.s*n2))/c, c/(c+800)}; return r; }
static PMap fbmemo; static TV2 *fbv; static int nfbv, cfbv;
static TV2 fold_br_(int bk, T t){
  TV2 none={0,0,0};
  if(!(cpx_is_tup(t)&&cpx_len(t)==3&&cpx_at(t,0)==s_inh)) return none;
  KBs *k=&KB[bk]; OSet subj={0}, con={0};
  for(int i=0;i<k->nf;i++){ T a=k->f[i].key; if(cpx_is_tup(a)&&cpx_len(a)==3&&cpx_at(a,0)==s_inh) oset_add(&subj,cpx_at(a,1)); }
  for(int i=0;i<k->nf;i++){ T a=k->f[i].key; if(cpx_is_tup(a)&&cpx_len(a)==3&&cpx_at(a,0)==s_inh){ oset_add(&con,cpx_at(a,1)); oset_add(&con,cpx_at(a,2)); } }
  for(int i=0;i<k->nf;i++){ T a=k->f[i].key; if(cpx_is_tup(a)&&cpx_len(a)==3&&cpx_at(a,0)==s_member) oset_add(&con,cpx_at(a,2)); }
  TV2 r=none;
  if(oset_has(&con,cpx_at(t,2))){
    TV2 prior={1,1.0/con.n, k->has_pc?k->pc:1e-06}; double m=1.0/subj.n, w=0.0, ms=0.0; int nch=0;
    for(int i=0;i<k->nf;i++){ T a=k->f[i].key; if(cpx_is_tup(a)&&cpx_len(a)==3&&cpx_at(a,0)==s_inh&&cpx_at(a,2)==cpx_at(t,2)){ double mass=(m*1.0)*k->f[i].c; w=w+(k->f[i].s*mass); ms=ms+mass; nch++; } }
    if(!nch) r=prior; else { TV2 b2={1,w/ms,(1.0<ms?1.0:ms)}; r=pymerge(prior,b2); }
  }
  oset_free(&subj); oset_free(&con); return r;
}
static TV2 fold_br(int bk, T t){
  int i=pmap_get(&fbmemo,bk,t,-1); if(i>=0) return fbv[i];
  TV2 r=fold_br_(bk,t); if(nfbv==cfbv){ cfbv=cfbv?cfbv*2:256; fbv=realloc(fbv,cfbv*sizeof(TV2)); } fbv[nfbv]=r; pmap_put(&fbmemo,bk,t,nfbv++); return r;
}
/* v3.2 (cos answer 3 Q2), = export_kb3.py br_prov: the base-rate proof PeTTaChainer prints in (inverted R with PA PB):
   cpu for a set-base-rate or prior-only base rate, (foldall-proof n1 n2 ..) for one folded over member facts (KB order). */
static void br_prov(int kb, T t, Buf *o){
  KBs *k=&KB[kb];
  for(int i=0;i<k->nbr;i++){ Bind b={0}; if(match(k->br[i].pat,t,&b)){ buf_puts(o,"cpu"); return; } }
  if(!(cpx_is_tup(t)&&cpx_len(t)==3&&cpx_at(t,0)==s_inh)){ buf_puts(o,"cpu"); return; }
  KBs *bk=&KB[k->base<0?kb:k->base]; int n=0;
  for(int i=0;i<bk->nf;i++){ T a=bk->f[i].key; if(cpx_is_tup(a)&&cpx_len(a)==3&&cpx_at(a,0)==s_inh&&cpx_at(a,2)==cpx_at(t,2)){
      buf_puts(o,n?" ":"(foldall-proof "); buf_puts(o,cpx_name(bk->f[i].nm)); n++; } }
  buf_puts(o,n?")":"cpu");
}
static TV2 br(int kb, T t){
  KBs *k=&KB[kb];
  for(int i=0;i<k->nbr;i++){ Bind b={0}; if(match(k->br[i].pat,t,&b)){ TV2 r={1,k->br[i].s,k->br[i].c}; return r; } }
  return fold_br(k->base<0?kb:k->base,t);
}
/* ---- candidate index over a pool (lists keep pool order) ---- */
typedef struct { PMap m1, m2; IVec *L; int nL, cL; const int *pool; int npool; } Ix;
static Ix IX;
static int ix_list(PMap *m, int a, int b){ int i=pmap_get(m,a,b,-1); if(i>=0) return i; if(IX.nL==IX.cL){ IX.cL=IX.cL?IX.cL*2:256; IX.L=realloc(IX.L,IX.cL*sizeof(IVec)); } memset(&IX.L[IX.nL],0,sizeof(IVec)); pmap_put(m,a,b,IX.nL); return IX.nL++; }
static void ix_build(const int *pool, int n){
  for(int i=0;i<IX.nL;i++) free(IX.L[i].a); IX.nL=0; pmap_clear(&IX.m1); pmap_clear(&IX.m2); IX.pool=pool; IX.npool=n;
  for(int j=0;j<n;j++){ T a=pool[j]; if(!cpx_is_tup(a)||!cpx_len(a)||cpx_isv(cpx_at(a,0))) continue; int L=cpx_len(a); T h=cpx_at(a,0);
    { int li=ix_list(&IX.m1,h,L); ivec_push(&IX.L[li],a); }
    for(int i=1;i<L;i++){ T c=cpx_at(a,i); if(cpx_is_tup(c)) continue; T kk[2]={h,c}; int li=ix_list(&IX.m2,cpx_tup(kk,2),L*256+i); ivec_push(&IX.L[li],a); } }
}
static const int EMPTY[1]={0};
static const int *cands(T p, int *n){
  if(cpx_is_tup(p)&&cpx_len(p)&&!cpx_isv(cpx_at(p,0))){
    int L=cpx_len(p); T h=cpx_at(p,0); int i=pmap_get(&IX.m1,h,L,-1); const int *best=i<0?EMPTY:IX.L[i].a; int bn=i<0?0:IX.L[i].n;
    for(int k=1;k<L&&bn;k++){ T c=cpx_at(p,k); if(cpx_is_tup(c)||cpx_isv(c)) continue; T kk[2]={h,c}; int j=pmap_get(&IX.m2,cpx_tup(kk,2),L*256+k,-1);
      int ln=j<0?0:IX.L[j].n; if(ln<bn){ bn=ln; best=j<0?EMPTY:IX.L[j].a; } }
    *n=bn; return best;
  }
  *n=IX.npool; return IX.pool;
}
/* ---- joins: semi-naive, same enumeration order as the naive nested loop ---- */
typedef void (*JoinCb)(const Bind *b, void *ctx);
static void joins(const T *body, int nb, const Bind *b, const OSet *delta, int hn, JoinCb cb, void *ctx){
  if(!nb){ cb(b,ctx); return; }
  int last=nb==1, n; T p=sub(body[0],b); const int *cs=cands(p,&n);
  for(int j=0;j<n;j++){ T a=cs[j]; int nw=hn||oset_has(delta,a);
    if(last&&!nw) continue;
    Bind nb2=*b; if(match(body[0],a,&nb2)) joins(body+1,nb-1,&nb2,delta,nw,cb,ctx); }
}
/* ---- ground ---- */
typedef struct { int kb; Rule *r; OSet *atoms; PMap *seen_mp; int *ch; IVec cj; } GCtx;
static void cb_mp(const Bind *b, void *vc){
  GCtx *g=vc; Rule *r=g->r; T gbv[64]; int n=r->np, hv=0;
  for(int i=0;i<n;i++){ gbv[i]=sub(r->parts[i],b); hv|=cpx_hasv(gbv[i]); }
  T h=sub(r->head,b); if(cpx_hasv(h)||hv) return;
  T gbt=cpx_tup(gbv,n); if(pmap_get(g->seen_mp,r->nm,gbt,0)) return; pmap_put(g->seen_mp,r->nm,gbt,1);
  KBs *k=&KB[g->kb]; Der *d=der_push(der_at(k,h)); d->kind=DK_MP; d->r=r; for(int i=0;i<n;i++) ivec_push(&d->gb,gbv[i]); d->ga=sub(r->ant,b);
  oset_add(g->atoms,h); *g->ch=1;
}
static void cb_cj(const Bind *b, void *vc){
  GCtx *g=vc; T cc=sub(g->r->xbody,b); if(cpx_hasv(cc)) return;
  for(int i=0;i<g->cj.n;i++) if(g->cj.a[i]==cc) return; ivec_push(&g->cj,cc);
}
static int cj_key(KBs *k, T cc){
  int m=-1; int big=1000000000;
  if(head0(cc)==s_and){ for(int i=1;i<cpx_len(cc);i++){ int x=imap_get(&k->fix,cpx_at(cc,i),-1); x=x<0?big:x; if(x>m) m=x; } }
  else { int x=imap_get(&k->fix,cc,-1); m=x<0?big:x; }
  return m;   /* Python max() of an empty generator raises; And with no parts does not occur */
}
static int rule_mine(const Der *d, const Rule *r){ return (d->kind==DK_MP||d->kind==DK_INV||d->kind==DK_EX||d->kind==DK_KEX||d->kind==DK_ERES) && d->r->nm==r->nm; }
static void ground(int kb){
  OSet atoms={0}; KBs *k=&KB[kb];
  for(int i=0;i<k->nf;i++) oset_add(&atoms,k->f[i].key);
  for(int i=0;i<k->dkeys.n;i++) oset_add(&atoms,k->dkeys.a[i]);
  PMap seen_mp={0}, seen_inv={0}, seen_proj={0}; OSet prev={0};
  for(int it=0;it<30;it++){
    int ch=0, npool=atoms.n; int *pool=malloc((npool+1)*sizeof(int)); memcpy(pool,atoms.a,npool*sizeof(int));
    OSet delta={0}; for(int i=0;i<npool;i++) if(!oset_has(&prev,pool[i])) oset_add(&delta,pool[i]);
    oset_free(&prev); for(int i=0;i<npool;i++) oset_add(&prev,pool[i]);
    ix_build(pool,npool); k=&KB[kb];
    for(int ri=0;ri<k->nr;ri++){ Rule *r=k->r[ri];
      if(r->kind==K_KEX||r->kind==K_ERES){
        GCtx g={kb,r,&atoms,&seen_mp,&ch,{0}}; Bind b0={0}; OSet nod={0};
        joins(r->parts,r->np,&b0,&nod,1,cb_cj,&g);
        /* stable sort by key */
        int n=g.cj.n; int *key=malloc((n+1)*sizeof(int)); for(int i=0;i<n;i++) key[i]=cj_key(k,g.cj.a[i]);
        for(int i=1;i<n;i++){ int x=g.cj.a[i], kx=key[i], j=i-1; while(j>=0&&key[j]>kx){ g.cj.a[j+1]=g.cj.a[j]; key[j+1]=key[j]; j--; } g.cj.a[j+1]=x; key[j+1]=kx; }
        free(key);
        IVec gb={0};
        if(r->kind==K_ERES){ Bind bb={0}; char num[16];
          for(int i=0;i<cpx_len(r->xvars);i++){ snprintf(num,sizeof num,"%d",i); T sl[2]={s_eslot,SY(num)}; bb.v[bb.n]=cpx_at(r->xvars,i); bb.x[bb.n]=cpx_tup(sl,2); bb.n++; }
          T e2[2]={s_ecl,sub(r->xbody,&bb)}; ivec_push(&gb,cpx_tup(e2,2)); }
        for(int i=0;i<n;i++) ivec_push(&gb,g.cj.a[i]); free(g.cj.a);
        T h=r->head; DerList *L=der_get(k,h); int oi=-1;
        if(L) for(int i=0;i<L->n;i++) if(rule_mine(&L->d[i],r)){ oi=i; break; }
        int dk=r->kind==K_KEX?DK_KEX:DK_ERES;
        if(oi<0){ Der *d=der_push(der_at(k,h)); d->kind=dk; d->r=r; d->gb=gb; oset_add(&atoms,h); ch=1; }
        else { Der *o=&L->d[oi]; int same=o->gb.n==gb.n && !memcmp(o->gb.a,gb.a,gb.n*sizeof(int));
          if(!same){ int w=0; for(int i=0;i<L->n;i++){ if(rule_mine(&L->d[i],r)){ free(L->d[i].gb.a); continue; } L->d[w++]=L->d[i]; } L->n=w;
            Der *d=der_push(L); d->kind=dk; d->r=r; d->gb=gb; ch=1; }
          else free(gb.a); }
        continue;
      }
      if(r->kind==K_EX){ int n; const int *cs=cands(r->parts[0],&n);
        for(int j=0;j<n;j++){ T a=cs[j]; if(!oset_has(&delta,a)) continue; Bind b={0}; if(!match(r->parts[0],a,&b)) continue;
          T h=sub(r->head,&b); if(cpx_hasv(h)) continue;
          DerList *L=der_get(k,h); Der *e=NULL; if(L) for(int i=0;i<L->n;i++) if(L->d[i].kind==DK_EX&&L->d[i].r->nm==r->nm){ e=&L->d[i]; break; }
          if(!e){ Der *d=der_push(der_at(k,h)); d->kind=DK_EX; d->r=r; ivec_push(&d->gb,a); oset_add(&atoms,h); ch=1; }
          else { int has=0; for(int i=0;i<e->gb.n;i++) if(e->gb.a[i]==a){ has=1; break; } if(!has){ ivec_push(&e->gb,a); ch=1; } } }
        continue; }
      { GCtx g={kb,r,&atoms,&seen_mp,&ch,{0}}; Bind b0={0}; joins(r->parts,r->np,&b0,&delta,0,cb_mp,&g); }
      if(r->kind==K_ONE||r->kind==K_OR){ int n; const int *cs=cands(r->head,&n);
        for(int j=0;j<n;j++){ T a=cs[j]; if(!oset_has(&delta,a)) continue; Bind b={0}; if(!match(r->head,a,&b)) continue;
          T ga=sub(r->ant,&b); if(cpx_hasv(ga)||pmap_get(&seen_inv,r->nm,a,0)) continue;
          if(!br(kb,ga).ok||!br(kb,a).ok) continue; k=&KB[kb];
          pmap_put(&seen_inv,r->nm,a,1); Der *d=der_push(der_at(k,ga)); d->kind=DK_INV; d->r=r; ivec_push(&d->gb,a); d->ga=ga; oset_add(&atoms,ga); ch=1; } }
    }
    for(int j=0;j<npool;j++){ T o=pool[j]; if(!(cpx_is_tup(o)&&cpx_len(o)==3&&cpx_at(o,0)==s_or)) continue;
      for(int i=0;i<2;i++){ T x=cpx_at(o,1+i), y=cpx_at(o,2-i);
        if(oset_has(&atoms,y)&&!pmap_get(&seen_proj,o,i,0)){ pmap_put(&seen_proj,o,i,1); Der *d=der_push(der_at(k,x)); d->kind=DK_PROJ; d->ri=i; ivec_push(&d->gb,o); ivec_push(&d->gb,y); oset_add(&atoms,x); ch=1; } } }
    oset_free(&delta); free(pool);
    if(!ch) break;
  }
  oset_free(&prev); pmap_clear(&seen_mp); pmap_clear(&seen_inv); pmap_clear(&seen_proj);
  k=&KB[kb]; oset_free(&k->at); k->at=atoms; k->grounded=1;
}
/* ---- evidence sets: sorted unique int arrays ---- */
typedef struct { int *a; int n; } Ev;
static int icmp(const void *x, const void *y){ int a=*(const int*)x, b=*(const int*)y; return (a>b)-(a<b); }
static Ev ev_union(const Ev *xs, int k){
  int tot=0; for(int i=0;i<k;i++) tot+=xs[i].n; Ev r={malloc((tot+1)*sizeof(int)),0};
  for(int i=0;i<k;i++) for(int j=0;j<xs[i].n;j++) r.a[r.n++]=xs[i].a[j];
  qsort(r.a,r.n,sizeof(int),icmp);
  int w=0; for(int i=0;i<r.n;i++) if(!w||r.a[w-1]!=r.a[i]) r.a[w++]=r.a[i]; r.n=w; return r;
}
static Ev ev_add(Ev e, int x){ Ev one={&x,1}; Ev two[2]={e,one}; return ev_union(two,2); }
static int ev_disj(const Ev *a, const Ev *b){ int i=0,j=0; while(i<a->n&&j<b->n){ if(a->a[i]==b->a[j]) return 0; if(a->a[i]<b->a[j]) i++; else j++; } return 1; }
/* ---- output ---- */
static Buf OUT; static int nout; static Ev *EV; static int cev; 
static char **mpl;
static int new_node(const char *line, Ev e, const char *lab){
  int i=nout++; char num[16]; snprintf(num,sizeof num,"%d",i);
  for(const char *p=line;*p;p++){ if(*p=='@') buf_puts(&OUT,num); else buf_put(&OUT,p,1); } buf_put(&OUT,"\n",1);
  if(i>=cev){ cev=cev?cev*2:1024; EV=realloc(EV,cev*sizeof(Ev)); mpl=realloc(mpl,cev*sizeof(char*)); }
  EV[i].n=e.n; EV[i].a=malloc((e.n+1)*sizeof(int)); if(e.n) memcpy(EV[i].a,e.a,e.n*sizeof(int));   /* own copy: callers share e between nodes */
  size_t L=strlen(lab)+strlen(num)+2; mpl[i]=malloc(L); snprintf(mpl[i],L,"%s %s",num,lab); return i;
}
static void ids_join(Buf *b, const int *ch, int n){ char t[16]; for(int i=0;i<n;i++){ if(i) buf_put(b," ",1); snprintf(t,sizeof t,"%d",ch[i]); buf_puts(b,t); } }
static void fmt_nums(Buf *b, const double *v, int n){ char t[40]; for(int i=0;i<n;i++){ py_repr_double(t,v[i]); buf_put(b," ",1); buf_puts(b,t); } }
/* ---- node ---- */
static PMap IDS, BUSY;
static int SHAPE_ALL=1;
static int hasx(T x, T v){ if(x==v) return 1; if(cpx_is_tup(x)) for(int i=0;i<cpx_len(x);i++) if(hasx(cpx_at(x,i),v)) return 1; return 0; }
static T subx(T x, T v){ if(x==v) return s_hyp; if(!cpx_is_tup(x)) return x; int n=cpx_len(x); T *ys=malloc((n+1)*sizeof(T)); for(int i=0;i<n;i++) ys[i]=subx(cpx_at(x,i),v); T r=cpx_tup(ys,n); free(ys); return r; }
static TV2 br_ga(int kb, T ga){
  if(ga>=0) return br(kb,ga);
  KBs *k=&KB[kb]; for(int i=0;i<k->nbr;i++) if(cpx_isv(k->br[i].pat)){ TV2 r={1,k->br[i].s,k->br[i].c}; return r; }
  TV2 none={0,0,0}; return none;    /* Python br(kb,None): only a bare-variable pattern matches; fold_br(None) is None */
}
static int node(int kb, T a);
static int node_der(int kb, T a, Der *d, IVec *src, Buf *ln){
  KBs *k=&KB[kb]; int n=d->gb.n; int *ch=malloc((n+1)*sizeof(int));
  for(int i=0;i<n;i++){ ch[i]=node(kb,d->gb.a[i]); if(ch[i]<0){ free(ch); return 0; } }
  k=&KB[kb]; Ev *es=malloc((n+1)*sizeof(Ev)); for(int i=0;i<n;i++) es[i]=EV[ch[i]]; Ev e=ev_union(es,n); free(es);
  Rule *r=d->r; char lab[8192];
  if(d->kind!=DK_PROJ){ const char *rn=d->kind==DK_MII?cpx_name(d->mf.nm):cpx_name(r->nm); snprintf(lab,sizeof lab,"rule:%s",rn); e=ev_add(e,SY(lab)); }
  ln->n=0;
  if(d->kind==DK_MII){
    TV2 bb=br(kb,a); if(!bb.ok){ Buf t={0}; buf_puts(&t,"mii-no-base "); cpx_S(&t,a); unsup(t.p); buf_free(&t); free(ch); return 0; }
    T hs[3]={s_inh,s_dx,k->subj}; TV2 ba=fold_br(k->base<0?kb:k->base,cpx_tup(hs,3)); if(!ba.ok){ ba.s=0.5; ba.c=1e-06; }
    double v[6]={ba.s,ba.c,bb.s,bb.c,d->mf.s,d->mf.c}; char t[16]; snprintf(t,sizeof t,"C @ %d",ch[0]); buf_puts(ln,t); fmt_nums(ln,v,6);
    snprintf(lab,sizeof lab,"mii %s",cpx_name(d->mf.nm)); ivec_push(src,new_node(ln->p,e,lab)); free(ch); return 1;
  }
  IMap *lift=&k->lift; int anylift=0; if(d->kind==DK_MP) for(int i=0;i<n;i++) if(imap_get(lift,d->gb.a[i],0)) anylift=1;
  if(anylift){
    IVec lc={0}; for(int i=0;i<n;i++) if(imap_get(lift,d->gb.a[i],0)) ivec_push(&lc,ch[i]); for(int i=0;i<n;i++) if(!imap_get(lift,d->gb.a[i],0)) ivec_push(&lc,ch[i]);
    int anyh=0; for(int i=0;i<n;i++) if(!imap_get(lift,d->gb.a[i],0)&&hasx(d->gb.a[i],s_hyp)) anyh=1;
    if(!anyh){ T hs[3]={s_inh,s_hyp,k->subj}; int hn=node(kb,cpx_tup(hs,3)); if(hn>=0) ivec_push(&lc,hn); }
    int x; if(lc.n==1) x=lc.a[0]; else { Buf t={0}; char h[24]; snprintf(h,sizeof h,"A @ %d ",lc.n); buf_puts(&t,h); ids_join(&t,lc.a,lc.n); x=new_node(t.p,e,"lift-and"); buf_free(&t); }
    double v[2]; if(r->has_ctv){ v[0]=r->P[0]; v[1]=r->P[1]; } else { v[0]=r->sv[0]; v[1]=r->sv[1]; }
    char t[24]; snprintf(t,sizeof t,"M @ %d",x); buf_puts(ln,t); fmt_nums(ln,v,2); buf_puts(ln," 0.0 1.0");
    snprintf(lab,sizeof lab,"lift %s",cpx_name(r->nm)); ivec_push(src,new_node(ln->p,e,lab)); free(lc.a); free(ch); return 1;
  }
  char t[64];
  if(d->kind==DK_KEX){ Buf o={0}; snprintf(t,sizeof t,"O @ %d ",n); buf_puts(&o,t); ids_join(&o,ch,n); int x=new_node(o.p,e,"or-fold"); buf_free(&o);
    double v[4]={r->P[0],r->P[1],r->N[0],r->N[1]}; snprintf(t,sizeof t,"M @ %d",x); buf_puts(ln,t); fmt_nums(ln,v,4);
    snprintf(lab,sizeof lab,"by %s",cpx_name(r->nm)); ivec_push(src,new_node(ln->p,e,lab)); free(ch); return 1; }
  if(d->kind==DK_ERES){ Buf o={0}; snprintf(t,sizeof t,"O @ %d ",n-1); buf_puts(&o,t); ids_join(&o,ch+1,n-1);
    Ev *es2=malloc((n+1)*sizeof(Ev)); for(int i=1;i<n;i++) es2[i-1]=EV[ch[i]]; Ev e2=ev_union(es2,n-1); free(es2);
    int oi=new_node(o.p,e2,"or-fold"); buf_free(&o); snprintf(t,sizeof t,"P @ %d %d",ch[0],oi); int p=new_node(t,e,"eres");
    double v[4]={r->P[0],r->P[1],r->N[0],r->N[1]}; snprintf(t,sizeof t,"M @ %d",p); buf_puts(ln,t); fmt_nums(ln,v,4);
    snprintf(lab,sizeof lab,"by %s",cpx_name(r->nm)); ivec_push(src,new_node(ln->p,e,lab)); free(ch); return 1; }
  if(d->kind==DK_PROJ){ snprintf(t,sizeof t,"P @ %d %d",ch[0],ch[1]); snprintf(lab,sizeof lab,"proj %d",d->ri); ivec_push(src,new_node(t,e,lab)); free(ch); return 1; }
  int x;
  if(d->kind==DK_EX){ Buf o={0}; snprintf(t,sizeof t,"O @ %d ",n); buf_puts(&o,t); ids_join(&o,ch,n); x=new_node(o.p,e,"or-fold"); buf_free(&o); }
  else if(n==1) x=ch[0];
  else { static const char *KN[]={"one","and","or","ex","kex","eres"}; Buf o={0}; snprintf(t,sizeof t,"%s @ %d ",r->kind==K_AND?"A":"B",n); buf_puts(&o,t); ids_join(&o,ch,n); x=new_node(o.p,e,KN[r->kind]); buf_free(&o); }
  if(d->kind==DK_INV){ TV2 ba=br(kb,d->ga), bb=br(kb,d->gb.a[0]);
    if(r->has_ctv){ double v[8]={ba.s,ba.c,bb.s,bb.c,r->P[0],r->P[1],r->N[0],r->N[1]}; snprintf(t,sizeof t,"V @ %d",x); buf_puts(ln,t); fmt_nums(ln,v,8); }
    else { double v[6]={ba.s,ba.c,bb.s,bb.c,r->sv[0],r->sv[1]}; snprintf(t,sizeof t,"W @ %d",x); buf_puts(ln,t); fmt_nums(ln,v,6); }
    Buf pa={0}, pb={0}; br_prov(kb,d->ga,&pa); br_prov(kb,d->gb.a[0],&pb);
    int L=snprintf(lab,sizeof lab,"inverted %s with %s %s",cpx_name(r->nm),pa.p,pb.p); buf_free(&pa); buf_free(&pb);
    if(L>=(int)sizeof lab){ unsup("inverted-label-too-long"); free(ch); return 0; } }
  else if(r->has_ctv){ double v[4]={r->P[0],r->P[1],r->N[0],r->N[1]}; snprintf(t,sizeof t,"M @ %d",x); buf_puts(ln,t); fmt_nums(ln,v,4); snprintf(lab,sizeof lab,"by %s",cpx_name(r->nm)); }
  else { TV2 ba=br_ga(kb,d->ga), bb=br(kb,a); if(!bb.ok){ bb.s=0.0; bb.c=0.0; }
    if(!ba.ok){ snprintf(lab,sizeof lab,"stv-impl-without-base-rate %s",cpx_name(r->nm)); unsup(lab); free(ch); return 0; }
    double v[6]={ba.s,ba.c,bb.s,bb.c,r->sv[0],r->sv[1]}; snprintf(t,sizeof t,"C @ %d",x); buf_puts(ln,t); fmt_nums(ln,v,6); snprintf(lab,sizeof lab,"by %s",cpx_name(r->nm)); }
  ivec_push(src,new_node(ln->p,e,lab)); free(ch); return 1;
}
static int node(int kb, T a){
  int got=pmap_get(&IDS,kb,a,-1); if(got>=0) return got;
  if(pmap_get(&BUSY,kb,a,0)) return -1;
  pmap_put(&BUSY,kb,a,1); IVec src={0}; Buf ln={0}; char t[64];
  KBs *k=&KB[kb]; Fact *F=fact_get(k,a);
  if(F){ Ev e={NULL,0}; const char *nm=cpx_name(F->nm); if(strncmp(nm,"hyp",3)){ e.a=malloc(sizeof(int)); e.a[0]=F->nm; e.n=1; }
    double v[2]={F->s,F->c}; buf_puts(&ln,"L @"); fmt_nums(&ln,v,2); ivec_push(&src,new_node(ln.p,e,nm)); }
  if(!F&&cpx_is_tup(a)&&(cpx_at(a,0)==s_and||cpx_at(a,0)==s_or)&&cpx_len(a)>2){
    int n=cpx_len(a)-1, ok=1; int *ch=malloc(n*sizeof(int)); for(int i=0;i<n;i++){ ch[i]=node(kb,cpx_at(a,i+1)); if(ch[i]<0) ok=0; }
    if(ok){ Ev *es=malloc(n*sizeof(Ev)); for(int i=0;i<n;i++) es[i]=EV[ch[i]]; Ev e=ev_union(es,n); free(es);
      Buf o={0}; snprintf(t,sizeof t,"%s @ %d ",cpx_at(a,0)==s_and?"A":"B",n); buf_puts(&o,t); ids_join(&o,ch,n); ivec_push(&src,new_node(o.p,e,"connective")); buf_free(&o); }
    free(ch); }
  k=&KB[kb]; DerList *L=der_get(k,a);
  if(L) for(int i=0;i<L->n;i++){ L=der_get(&KB[kb],a); node_der(kb,a,&L->d[i],&src,&ln); }
  if(!(cpx_is_tup(a)&&cpx_len(a)&&cpx_at(a,0)==s_not)){ T na2[2]={s_not,a}; T na=cpx_tup(na2,2);
    if(der_get(&KB[kb],na)){ int x=node(kb,na); if(x>=0){ snprintf(t,sizeof t,"G @ 1 %d",x); Ev e={malloc((EV[x].n+1)*sizeof(int)),EV[x].n}; memcpy(e.a,EV[x].a,EV[x].n*sizeof(int)); ivec_push(&src,new_node(t,e,"negated")); } } }
  pmap_put(&BUSY,kb,a,0); buf_free(&ln);
  if(!src.n) return -1;
  int i;
  if(src.n==1) i=src.a[0];
  else { int disj=1; for(int x=0;x<src.n&&disj;x++) for(int y=x+1;y<src.n;y++) if(!ev_disj(&EV[src.a[x]],&EV[src.a[y]])){ disj=0; break; }
    Ev *es=malloc(src.n*sizeof(Ev)); for(int x=0;x<src.n;x++) es[x]=EV[src.a[x]]; Ev e=ev_union(es,src.n); free(es);
    Buf o={0}; snprintf(t,sizeof t,"%s @ %d ",disj?"R":"X",src.n); buf_puts(&o,t); ids_join(&o,src.a,src.n); i=new_node(o.p,e,"rev"); buf_free(&o); }
  free(src.a); pmap_put(&IDS,kb,a,i);
  Buf sa={0}; cpx_S(&sa,a); size_t L0=strlen(mpl[i]); mpl[i]=realloc(mpl[i],L0+sa.n+4); memcpy(mpl[i]+L0," = ",3); memcpy(mpl[i]+L0+3,sa.p,sa.n+1); buf_free(&sa);
  return i;
}
void cpx_reset_all(void);
/* ---- per-subject shape KB and hypothesis KBs ---- */
static int kb_fresh(T name){   /* Python KB[key]={...}: replace (or create) the entry under this name */
  int i=imap_get(&kbix,name,-1); if(i<0) return kb_new(name);
  memset(&KB[i],0,sizeof(KBs)); KB[i].name=name; KB[i].base=-1; KB[i].subj=-1; return i;   /* old storage leaks: one-shot exporter */
}
static int shape(int kb, T subj){
  Buf b={0}; buf_puts(&b,cpx_name(KB[kb].name)); buf_puts(&b,"#"); cpx_S(&b,subj); T key=SY(b.p); buf_free(&b);
  int ki=imap_get(&kbix,key,-1); if(ki>=0) return ki;
  ki=kb_new(key); KBs *k=&KB[kb], *s=&KB[ki];
  T h0[3]={s_inh,s_hyp,subj}; T hsub=cpx_tup(h0,3); fact_set(s,hsub,SY("hyp"),1.0,1.0);
  for(int i=0;i<k->nf;i++){ Fact f=k->f[i]; T a=f.key; int inh3=cpx_is_tup(a)&&cpx_len(a)==3&&cpx_at(a,0)==s_inh;
    if(inh3&&cpx_at(a,1)==subj){ T hh[3]={s_inh,s_hyp,cpx_at(a,2)}; Der *d=der_push(der_at(s,cpx_tup(hh,3))); d->kind=DK_MII; d->mf=f; ivec_push(&d->gb,hsub); }
    else if(cpx_is_tup(a)&&hasx(a,subj)){ T r=subx(a,subj); fact_set(s,r,f.nm,f.s,f.c); imap_put(&s->lift,r,1); }
    else if(!cpx_hasv(a)&&!inh3) fact_set(s,a,f.nm,f.s,f.c);
    else if(SHAPE_ALL) fact_set(s,a,f.nm,f.s,f.c); }
  for(int i=0;i<k->nr;i++) rule_push(s,k->r[i]);
  for(int i=0;i<k->nf;i++){ Fact f=k->f[i]; T a=f.key;
    if(cpx_is_tup(a)&&cpx_len(a)==3&&cpx_at(a,0)==s_inh&&cpx_at(a,1)!=subj&&!cpx_hasv(a)){
      Rule *r=calloc(1,sizeof(Rule)); char nm[600]; snprintf(nm,sizeof nm,"ii:%s",cpx_name(f.nm)); r->nm=SY(nm); r->kind=K_ONE;
      T an[3]={s_inh,s_dx,cpx_at(a,1)}; r->ant=cpx_tup(an,3); r->np=1; r->parts=malloc(sizeof(T)); r->parts[0]=r->ant;
      T hd[3]={s_inh,s_dx,cpx_at(a,2)}; r->head=cpx_tup(hd,3); r->has_stv=1; r->sv[0]=f.s; r->sv[1]=f.c; r->xvars=r->xbody=-1; rule_push(s,r); } }
  for(int i=0;i<k->nbr;i++) br_push(s,k->br[i].pat,k->br[i].s,k->br[i].c);
  s->base=kb; s->subj=subj; ground(ki); return ki;
}
static void vs(T x, OSet *o){ if(cpx_isv(x)) oset_add(o,x); else if(cpx_is_tup(x)) for(int i=0;i<cpx_len(x);i++) vs(cpx_at(x,i),o); }
static int scmp(const void *x, const void *y){ return strcmp(*(char*const*)x,*(char*const*)y); }
typedef struct { T t; char *s; } TS;
static int tscmp(const void *x, const void *y){ return strcmp(((const TS*)x)->s,((const TS*)y)->s); }
/* ---- reset all exporter state (in-process use calls cpx_export repeatedly) ---- */
static void derlist_free(KBs *k){ for(int i=0;i<k->ndl;i++){ for(int j=0;j<k->dl[i].n;j++) free(k->dl[i].d[j].gb.a); free(k->dl[i].d); } free(k->dl); }
void cpx_reset(void){
  /* rules are shared between KBs (pointer copies); collect unique ones before freeing */
  IMap seen={0}; Rule **rs=NULL; int nrs=0;
  for(int i=0;i<nkb;i++){ KBs *k=&KB[i];
    for(int j=0;j<k->nr;j++){ Rule *r=k->r[j]; int key=(int)(nrs); (void)key; int dup=0; for(int q=0;q<nrs&&!dup;q++) dup=rs[q]==r; if(!dup){ rs=realloc(rs,(nrs+1)*sizeof(Rule*)); rs[nrs++]=r; } }
    free(k->f); imap_free(&k->fix); free(k->r); free(k->br); imap_free(&k->dix); derlist_free(k); free(k->dkeys.a); oset_free(&k->at); imap_free(&k->lift); }
  for(int q=0;q<nrs;q++){ free(rs[q]->parts); free(rs[q]); } free(rs); imap_free(&seen);
  free(KB); KB=NULL; nkb=ckb=0; imap_free(&kbix);
  for(int i=0;i<ntests;i++) free(tests[i].exp); free(tests); tests=NULL; ntests=ctests=0;
  for(int i=0;i<nuns;i++) free(uns[i]); free(uns); uns=NULL; nuns=cuns=0;
  buf_free(&OUT); for(int i=0;i<nout;i++){ free(mpl[i]); free(EV[i].a); } free(mpl); mpl=NULL; free(EV); EV=NULL; nout=cev=0;
  pmap_clear(&IDS); pmap_clear(&BUSY); pmap_clear(&fbmemo); free(fbv); fbv=NULL; nfbv=cfbv=0;
  for(int i=0;i<IX.nL;i++) free(IX.L[i].a); free(IX.L); pmap_clear(&IX.m1); pmap_clear(&IX.m2); memset(&IX,0,sizeof IX);
  cpx_term_reset();
}
/* ---- entry: program text -> dag, map, err ---- */
int cpx_export(const char *text, Buf *dag, Buf *map, Buf *err){
  cpx_reset();
  cpx_reset_all();
  const char *e=getenv("K3_SHAPE_ALL"); SHAPE_ALL=!e||!strcmp(e,"1");
  syms(); T *top; int ntop=cpx_parse(text,&top); load_program(top,ntop); free(top);
  for(int i=0,n=nkb;i<n;i++) ground(i);
  Buf qs={0}, qm={0}, b={0}, ln={0}; char t[64];
  for(int qi=0;qi<ntests;qi++){
    pmap_clear(&IDS); IVec ans={0}; T kbn=tests[qi].kbname, pat=tests[qi].pat; int kb=imap_get(&kbix,kbn,-1);
    if(kb<0){ b.n=0; buf_puts(&b,"query-kb "); cpx_S(&b,kbn); unsup(b.p); }
    else if(cpx_is_tup(pat)&&cpx_at(pat,0)==s_impl&&cpx_len(pat)==3){
      OSet v={0}; vs(cpx_at(pat,1),&v); Bind bb={0}; for(int i=0;i<v.n;i++){ bb.v[bb.n]=v.a[i]; bb.x[bb.n]=s_hyp; bb.n++; } oset_free(&v);
      T ant=sub(cpx_at(pat,1),&bb), con=sub(cpx_at(pat,2),&bb);
      for(int tg=0;tg<2;tg++){ const char *tag=tg?"neg":"pos"; b.n=0; buf_puts(&b,cpx_name(kbn)); buf_puts(&b,"#"); buf_puts(&b,tag); cpx_S(&b,ant);
        int ki=kb_fresh(SY(b.p)); KBs *s=&KB[ki], *k=&KB[kb]; kb_copy_facts(s,k); snprintf(t,sizeof t,"hyp%s",tag); fact_set(s,ant,SY(t),tg?0.0:1.0,1.0);
        for(int i=0;i<k->nr;i++) rule_push(s,k->r[i]); for(int i=0;i<k->nbr;i++) br_push(s,k->br[i].pat,k->br[i].s,k->br[i].c); s->base=kb;
        ground(ki); int x=node(ki,con); if(x>=0) ivec_push(&ans,x); }
    } else if(cpx_is_tup(pat)&&cpx_at(pat,0)==s_inh&&cpx_len(pat)==3&&!cpx_hasv(cpx_at(pat,1))&&!cpx_hasv(cpx_at(pat,2))){
      int sk=shape(kb,cpx_at(pat,1)); T hh[3]={s_inh,s_hyp,cpx_at(pat,2)}; int x=node(sk,cpx_tup(hh,3)); if(x>=0) ivec_push(&ans,x);
    } else {
      KBs *k=&KB[kb]; int n=k->at.n; TS *ts=malloc((n+1)*sizeof(TS)); for(int i=0;i<n;i++){ Buf s1={0}; cpx_S(&s1,k->at.a[i]); ts[i].t=k->at.a[i]; ts[i].s=s1.p?s1.p:strdup(""); }
      qsort(ts,n,sizeof(TS),tscmp); int got=0;
      for(int i=0;i<n;i++){ Bind m={0}; if(match(pat,ts[i].t,&m)){ got=1; int x=node(kb,ts[i].t); if(x>=0) ivec_push(&ans,x); } free(ts[i].s); } free(ts);
      if(!got&&!cpx_hasv(pat)){ int x=node(kb,pat); if(x>=0) ivec_push(&ans,x); }
    }
    snprintf(t,sizeof t,"Q %d %d ",qi,ans.n); buf_puts(&qs,t); ids_join(&qs,ans.a,ans.n); buf_puts(&qs,"\n"); free(ans.a);
    snprintf(t,sizeof t,"Q %d ",qi); buf_puts(&qm,t); { Buf kb_={0}; buf_puts(&qm,kbstr(kbn,&kb_)); buf_free(&kb_); } buf_puts(&qm," "); b.n=0; cpx_S(&b,pat); buf_puts(&qm,b.p); buf_puts(&qm," exp "); buf_puts(&qm,tests[qi].exp); buf_puts(&qm,"\n");
  }
  snprintf(t,sizeof t,"N %d\n",nout); buf_puts(dag,t); if(OUT.n) buf_put(dag,OUT.p,OUT.n); if(qs.n) buf_put(dag,qs.p,qs.n); if(!OUT.n&&!qs.n) buf_puts(dag,"\n");
  for(int i=0;i<nout;i++){ buf_puts(map,mpl[i]); buf_puts(map,"\n"); } if(qm.n) buf_put(map,qm.p,qm.n); if(!nout&&!qm.n) buf_puts(map,"\n");
  qsort(uns,nuns,sizeof(char*),scmp); for(int i=0;i<nuns;i++){ buf_puts(err,"UNSUPPORTED "); buf_puts(err,uns[i]); buf_puts(err,"\n"); }
  buf_free(&qs); buf_free(&qm); buf_free(&b); buf_free(&ln); return nout;
}
/* ---- reset all exporter state (one export per call) ---- */
void cpx_reset_all(void){
  cpx_term_reset(); free(KB); KB=NULL; nkb=ckb=0; imap_free(&kbix);
  for(int i=0;i<ntests;i++) free(tests[i].exp); free(tests); tests=NULL; ntests=ctests=0;
  for(int i=0;i<nuns;i++) free(uns[i]); free(uns); uns=NULL; nuns=cuns=0;
  buf_free(&OUT); for(int i=0;i<nout;i++) free(mpl[i]); free(mpl); mpl=NULL; free(EV); EV=NULL; nout=cev=0;
  pmap_clear(&IDS); pmap_clear(&BUSY); pmap_clear(&fbmemo); free(fbv); fbv=NULL; nfbv=cfbv=0;
  for(int i=0;i<IX.nL;i++) free(IX.L[i].a); free(IX.L); pmap_clear(&IX.m1); pmap_clear(&IX.m2); memset(&IX,0,sizeof IX);
}
