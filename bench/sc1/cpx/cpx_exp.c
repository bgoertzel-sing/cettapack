/* cpx_exp.c: C port of bench/s1/kernel/export_kb3.py (sc-p1 Do 2b in-process export; p2c: p2a P9 base-rate folds,
   p2b P5 And-statements and P7 Compute/FoldAll, p2c proof-form annotations and the stratified ground_fold).
   Output (dag text, map text, REFUSED and UNSUPPORTED lines) must be byte-identical to the Python exporter
   (PYTHONHASHSEED=0, same K3_* environment). Python's Refuse exception is a longjmp to the nearest handler; every
   allocation made during an export is tracked (cpx_track) and released when the export ends, so an unwound refusal
   leaks nothing. */
#include "cpx_term.h"
#include "cpx_util.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <setjmp.h>
#pragma GCC diagnostic ignored "-Wmisleading-indentation"   /* dense one-line loops ported from export_kb3.py */
#define XM(n) cpx_xmalloc(n)
#define XR(p,n) cpx_xrealloc(p,n)
#define XF(p) cpx_xfree(p)
static void *XC(size_t n){ void *p=XM(n?n:1); memset(p,0,n?n:1); return p; }
static char *XS(const char *s){ size_t n=strlen(s)+1; char *p=XM(n); memcpy(p,s,n); return p; }
#define GROW(a,n,cap) do{ if((n)>=(cap)){ (cap)=(cap)?(cap)*2:8; if((cap)<=(n)) (cap)=(n)+1; (a)=XR((a),(size_t)(cap)*sizeof(*(a))); } }while(0)
/* ---- flags (export_kb3.py environment; defaults = the p2c default path) ---- */
static int P5, P7_ON, P9, P2C, FOLD_STRAT, SHAPE_ALL, IV, SNAPSH;
static long P5_MAXC, P5_MAXM, P57_BMIN, P57_BPER, P9_MAX, P9_BMIN, P9_BPER, P9_DP;
static int envb(const char *n){ const char *e=getenv(n); return e?!strcmp(e,"1"):1; }
static long envi(const char *n, long d){ const char *e=getenv(n); return e?atol(e):d; }
/* ---- refusals: MB = message under construction; raise_() unwinds to the innermost handler (RJ) ---- */
static jmp_buf *RJ; static jmp_buf CRASH; static int crashed; static Buf MB;
static void mb0(void){ MB.n=0; buf_put(&MB,"",0); }
static void mbs(const char *s){ buf_puts(&MB,s); }
static void mbt(T t){ cpx_S(&MB,t); }
static void mbi(long x){ char t[32]; snprintf(t,sizeof t,"%ld",x); buf_puts(&MB,t); }
static void mbf(double x){ char t[40]; py_repr_double(t,x); buf_puts(&MB,t); }
static void mbtv(double s, double c){ mbs("("); mbf(s); mbs(", "); mbf(c); mbs(")"); }
static void raise_(void) __attribute__((noreturn));
static void raise_(void){ if(RJ) longjmp(*RJ,1); crashed=1; longjmp(CRASH,1); }
/* REFUSE (per query): count + first message */
static int nref; static char *ref0;
static void refuse_add(void){ if(!nref++) ref0=XS(MB.p); }
/* ---- data ---- */
enum { K_ONE, K_AND, K_OR, K_EX, K_KEX, K_ERES };
typedef struct { T nm; int kind; T ant; T *parts; int np; T head; int has_ctv; double P[2], N[2]; int has_stv; double sv[2]; T xvars, xbody; int fold, comp; } Rule;
typedef struct { T key; T nm; double s, c; } Fact;
typedef struct { T pat; double s, c; } BR;
enum { DK_MP, DK_INV, DK_EX, DK_KEX, DK_ERES, DK_PROJ, DK_MII };
static const char *DKN[]={"mp","inv","ex","kex","eres","proj","mii"};
typedef struct { int kind; Rule *r; int ri; Fact mf; IVec gb; T ga; } Der;
typedef struct { Der *d; int n, cap; } DerList;
typedef struct { IMap ix; DerList *dl; int n, cap; IVec keys; } DM;   /* der: term -> list, insertion-ordered keys */
typedef struct {
  T name; Fact *f; int nf, cf; IMap fix; Rule **r; int nr, cr; BR *br; int nbr, cbr;
  double pc; int has_pc; int base; T subj;
  int genk, gen; T genkb; IVec scbr; int drop;      /* gen: 0 None, 1 int (gen), 2 (genkb, gen) snapshot */
  DM der; OSet at; IMap lift;
  /* caches export_kb3 keys by KB name (MARGS_C, DAND_C, KBREF): kept by kb_fresh */
  int m_ok; IMap m_ix; IVec m_keys; IVec *m_val; int m_n, m_cap;
  int d_ok; IMap d_ix; IVec d_keys;
  char *kbref;
  int alias1, lastsnap1;   /* p4c CPX_SNAP_SHARE: alias1 = 1 + the snapshot this one shares (facts, rules, grounding);
                              lastsnap1 (on a source KB) = 1 + its latest snapshot */
} KBs;
static KBs *KB; static int nkb, ckb; static IMap kbix;
static DerList *dm_get(DM *m, T a){ int i=imap_get(&m->ix,a,-1); return i<0?NULL:&m->dl[i]; }
static DerList *dm_at(DM *m, T a){
  int i=imap_get(&m->ix,a,-1); if(i>=0) return &m->dl[i];
  GROW(m->dl,m->n,m->cap); i=m->n++; memset(&m->dl[i],0,sizeof(DerList)); imap_put(&m->ix,a,i); ivec_push(&m->keys,a); return &m->dl[i];
}
static Der *der_push(DerList *L){ GROW(L->d,L->n,L->cap); Der *d=&L->d[L->n++]; memset(d,0,sizeof *d); d->ga=-1; return d; }
static void der_copy(Der *dst, const Der *src){ *dst=*src; memset(&dst->gb,0,sizeof(IVec)); for(int i=0;i<src->gb.n;i++) ivec_push(&dst->gb,src->gb.a[i]); }
static void dm_copy(DM *dst, DM *src){
  memset(dst,0,sizeof *dst); if(!src) return;
  for(int i=0;i<src->keys.n;i++){ T h=src->keys.a[i]; DerList *s=dm_get(src,h), *d=dm_at(dst,h); for(int j=0;j<s->n;j++) der_copy(der_push(d),&s->d[j]); }
}
static int kb_new(T name){
  int i=imap_get(&kbix,name,-1); if(i>=0) return i;
  GROW(KB,nkb,ckb); memset(&KB[nkb],0,sizeof(KBs)); KB[nkb].name=name; KB[nkb].base=-1; KB[nkb].subj=-1; imap_put(&kbix,name,nkb); return nkb++;
}
static int kb_fresh(T name){   /* Python KB[key]={...}: replace (or create) the entry; name-keyed caches survive */
  int i=imap_get(&kbix,name,-1); if(i<0) return kb_new(name);
  KBs o=KB[i]; memset(&KB[i],0,sizeof(KBs)); KBs *k=&KB[i]; k->name=name; k->base=-1; k->subj=-1;
  k->m_ok=o.m_ok; k->m_ix=o.m_ix; k->m_keys=o.m_keys; k->m_val=o.m_val; k->m_n=o.m_n; k->m_cap=o.m_cap;
  k->d_ok=o.d_ok; k->d_ix=o.d_ix; k->d_keys=o.d_keys; k->kbref=o.kbref; return i;
}
static void fact_set(KBs *k, T key, T nm, double s, double c){
  int i=imap_get(&k->fix,key,-1);
  if(i<0){ GROW(k->f,k->nf,k->cf); i=k->nf++; imap_put(&k->fix,key,i); }
  k->f[i].key=key; k->f[i].nm=nm; k->f[i].s=s; k->f[i].c=c;
}
static Fact *fact_get(KBs *k, T key){ int i=imap_get(&k->fix,key,-1); return i<0?NULL:&k->f[i]; }
static void rule_push(KBs *k, Rule *r){ GROW(k->r,k->nr,k->cr); k->r[k->nr++]=r; }
static void br_push(KBs *k, T p, double s, double c){ GROW(k->br,k->nbr,k->cbr); k->br[k->nbr].pat=p; k->br[k->nbr].s=s; k->br[k->nbr].c=c; k->nbr++; }
static void kb_copy_facts(KBs *dst, KBs *src){ for(int i=0;i<src->nf;i++) fact_set(dst,src->f[i].key,src->f[i].nm,src->f[i].s,src->f[i].c); }
/* tests */
typedef struct { int kb; T kbname; T pat; char *exp; T bud; } Test;
static Test *tests; static int ntests, ctests;
/* UNSUPPORTED lines: a set of strings, emitted sorted */
static char **uns; static int nuns, cuns;
static void unsup(const char *s){ for(int i=0;i<nuns;i++) if(!strcmp(uns[i],s)) return; GROW(uns,nuns,cuns); uns[nuns++]=XS(s); }
/* DEFS: top-level (= (f ..) body) definitions, by head symbol: count + first (head, body) */
static IMap defix; static int *defn; static T *defh, *defb; static int ndef, cdef, cdef2, cdef3;
/* ---- symbols ---- */
static T s_compileadd, s_colon, s_impl, s_and, s_or, s_exists, s_kex, s_eres, s_stv, s_ctv, s_inh, s_ecl, s_eslot, s_sbr, s_spc, s_query, s_collapse, s_test, s_member, s_not, s_dx, s_hyp,
  s_scbr, s_cbr, s_eq, s_compute, s_foldall, s_arrow, s_mapsto, s_plus, s_minus, s_times, s_noteq, s_true, s_false, s_fcpu, s_contract, s_ivandor;
static T SY(const char *s){ return cpx_sym(s,strlen(s)); }
static void syms(void){
  s_compileadd=SY("compileadd"); s_colon=SY(":"); s_impl=SY("Implication"); s_and=SY("And"); s_or=SY("Or"); s_exists=SY("Exists");
  s_kex=SY("KnownExistential"); s_eres=SY("ExistentialResidual"); s_stv=SY("STV"); s_ctv=SY("CTV"); s_inh=SY("Inheritance");
  s_ecl=SY("ExistentialClaim"); s_eslot=SY("exists-slot"); s_sbr=SY("set-base-rate"); s_spc=SY("set-concept-prior-confidence");
  s_query=SY("query"); s_collapse=SY("collapse"); s_test=SY("test"); s_member=SY("Member"); s_not=SY("Not"); s_dx=SY("$x"); s_hyp=SY("HYP*");
  s_scbr=SY("store-computed-base-rate!"); s_cbr=SY("clear-base-rate"); s_eq=SY("="); s_compute=SY("Compute"); s_foldall=SY("FoldAll");
  s_arrow=SY("->"); s_mapsto=SY("|->"); s_plus=SY("+"); s_minus=SY("-"); s_times=SY("*"); s_noteq=SY("NotEqual"); s_true=SY("True");
  s_false=SY("False"); s_fcpu=SY("foldall-cpu"); s_contract=SY("cettapack-contract"); s_ivandor=SY("interval-andor");
}
static double fl(T t){ return strtod(cpx_name(t),NULL); }   /* Python float(str) for plain decimal tokens */
static T head0(T t){ return cpx_is_tup(t)&&cpx_len(t)>0 ? cpx_at(t,0) : -1; }
static T tup2(T a, T b){ T x[2]={a,b}; return cpx_tup(x,2); }
static T tup3(T a, T b, T c){ T x[3]={a,b,c}; return cpx_tup(x,3); }
static int is_inh3(T a){ return cpx_is_tup(a)&&cpx_len(a)==3&&cpx_at(a,0)==s_inh; }
static int is_and_fact(T a){ return cpx_is_tup(a)&&cpx_len(a)>2&&cpx_at(a,0)==s_and; }
static int hypnm(T nm){ return !strncmp(cpx_name(nm),"hyp",3); }
/* ---- sub / match ---- */
#define NB 32
typedef struct { T v[NB]; T x[NB]; int n; } Bind;
static T bget(const Bind *b, T v){ for(int i=0;i<b->n;i++) if(b->v[i]==v) return b->x[i]; return -1; }
static T sub(T x, const Bind *b){
  if(cpx_isv(x)){ T y=bget(b,x); return y<0?x:y; }
  if(!cpx_is_tup(x)) return x;
  int n=cpx_len(x); T tmp[64]; T *ys=n<=64?tmp:XM(n*sizeof(T)); int ch=0;
  for(int i=0;i<n;i++){ ys[i]=sub(cpx_at(x,i),b); ch|=ys[i]!=cpx_at(x,i); }
  T r=ch?cpx_tup(ys,n):x; if(ys!=tmp) XF(ys); return r;
}
static int match(T p, T g, Bind *b){      /* 1 and extends b, or 0 (b may be partially extended: callers copy) */
  if(cpx_isv(p)){ T y=bget(b,p); if(y>=0) return y==g; if(b->n==NB) abort(); b->v[b->n]=p; b->x[b->n]=g; b->n++; return 1; }
  if(cpx_is_tup(p)){
    if(!cpx_is_tup(g)||cpx_len(p)!=cpx_len(g)) return 0;
    for(int i=0;i<cpx_len(p);i++) if(!match(cpx_at(p,i),cpx_at(g,i),b)) return 0;
    return 1;
  }
  return p==g;
}
static int match0(T p, T g){ Bind b; b.n=0; return match(p,g,&b); }
static int unify_any(T x, T y){
  if(cpx_isv(x)||cpx_isv(y)) return 1;
  if(cpx_is_tup(x)&&cpx_is_tup(y)){ if(cpx_len(x)!=cpx_len(y)) return 0; for(int i=0;i<cpx_len(x);i++) if(!unify_any(cpx_at(x,i),cpx_at(y,i))) return 0; return 1; }
  return x==y;
}
static int is_compute(T x){ int n=cpx_len(x); return cpx_is_tup(x)&&(n==4||n==5)&&cpx_at(x,0)==s_compute&&cpx_is_tup(cpx_at(x,2))&&(n==4||cpx_at(x,3)==s_arrow); }
static int is_fold(T x){ return cpx_is_tup(x)&&cpx_len(x)==7&&cpx_at(x,0)==s_foldall&&cpx_at(x,5)==s_arrow; }
static int is_fcpu(T x){ return cpx_is_tup(x)&&cpx_len(x)>=1&&cpx_at(x,0)==s_fcpu; }
/* ---- program -> KBs, tests ---- */
static void S2(Buf *b, T t){ b->n=0; buf_put(b,"",0); cpx_S(b,t); }
static void stv2(T tv, double *o){ o[0]=fl(cpx_at(tv,1)); o[1]=fl(cpx_at(tv,2)); }
static void test_push(int kb, T kbname, T pat, const char *exp, T bud){
  GROW(tests,ntests,ctests); tests[ntests].kb=kb; tests[ntests].kbname=kbname; tests[ntests].pat=pat; tests[ntests].exp=XS(exp); tests[ntests].bud=bud; ntests++;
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
/* Python repr() of a parsed term (str or nested tuple of str) */
static void py_repr_term(Buf *b, T t){
  if(!cpx_is_tup(t)){ const char *s=cpx_name(t); char q=(strchr(s,'\'')&&!strchr(s,'"'))?'"':'\''; buf_put(b,&q,1);
    for(;*s;s++){ if(*s=='\\'||*s==q) buf_put(b,"\\",1); buf_put(b,s,1); } buf_put(b,&q,1); return; }
  int n=cpx_len(t); buf_puts(b,"("); for(int i=0;i<n;i++){ if(i) buf_puts(b,", "); py_repr_term(b,cpx_at(t,i)); } if(n==1) buf_puts(b,","); buf_puts(b,")"); }
/* Python '%s' % x for x a str or tuple */
static void py_str_term(Buf *b, T t){ if(!cpx_is_tup(t)) buf_puts(b,cpx_name(t)); else py_repr_term(b,t); }
static const char *kbstr(T t, Buf *b){ b->n=0; buf_put(b,"",0); py_str_term(b,t); return b->p; }
/* p2a step 0: every query form sees the KB at its own position: "<kb>@q<i>" with a copy of facts, rules, base rates,
   prior confidence, stored computed base rates, generation (kb, gen) and drop count. mk=0 (collapse/test): an unknown
   KB stays unknown. Mirrors export_kb3.py snap(). */
static int any_rule(KBs *k, int fold);
static void *SPOOL_ts; static int SPOOL_n; static int *SPOOL_a;   /* p4c: the last sorted query pool */
static int snap(T kbname, int mk, T *keyp){
  if(!mk && imap_get(&kbix,kbname,-1)<0){ *keyp=kbname; return -1; }
  int k0=kb_new(kbname); Buf kb_={0}; kbstr(kbname,&kb_); char t[32]; snprintf(t,sizeof t,"@q%d",ntests); buf_puts(&kb_,t);
  T key=SY(kb_.p); buf_free(&kb_);
  int ks=kb_new(key); KBs *d=&KB[ks], *s=&KB[k0];
  /* p4c (CPX_SNAP_SHARE; opt-in in p4c, default on since p4d, CPX_SNAP_SHARE=0 for the old path): a snapshot taken when nothing changed since the source's previous snapshot (same
     generation, prior confidence and drop count; every other mutation bumps gen) and with no Compute/FoldAll rule shares
     the previous snapshot's facts, rules, base rates and, in the ground loop, its grounding. Neither is mutated after
     creation, so the export is byte-identical; it removes the per-query copy + re-grounding (quadratic in a family
     whose queries all follow the KB). */
  if(SNAPSH && s->lastsnap1 && !any_rule(s,0)){ KBs *j=&KB[s->lastsnap1-1];
    if(j->gen==s->gen && j->drop==s->drop && j->pc==(s->has_pc?s->pc:1e-06)){
      d->f=j->f; d->nf=j->nf; d->cf=j->cf; d->fix=j->fix; d->r=j->r; d->nr=j->nr; d->cr=j->cr; d->br=j->br; d->nbr=j->nbr; d->cbr=j->cbr;
      d->pc=j->pc; d->has_pc=1; d->scbr=j->scbr; d->genk=2; d->genkb=kbname; d->gen=s->gen; d->drop=s->drop;
      d->alias1=s->lastsnap1; *keyp=key; return ks; } }
  if(SNAPSH) s->lastsnap1=ks+1;
  kb_copy_facts(d,s); for(int i=0;i<s->nr;i++) rule_push(d,s->r[i]); for(int i=0;i<s->nbr;i++) br_push(d,s->br[i].pat,s->br[i].s,s->br[i].c);
  d->pc=s->has_pc?s->pc:1e-06; d->has_pc=1; for(int i=0;i<s->scbr.n;i++) ivec_push(&d->scbr,s->scbr.a[i]);
  d->genk=2; d->genkb=kbname; d->gen=s->gen; d->drop=s->drop; *keyp=key; return ks;
}
static Rule *rule_new(void){ Rule *r=XC(sizeof(Rule)); r->xvars=r->xbody=-1; return r; }
static void rule_flags(Rule *r){ for(int i=0;i<r->np;i++){ if(is_fold(r->parts[i])) r->fold=1; if(is_compute(r->parts[i])||is_fold(r->parts[i])) r->comp=1; } }
static void load_program(T *top, int ntop){
  Buf b={0}, e={0};
  for(int fi=0;fi<ntop;fi++){ T f=top[fi]; if(cpx_len(f)==2&&cpx_at(f,0)==s_contract&&cpx_at(f,1)==s_ivandor) IV=1; }
  for(int fi=0;fi<ntop;fi++){
    T f=top[fi]; int n=cpx_len(f); if(n==0) continue; T f0=cpx_at(f,0);
    if(f0==s_compileadd && n==3 && cpx_is_tup(cpx_at(f,2)) && head0(cpx_at(f,2))==s_colon){
      int ki=kb_new(cpx_at(f,1)); KB[ki].gen++; T c=cpx_at(f,2); T nm=cpx_at(c,1), body=cpx_at(c,2), tv=cpx_at(c,3);
      if(cpx_is_tup(nm)){ S2(&b,nm); nm=SY(b.p); }
      if(cpx_is_tup(body) && head0(body)==s_impl){
        Rule *r=rule_new(); T ant=cpx_at(body,1); r->nm=nm; r->ant=ant;
        if(head0(tv)==s_ctv){ r->has_ctv=1; stv2(cpx_at(tv,1),r->P); stv2(cpx_at(tv,2),r->N); }
        if(head0(tv)==s_stv){ r->has_stv=1; stv2(tv,r->sv); }
        T a0=head0(ant); int kind=a0==s_and?K_AND:a0==s_or?K_OR:a0==s_exists?K_EX:a0==s_kex?K_KEX:a0==s_eres?K_ERES:K_ONE; r->kind=kind;
        if(kind==K_KEX||kind==K_ERES){ T a2=cpx_at(ant,2); r->xvars=cpx_at(ant,1); r->xbody=a2;
          if(head0(a2)==s_and){ r->np=cpx_len(a2)-1; r->parts=XM((r->np+1)*sizeof(T)); for(int i=0;i<r->np;i++) r->parts[i]=cpx_at(a2,i+1); }
          else { r->np=1; r->parts=XM(sizeof(T)); r->parts[0]=a2; } }
        else if(kind==K_AND||kind==K_OR){ r->np=cpx_len(ant)-1; r->parts=XM((r->np+1)*sizeof(T)); for(int i=0;i<r->np;i++) r->parts[i]=cpx_at(ant,i+1); }
        else { r->np=1; r->parts=XM(sizeof(T)); r->parts[0]= kind==K_EX?cpx_at(ant,2):ant; }
        T h=cpx_at(body,2);
        if(head0(h)==s_exists){ Bind bb; bb.n=0; T vs=cpx_at(h,1); char num[16];
          for(int i=0;i<cpx_len(vs);i++){ snprintf(num,sizeof num,"%d",i); bb.v[bb.n]=cpx_at(vs,i); bb.x[bb.n]=tup2(s_eslot,SY(num)); bb.n++; }
          h=tup2(s_ecl,sub(cpx_at(h,2),&bb)); }
        r->head=h; rule_flags(r); rule_push(&KB[ki],r);
      } else if(head0(tv)==s_stv && !cpx_hasv(body)){ double v[2]; stv2(tv,v); fact_set(&KB[ki],body,nm,v[0],v[1]); }
      else { S2(&b,body); char t[100]; snprintf(t,sizeof t,"compileadd-shape %.60s",b.p); unsup(t); KB[ki].drop++; }
    } else if(f0==s_sbr){ int ki=kb_new(cpx_at(f,1)); double v[2]; stv2(cpx_at(f,3),v); br_push(&KB[ki],cpx_at(f,2),v[0],v[1]); KB[ki].gen++; }
    else if(f0==s_scbr && n>=3){ int ki=kb_new(cpx_at(f,1)); ivec_push(&KB[ki].scbr,cpx_at(f,2)); KB[ki].gen++; }
    else if(f0==s_cbr && n==3){ int ki=kb_new(cpx_at(f,1)); KBs *k=&KB[ki]; int w=0; for(int i=0;i<k->nbr;i++) if(k->br[i].pat!=cpx_at(f,2)) k->br[w++]=k->br[i]; k->nbr=w; k->gen++; }
    else if(f0==s_spc){ int ki=kb_new(cpx_at(f,1)); KB[ki].pc=fl(cpx_at(f,2)); KB[ki].has_pc=1; }
    else if(f0==s_query && n==4 && cpx_is_tup(cpx_at(f,3)) && head0(cpx_at(f,3))==s_colon){
      T key; int ks=snap(cpx_at(f,2),1,&key); test_push(ks,key,cpx_at(cpx_at(f,3),2),"['from-r1-stdout']",cpx_at(f,1));
    } else if(f0==s_collapse && n==2 && head0(cpx_at(f,1))==s_query && cpx_len(cpx_at(f,1))==4 && head0(cpx_at(cpx_at(f,1),3))==s_colon){
      T q=cpx_at(f,1), key; int ks=snap(cpx_at(q,2),0,&key); test_push(ks,key,cpx_at(cpx_at(q,3),2),"[]",cpx_at(q,1));
    } else if(f0==s_test && n>1 && cpx_is_tup(cpx_at(f,1)) && (head0(cpx_at(f,1))==s_query || (head0(cpx_at(f,1))==s_collapse && head0(cpx_at(cpx_at(f,1),1))==s_query))){
      T q=head0(cpx_at(f,1))==s_query?cpx_at(f,1):cpx_at(cpx_at(f,1),1); S2(&b,cpx_at(f,2)); e.n=0; stv_findall(b.p,&e);
      T key; int ks=snap(cpx_at(q,2),0,&key); test_push(ks,key,cpx_at(cpx_at(q,3),2),e.p,cpx_at(q,1));
    } else if(f0==s_eq && n==3 && cpx_is_tup(cpx_at(f,1)) && cpx_len(cpx_at(f,1)) && !cpx_is_tup(cpx_at(cpx_at(f,1),0))){
      T h=cpx_at(f,1), hn=cpx_at(h,0); int i=imap_get(&defix,hn,-1);
      if(i<0){ GROW(defn,ndef,cdef); GROW(defh,ndef,cdef2); GROW(defb,ndef,cdef3); i=ndef++; defn[i]=0; defh[i]=h; defb[i]=cpx_at(f,2); imap_put(&defix,hn,i); }
      defn[i]++;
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
  if(!is_inh3(t)) return none;
  KBs *k=&KB[bk]; OSet subj={0}, con={0};
  for(int i=0;i<k->nf;i++){ T a=k->f[i].key; if(is_inh3(a)) oset_add(&subj,cpx_at(a,1)); }
  for(int i=0;i<k->nf;i++){ T a=k->f[i].key; if(is_inh3(a)){ oset_add(&con,cpx_at(a,1)); oset_add(&con,cpx_at(a,2)); } }
  for(int i=0;i<k->nf;i++){ T a=k->f[i].key; if(cpx_is_tup(a)&&cpx_len(a)==3&&cpx_at(a,0)==s_member) oset_add(&con,cpx_at(a,2)); }
  TV2 r=none;
  if(oset_has(&con,cpx_at(t,2))){
    TV2 prior={1,1.0/con.n, k->has_pc?k->pc:1e-06}; double m=1.0/subj.n, w=0.0, ms=0.0; int nch=0;
    for(int i=0;i<k->nf;i++){ T a=k->f[i].key; if(is_inh3(a)&&cpx_at(a,2)==cpx_at(t,2)){ double mass=(m*1.0)*k->f[i].c; w=w+(k->f[i].s*mass); ms=ms+mass; nch++; } }
    if(!nch) r=prior; else { TV2 b2={1,w/ms,(1.0<ms?1.0:ms)}; r=pymerge(prior,b2); }
  }
  oset_free(&subj); oset_free(&con); return r;
}
static TV2 fold_br(int bk, T t){
  int i=pmap_get(&fbmemo,bk,t,-1); if(i>=0) return fbv[i];
  TV2 r=fold_br_(bk,t); GROW(fbv,nfbv,cfbv); fbv[nfbv]=r; pmap_put(&fbmemo,bk,t,nfbv++); return r;
}
static int kbase(int kb){ return KB[kb].base<0?kb:KB[kb].base; }
/* = export_kb3.py br_prov: cpu for a set-base-rate or prior-only base rate, (foldall-proof n1 n2 ..) for a member fold */
static void br_prov(int kb, T t, Buf *o){
  KBs *k=&KB[kb];
  for(int i=0;i<k->nbr;i++) if(match0(k->br[i].pat,t)){ buf_puts(o,"cpu"); return; }
  if(!is_inh3(t)){ buf_puts(o,"cpu"); return; }
  KBs *bk=&KB[kbase(kb)]; int n=0;
  for(int i=0;i<bk->nf;i++){ T a=bk->f[i].key; if(is_inh3(a)&&cpx_at(a,2)==cpx_at(t,2)){
      buf_puts(o,n?" ":"(foldall-proof "); buf_puts(o,cpx_name(bk->f[i].nm)); n++; } }
  buf_puts(o,n?")":"cpu");
}
static TV2 br(int kb, T t){
  KBs *k=&KB[kb];
  if(t<0){ for(int i=0;i<k->nbr;i++) if(cpx_isv(k->br[i].pat)){ TV2 r={1,k->br[i].s,k->br[i].c}; return r; }
    TV2 none={0,0,0}; return none; }   /* Python br(kb,None): only a bare-variable pattern matches; fold_br(None) is None */
  for(int i=0;i<k->nbr;i++) if(match0(k->br[i].pat,t)){ TV2 r={1,k->br[i].s,k->br[i].c}; return r; }
  return fold_br(kbase(kb),t);
}
/* ---- candidate index over a pool (lists keep pool order); rebuilt for every new pool ---- */
typedef struct { PMap m1, m2; IVec *L; int nL, cL; const int *pool; int npool; } Ix;
static Ix IX;
static int ix_list(PMap *m, int a, int b){ int i=pmap_get(m,a,b,-1); if(i>=0) return i; GROW(IX.L,IX.nL,IX.cL); memset(&IX.L[IX.nL],0,sizeof(IVec)); pmap_put(m,a,b,IX.nL); return IX.nL++; }
static void ix_build(const int *pool0, int n){   /* IX owns a copy of the pool (Python _IX holds the list) */
  for(int i=0;i<IX.nL;i++) XF(IX.L[i].a);
  int *pool=XM((n+1)*sizeof(int)); if(n) memcpy(pool,pool0,n*sizeof(int)); XF((void*)IX.pool);
  IX.nL=0; pmap_clear(&IX.m1); pmap_clear(&IX.m2); IX.pool=pool; IX.npool=n;
  for(int j=0;j<n;j++){ T a=pool[j]; if(!cpx_is_tup(a)||!cpx_len(a)||cpx_isv(cpx_at(a,0))) continue; int L=cpx_len(a); T h=cpx_at(a,0);
    { int li=ix_list(&IX.m1,h,L); ivec_push(&IX.L[li],a); }
    for(int i=1;i<L;i++){ T c=cpx_at(a,i); if(cpx_is_tup(c)) continue; int li=ix_list(&IX.m2,tup2(h,c),L*256+i); ivec_push(&IX.L[li],a); } }
}
static const int EMPTY[1]={0};
static const int *cands(T p, int *n){
  if(cpx_is_tup(p)&&cpx_len(p)&&!cpx_isv(cpx_at(p,0))){
    int L=cpx_len(p); T h=cpx_at(p,0); int i=pmap_get(&IX.m1,h,L,-1); const int *best=i<0?EMPTY:IX.L[i].a; int bn=i<0?0:IX.L[i].n;
    for(int k=1;k<L&&bn;k++){ T c=cpx_at(p,k); if(cpx_is_tup(c)||cpx_isv(c)) continue; int j=pmap_get(&IX.m2,tup2(h,c),L*256+k,-1);
      int ln=j<0?0:IX.L[j].n; if(ln<bn){ bn=ln; best=j<0?EMPTY:IX.L[j].a; } }
    *n=bn; return best;
  }
  *n=IX.npool; return IX.pool;
}
/* ---- P7 numbers: num() / fmtnum() ---- */
typedef struct { int k; __int128 i; double f; } Num;   /* k: 0 not a number, 1 int, 2 float */
static int isdg(char c){ return c>='0'&&c<='9'; }
static int re_int(const char *s){ if(*s=='-') s++; if(!isdg(*s)) return 0; while(isdg(*s)) s++; return *s==0; }
static int re_flt(const char *s){ if(*s=='-') s++; if(!isdg(*s)) return 0; while(isdg(*s)) s++; if(*s++!='.') return 0; if(!isdg(*s)) return 0; while(isdg(*s)) s++;
  if(*s=='e'){ s++; if(*s=='-'||*s=='+') s++; if(!isdg(*s)) return 0; while(isdg(*s)) s++; } return *s==0; }
static void i128s(char *o, __int128 v){ char t[48]; int n=0, neg=v<0; unsigned __int128 u=neg?-(unsigned __int128)v:(unsigned __int128)v;
  do{ t[n++]='0'+(int)(u%10); u/=10; }while(u); if(neg) *o++='-'; while(n) *o++=t[--n]; *o=0; }
static Num num(T t){
  Num r={0,0,0}; if(cpx_is_tup(t)) return r; const char *s=cpx_name(t);
  if(re_int(s)){ const char *p=s; int neg=*p=='-'; if(neg) p++; __int128 v=0; for(;*p;p++) v=v*10+(*p-'0'); r.k=1; r.i=neg?-v:v; return r; }
  if(re_flt(s)){ double v=strtod(s,NULL); char t2[40]; py_repr_double(t2,v); if(strcmp(t2,s)){ mb0(); mbs("p7-a non-canonical number "); mbs(s); raise_(); } r.k=2; r.f=v; return r; }
  return r;
}
static T fmtnum(Num v){
  char t[64];
  if(v.k==1){ i128s(t,v.i); return SY(t); }
  double x=v.f, ax=fabs(x);
  if(isnan(x)||isinf(x)||!(x==0.0||(1e-4<=ax&&ax<1e15))){ mb0(); mbs("p7-a float "); mbf(x); mbs(" outside the printable range"); raise_(); }
  py_repr_double(t,x); return SY(t);
}
static double nd(Num a){ return a.k==1?(double)a.i:a.f; }
static T compute_val(T x, const Bind *b){
  T f=cpx_at(x,1), args=sub(cpx_at(x,2),b);
  if(!(f==s_plus||f==s_minus||f==s_times||f==s_noteq)){ mb0(); mbs("p7-a builtin "); mbt(f); mbs(" not whitelisted"); raise_(); }
  if(cpx_hasv(args)||cpx_len(args)!=2){ mb0(); mbs("p7-a compute arguments "); mbt(args); raise_(); }
  T a0=cpx_at(args,0), a1=cpx_at(args,1);
  if(f==s_noteq){
    Num na={0,0,0}, nb={0,0,0}; if(!cpx_is_tup(a0)) na=num(a0); if(!cpx_is_tup(a1)) nb=num(a1);
    if(na.k&&nb.k&&na.k!=nb.k){ mb0(); mbs("p7-a NotEqual int/float "); mbt(args); raise_(); }
    return a0!=a1?s_true:s_false;
  }
  Num a=num(a0), c=num(a1);
  if(!a.k||!c.k){ mb0(); mbs("p7-a non-numeric arguments "); mbt(args); raise_(); }
  Num r={0,0,0};
  if(a.k==1&&c.k==1){ r.k=1; r.i= f==s_plus?a.i+c.i:(f==s_minus?a.i-c.i:a.i*c.i); }
  else { double p=nd(a), q=nd(c); r.k=2; r.f= f==s_plus?p+q:(f==s_minus?p-q:p*q); }
  return fmtnum(r);
}
static int compute_bind(T x, Bind *b){
  T o=cpx_at(x,cpx_len(x)-1);
  if(cpx_at(x,1)==s_noteq && cpx_hasv(sub(o,b))){ mb0(); mbs("p7-a NotEqual with an unbound result"); raise_(); }
  T v=compute_val(x,b); return match(o,v,b);
}
/* exact grain: sum(|Fraction(x)|) * max denominator < 2^53 (ints and doubles, exact) */
typedef struct { int z; unsigned long long m; int e; } Dy;   /* |x| = m * 2^e, m odd (z: x == 0) */
static Dy dy_of(double x){ Dy d={0,0,0}; if(x==0.0){ d.z=1; return d; } int e; double fr=frexp(fabs(x),&e); unsigned long long m=(unsigned long long)ldexp(fr,53); e-=53;
  while(!(m&1)){ m>>=1; e++; } d.m=m; d.e=e; return d; }
static int exact_grain_d(const double *xs, int n){
  int dmax=0; for(int i=0;i<n;i++){ Dy d=dy_of(xs[i]); if(!d.z&&-d.e>dmax) dmax=-d.e; }
  unsigned __int128 sum=0, lim=(unsigned __int128)1<<53;
  for(int i=0;i<n;i++){ Dy d=dy_of(xs[i]); if(d.z) continue; int sh=d.e+dmax; if(sh>=60) return 0; sum+=(unsigned __int128)d.m<<sh; if(sum>=lim) return 0; }
  return 1;
}
static int exact_grain_n(const Num *xs, int n){
  int dmax=0; for(int i=0;i<n;i++) if(xs[i].k==2){ Dy d=dy_of(xs[i].f); if(!d.z&&-d.e>dmax) dmax=-d.e; }
  unsigned __int128 sum=0, lim=(unsigned __int128)1<<53;
  for(int i=0;i<n;i++){
    if(xs[i].k==1){ if(!xs[i].i) continue; unsigned __int128 u=xs[i].i<0?-(unsigned __int128)xs[i].i:(unsigned __int128)xs[i].i; if(dmax>=60||u>=lim) return 0; sum+=u<<dmax; if(sum>=lim) return 0; continue; }
    Dy d=dy_of(xs[i].f); if(d.z) continue; int sh=d.e+dmax; if(sh>=60) return 0; sum+=(unsigned __int128)d.m<<sh; if(sum>=lim) return 0; }
  return 1;
}
/* ---- joins: semi-naive, same enumeration order as the naive nested loop; P7 Compute parts bind their result ---- */
typedef void (*JoinCb)(const Bind *b, void *ctx);
static int JSTOP;   /* set by a callback: joins stops enumerating (a Python generator abandoned after its first yield) */
static void joins(const T *body, int nb, const Bind *b, const OSet *delta, int hn, JoinCb cb, void *ctx){
  if(JSTOP) return;
  if(!nb){ cb(b,ctx); return; }
  if(P7_ON && is_compute(body[0])){
    if(nb==1 && !hn) return;
    Bind b2=*b; if(compute_bind(body[0],&b2)) joins(body+1,nb-1,&b2,delta,hn,cb,ctx); return;
  }
  int last=nb==1, n; T p=sub(body[0],b); const int *cs=cands(p,&n);
  for(int j=0;j<n&&!JSTOP;j++){ T a=cs[j]; int nw=hn||(delta&&oset_has(delta,a));
    if(last&&!nw) continue;
    Bind nb2=*b; if(match(body[0],a,&nb2)) joins(body+1,nb-1,&nb2,delta,nw,cb,ctx); }
}
/* ---- TV formulas, bit-exact with tvf3.h / pln_kernel3.c (export_kb3.py t_*) ---- */
typedef struct { double s, c; } TV;
static double t_mn(double a, double b){ return a<b?a:b; }
static double t_mx(double a, double b){ return a>b?a:b; }
static double t_iclip(double s){ return t_mx(0.000001,t_mn(0.999999,s)); }
static double t_c2n(double c){ return (c*800)/(1-t_mn(c,0.9999)); }
static double t_ivar(double s, double c){ double cs=t_iclip(s); return (cs*(1.0-cs))/(t_c2n(c)+1.0); }
static double t_cfv(double s, double V){
  if(V<=0.0) return 0.9999;
  double cs=t_iclip(s), maxvar=cs*(1.0-cs), v=t_mn(V,maxvar), nB=maxvar/v-1.0; return t_mx(0.000001,nB/(nB+800.0));
}
static double t_mpc(double as, double ac, double bsa, double bca, double bsn, double bcn){
  double Va=t_ivar(bsa,bca), Vna=t_ivar(bsn,bcn), Vz=t_ivar(as,ac), sB=(bsa*as)+(bsn*(1.0-as));
  double VarsB=((as*as)*Va)+((((1.0-as)*(1.0-as))*Vna)+((((bsa-bsn)*(bsa-bsn))*Vz)+(Vz*(Va+Vna))));
  return t_cfv(sB,VarsB);
}
static TV t_MP(TV a, TV P, TV N){ TV r={(P.s*a.s)+(N.s*(1-a.s)), t_mpc(a.s,a.c,P.s,P.c,N.s,N.c)}; return r; }
static double t_pc(double s1, double V1, double s2, double V2, double sB){ return t_cfv(sB,(V1*V2)+((V1*(s2*s2))+((s1*s1)*V2))); }
static TV t_and(TV i, TV a){ TV r={i.s*a.s, (i.c<=0.0||a.c<=0.0)?0.0:t_pc(i.s,t_ivar(i.s,i.c),a.s,t_ivar(a.s,a.c),i.s*a.s)}; return r; }
static TV t_merge(TV a, TV b){
  double n1=t_c2n(a.c), n2=t_c2n(b.c), c=n1+n2; TV r;
  if(c<=0.0){ r.s=(a.s+b.s)/2; r.c=0.0; return r; }
  r.s=((a.s*n1)+(b.s*n2))/c; r.c=c/(c+800); return r;
}
static TV t_or(TV i, TV a){ double s=(i.s+a.s)-(i.s*a.s); TV r={s, (i.c<=0.0||a.c<=0.0)?0.0:t_pc(1.0-i.s,t_ivar(i.s,i.c),1.0-a.s,t_ivar(a.s,a.c),s)}; return r; }
static TV t_hneg(TV a, TV b, TV i){ TV r={a.s>=1.0?b.s:t_mx(0.0,t_mn(1.0,(b.s-(a.s*i.s))/(1.0-a.s))), 0.25*t_mn(a.c,t_mn(b.c,i.c))}; return r; }
static int t_invc(double sa, double sb, double sab){ if(sa<=0.0||sb<=0.0) return 0; return (t_mx(0.0,((sa+sb)-1.0)/sa)<=sab)&&(sab<=t_mn(1.0,sb/sa)); }
static double t_rv(double p, double Vp, double sa, double Vsa, double q, double Vq){ double d1=sa/q, d2=p/q, d3=(p*sa)/(q*q); return ((d1*d1)*Vp)+(((d2*d2)*Vsa)+((d3*d3)*Vq)); }
static int t_INV(TV a, TV b, TV ip, TV *P, TV *N){   /* 0 = None */
  if(b.s<=0.0||b.s>=1.0){ P->s=P->c=N->s=N->c=0.0; return 1; }
  if(a.s>0.0 && !t_invc(a.s,b.s,ip.s)) return 0;
  double Va=t_ivar(ip.s,ip.c), Vsa=t_ivar(a.s,a.c), Vsb=t_ivar(b.s,b.c);
  double sp=t_mn(1.0,(ip.s*a.s)/b.s), sn=t_mn(1.0,((1.0-ip.s)*a.s)/(1.0-b.s));
  P->s=sp; P->c=t_cfv(sp,t_rv(ip.s,Va,a.s,Vsa,b.s,Vsb)); N->s=sn; N->c=t_cfv(sn,t_rv(1.0-ip.s,Va,a.s,Vsa,1.0-b.s,Vsb)); return 1;
}
static TV t_orproj(TV e, TV d){
  TV r={0.0,0.0}; if(d.s>=1.0) return r;
  double den=1.0-d.s, su=t_mn(1.0,t_mx(0.0,(e.s-d.s)/den)), Ve=t_ivar(e.s,e.c), Vd=t_ivar(d.s,d.c), den2=den*den, sl=(1.0-e.s)/den2;
  double Vu=(Ve/den2)+((sl*sl)*Vd); r.s=su; r.c=(e.c<=0.0||d.c<=0.0)?0.0:t_cfv(su,Vu); return r;
}
static TV t_marg(TV a){ double n=a.s*t_c2n(a.c); TV r={a.s, n/(n+800.0)}; return r; }
static TV t_andproj(TV ab, TV a){ TV r={0.0,0.0}; if(a.s==0.0) return r; r.s=t_mn(1.0,ab.s/a.s); r.c=t_mn(ab.c,a.c); return r; }
static int tv_eq(TV a, TV b){ return a.s==b.s&&a.c==b.c; }
/* ---- grounding ---- */
static int p9_pat(T t){ return P9 && !(cpx_is_tup(t)&&cpx_len(t)&&cpx_at(t,0)==s_inh); }
static int inv_rates_ok(int kb, Rule *r, T ga, T a){
  int oa=br(kb,ga).ok, ob=br(kb,a).ok;
  if(oa&&ob) return 1;
  if(!(r->has_ctv&&r->kind==K_ONE)) return 0;
  return (oa||p9_pat(r->ant))&&(ob||p9_pat(r->head));
}
typedef struct { int kb; Rule *r; DM *D; OSet *atoms; PMap *seen_mp; int *ch; IVec cj; } GCtx;
static void cb_mp(const Bind *b, void *vc){
  GCtx *g=vc; Rule *r=g->r; int n=r->np, hv=0; T tmp[64]; T *gbv=n<=64?tmp:XM(n*sizeof(T));
  for(int i=0;i<n;i++){ gbv[i]=sub(r->parts[i],b); hv|=cpx_hasv(gbv[i]); }
  T h=sub(r->head,b); if(cpx_hasv(h)||hv){ if(gbv!=tmp) XF(gbv); return; }
  T gbt=cpx_tup(gbv,n); if(pmap_get(g->seen_mp,r->nm,gbt,0)){ if(gbv!=tmp) XF(gbv); return; } pmap_put(g->seen_mp,r->nm,gbt,1);
  Der *d=der_push(dm_at(g->D,h)); d->kind=DK_MP; d->r=r; for(int i=0;i<n;i++) ivec_push(&d->gb,gbv[i]); d->ga=sub(r->ant,b);
  oset_add(g->atoms,h); *g->ch=1; if(gbv!=tmp) XF(gbv);
}
static void cb_cj(const Bind *b, void *vc){
  GCtx *g=vc; T cc=sub(g->r->xbody,b); if(cpx_hasv(cc)) return;
  for(int i=0;i<g->cj.n;i++) if(g->cj.a[i]==cc) return; ivec_push(&g->cj,cc);
}
static int cj_key(KBs *k, T cc){
  int m=-1, big=1000000000;
  if(head0(cc)==s_and){ for(int i=1;i<cpx_len(cc);i++){ int x=imap_get(&k->fix,cpx_at(cc,i),-1); x=x<0?big:x; if(x>m) m=x; } }
  else { int x=imap_get(&k->fix,cc,-1); m=x<0?big:x; }
  return m;
}
static int rule_mine(const Der *d, const Rule *r){ return d->kind!=DK_PROJ && d->kind!=DK_MII && d->r && d->r->nm==r->nm; }
static void add_p5_conj(KBs *k, OSet *atoms){
  if(!P5) return;
  for(int i=0;i<k->nf;i++){ T a=k->f[i].key; if(is_and_fact(a)&&!hypnm(k->f[i].nm)) for(int j=1;j<cpx_len(a);j++) if(!cpx_hasv(cpx_at(a,j))) oset_add(atoms,cpx_at(a,j)); }
}
/* ground_base(kb, D0 (consumed; NULL = {}), rules): export_kb3.py ground_base */
static void ground_base(int kb, DM *D0, Rule **rules, int nrules){
  DM D; if(D0) D=*D0; else memset(&D,0,sizeof D);
  OSet atoms={0}; KBs *k=&KB[kb];
  for(int i=0;i<k->nf;i++) oset_add(&atoms,k->f[i].key);
  add_p5_conj(k,&atoms);
  for(int i=0;i<D.keys.n;i++) oset_add(&atoms,D.keys.a[i]);
  PMap seen_mp={0}, seen_inv={0}, seen_proj={0}; OSet prev={0};
  for(int it=0;it<30;it++){
    int ch=0, npool=atoms.n; int *pool=XM((npool+1)*sizeof(int)); if(npool) memcpy(pool,atoms.a,npool*sizeof(int));
    OSet delta={0}; for(int i=0;i<npool;i++) if(!oset_has(&prev,pool[i])) oset_add(&delta,pool[i]);
    oset_free(&prev); for(int i=0;i<npool;i++) oset_add(&prev,pool[i]);
    ix_build(pool,npool); k=&KB[kb];
    for(int ri=0;ri<nrules;ri++){ Rule *r=rules[ri];
      if(r->kind==K_KEX||r->kind==K_ERES){
        GCtx g={kb,r,&D,&atoms,&seen_mp,&ch,{0}}; Bind b0; b0.n=0;
        joins(r->parts,r->np,&b0,NULL,1,cb_cj,&g);
        int n=g.cj.n; int *key=XM((n+1)*sizeof(int)); for(int i=0;i<n;i++) key[i]=cj_key(k,g.cj.a[i]);
        for(int i=1;i<n;i++){ int x=g.cj.a[i], kx=key[i], j=i-1; while(j>=0&&key[j]>kx){ g.cj.a[j+1]=g.cj.a[j]; key[j+1]=key[j]; j--; } g.cj.a[j+1]=x; key[j+1]=kx; }
        XF(key);
        IVec gb={0};
        if(r->kind==K_ERES){ Bind bb; bb.n=0; char num[16];
          for(int i=0;i<cpx_len(r->xvars);i++){ snprintf(num,sizeof num,"%d",i); bb.v[bb.n]=cpx_at(r->xvars,i); bb.x[bb.n]=tup2(s_eslot,SY(num)); bb.n++; }
          ivec_push(&gb,tup2(s_ecl,sub(r->xbody,&bb))); }
        for(int i=0;i<n;i++) ivec_push(&gb,g.cj.a[i]); XF(g.cj.a);
        T h=r->head; DerList *L=dm_get(&D,h); int oi=-1;
        if(L) for(int i=0;i<L->n;i++) if(rule_mine(&L->d[i],r)){ oi=i; break; }
        int dk=r->kind==K_KEX?DK_KEX:DK_ERES;
        if(oi<0){ Der *d=der_push(dm_at(&D,h)); d->kind=dk; d->r=r; d->gb=gb; oset_add(&atoms,h); ch=1; }
        else { Der *o=&L->d[oi]; int same=o->gb.n==gb.n && (!gb.n || !memcmp(o->gb.a,gb.a,gb.n*sizeof(int)));
          if(!same){ int w=0; for(int i=0;i<L->n;i++){ if(rule_mine(&L->d[i],r)) continue; L->d[w++]=L->d[i]; } L->n=w;
            Der *d=der_push(L); d->kind=dk; d->r=r; d->gb=gb; ch=1; }
          else XF(gb.a); }
        continue;
      }
      if(r->kind==K_EX){ int n; const int *cs=cands(r->parts[0],&n);
        for(int j=0;j<n;j++){ T a=cs[j]; if(!oset_has(&delta,a)) continue; Bind b; b.n=0; if(!match(r->parts[0],a,&b)) continue;
          T h=sub(r->head,&b); if(cpx_hasv(h)) continue;
          DerList *L=dm_get(&D,h); Der *e=NULL; if(L) for(int i=0;i<L->n;i++) if(L->d[i].kind==DK_EX&&L->d[i].r->nm==r->nm){ e=&L->d[i]; break; }
          if(!e){ Der *d=der_push(dm_at(&D,h)); d->kind=DK_EX; d->r=r; ivec_push(&d->gb,a); oset_add(&atoms,h); ch=1; }
          else { int has=0; for(int i=0;i<e->gb.n;i++) if(e->gb.a[i]==a){ has=1; break; } if(!has){ ivec_push(&e->gb,a); ch=1; } } }
        continue; }
      { GCtx g={kb,r,&D,&atoms,&seen_mp,&ch,{0}}; Bind b0; b0.n=0; joins(r->parts,r->np,&b0,&delta,0,cb_mp,&g); }
      if(r->kind==K_ONE||r->kind==K_OR){ int n; const int *cs=cands(r->head,&n);
        for(int j=0;j<n;j++){ T a=cs[j]; if(!oset_has(&delta,a)) continue; Bind b; b.n=0; if(!match(r->head,a,&b)) continue;
          T ga=sub(r->ant,&b); if(cpx_hasv(ga)||pmap_get(&seen_inv,r->nm,a,0)) continue;
          if(!inv_rates_ok(kb,r,ga,a)) continue;
          pmap_put(&seen_inv,r->nm,a,1); Der *d=der_push(dm_at(&D,ga)); d->kind=DK_INV; d->r=r; ivec_push(&d->gb,a); d->ga=ga; oset_add(&atoms,ga); ch=1; } }
    }
    for(int j=0;j<npool;j++){ T o=pool[j]; if(!(cpx_is_tup(o)&&cpx_len(o)==3&&cpx_at(o,0)==s_or)) continue;
      for(int i=0;i<2;i++){ T x=cpx_at(o,1+i), y=cpx_at(o,2-i);
        if(oset_has(&atoms,y)&&!pmap_get(&seen_proj,o,i,0)){ pmap_put(&seen_proj,o,i,1); Der *d=der_push(dm_at(&D,x)); d->kind=DK_PROJ; d->ri=i; ivec_push(&d->gb,o); ivec_push(&d->gb,y); oset_add(&atoms,x); ch=1; } } }
    oset_free(&delta); XF(pool);
    if(!ch) break;
  }
  oset_free(&prev); pmap_clear(&seen_mp); pmap_clear(&seen_inv); pmap_clear(&seen_proj);
  k=&KB[kb]; k->der=D; k->at=atoms;
}
/* ---- P5 caches over a KB (export_kb3.py margs / dand), keyed by KB name ---- */
static KBs *margs(int kb){
  KBs *k=&KB[kb];
  if(!k->m_ok){ k->m_ok=1;
    for(int i=0;i<k->nf;i++){ T a=k->f[i].key; if(!(is_and_fact(a)&&!hypnm(k->f[i].nm))) continue;
      for(int j=1;j<cpx_len(a);j++){ T x=cpx_at(a,j); int ix=imap_get(&k->m_ix,x,-1);
        if(ix<0){ GROW(k->m_val,k->m_n,k->m_cap); ix=k->m_n++; memset(&k->m_val[ix],0,sizeof(IVec)); imap_put(&k->m_ix,x,ix); ivec_push(&k->m_keys,x); }
        ivec_push(&k->m_val[ix],a); ivec_push(&k->m_val[ix],j-1); } } }
  return k;
}
static IVec *margs_get(int kb, T x){ KBs *k=margs(kb); int i=imap_get(&k->m_ix,x,-1); return i<0?NULL:&k->m_val[i]; }
static KBs *dand(int kb){
  KBs *k=&KB[kb];
  if(!k->d_ok){ k->d_ok=1;
    for(int i=0;i<k->at.n;i++){ T x=k->at.a[i]; if(!is_and_fact(x)) continue; Fact *F=fact_get(k,x); if(F&&!hypnm(F->nm)) continue;
      for(int j=1;j<cpx_len(x);j++){ T y=cpx_at(x,j); int c=imap_get(&k->d_ix,y,0); if(!c) ivec_push(&k->d_keys,y); imap_put(&k->d_ix,y,c+1); } } }
  return k;
}
static int dand_has(int kb, T x){ return imap_get(&dand(kb)->d_ix,x,0)>0; }
/* ---- P7 (c): FoldAll, stratified after the closure of the non-fold rules ---- */
static int fold_fn(T fn){
  if(cpx_is_tup(fn)&&cpx_len(fn)==3&&cpx_at(fn,0)==s_mapsto&&cpx_is_tup(cpx_at(fn,1))&&cpx_len(cpx_at(fn,1))==2){
    T v0=cpx_at(cpx_at(fn,1),0), v1=cpx_at(cpx_at(fn,1),1);
    if(cpx_isv(v0)&&cpx_isv(v1)&&v0!=v1&&(cpx_at(fn,2)==tup3(s_plus,v0,v1)||cpx_at(fn,2)==tup3(s_plus,v1,v0))) return 1; }
  if(!cpx_is_tup(fn)){ int i=imap_get(&defix,fn,-1);
    if(i>=0&&defn[i]==1){ T h=defh[i], body=defb[i];
      if(cpx_len(h)==3&&cpx_isv(cpx_at(h,1))&&cpx_isv(cpx_at(h,2))&&cpx_at(h,1)!=cpx_at(h,2)&&body==cpx_at(h,1)) return 2; } }
  mb0(); mbs("p7-c fold function "); mbt(fn); mbs(" not whitelisted"); raise_();
}
typedef struct { T h; Rule *r; T gbt; IVec els; } Out;
typedef struct { Out *a; int n, cap; } Outs;
/* FOLDG[(kb, S(pat))] (p2c): the element tuples a fold counted, last evaluation wins */
static PMap foldg; static IVec *fgv; static int nfgv, cfgv;
typedef struct { int kb; T pat2; T *conj; int nconj; T var; T b_var; IVec vals; IVec used; IVec sols; } FCtx;
static void cb_fold(const Bind *sb, void *vc){
  FCtx *c=vc; KBs *k=&KB[c->kb]; T tmp[64]; T *inst=c->nconj<=64?tmp:XM(c->nconj*sizeof(T));
  for(int i=0;i<c->nconj;i++){ T a2=sub(c->conj[i],sb); inst[i]=a2;
    if(cpx_hasv(a2)){ mb0(); mbs("p7-c unbound fold element "); mbt(a2); raise_(); }
    DerList *ds=dm_get(&k->der,a2); int nd2=ds?ds->n:0; int npf=(fact_get(k,a2)?1:0)+nd2, bad=npf!=1;
    for(int j=0;j<nd2;j++) if(ds->d[j].kind!=DK_MP) bad=1;
    if(bad){ mb0(); mbs("p7-c fold element with "); mbi(npf); mbs(" proofs: "); mbt(a2); raise_(); }
    ivec_push(&c->used,a2); }
  ivec_push(&c->sols,cpx_tup(inst,c->nconj)); if(inst!=tmp) XF(inst);
  ivec_push(&c->vals,sub(c->b_var,sb));
}
typedef struct { Outs *res; Rule *r; } ECtx;
static void fold_joins(const T *body, int nb, const Bind *b, int kb, IVec *gb, IVec *els, ECtx *ec);
static void fold_done(const Bind *b, IVec *gb, IVec *els, ECtx *ec){
  T h=sub(ec->r->head,b);
  if(cpx_hasv(h)){ mb0(); mbs("p7-c unbound fold result "); mbt(h); raise_(); }
  Outs *o=ec->res; GROW(o->a,o->n,o->cap); Out *x=&o->a[o->n++]; x->h=h; x->r=ec->r; x->gbt=cpx_tup(gb->a,gb->n); memset(&x->els,0,sizeof(IVec));
  for(int i=0;i<els->n;i++) ivec_push(&x->els,els->a[i]);
}
static void fold_joins(const T *body, int nb, const Bind *b, int kb, IVec *gb, IVec *els, ECtx *ec){
  if(!nb){ fold_done(b,gb,els,ec); return; }
  T p=body[0];
  if(is_compute(p)){
    Bind nb2=*b; if(compute_bind(p,&nb2)){ ivec_push(gb,sub(p,&nb2)); fold_joins(body+1,nb-1,&nb2,kb,gb,els,ec); gb->n--; }
    return; }
  if(is_fold(p)){
    T pat=cpx_at(p,1), var=cpx_at(p,2), init=cpx_at(p,3), fn=cpx_at(p,4), res=cpx_at(p,6); T pat2=sub(pat,b); int fk=fold_fn(fn);
    int nconj; T *conj;
    if(cpx_is_tup(pat2)&&cpx_at(pat2,0)==s_and&&cpx_len(pat2)>2){ nconj=cpx_len(pat2)-1; conj=XM(nconj*sizeof(T)); for(int i=0;i<nconj;i++) conj[i]=cpx_at(pat2,i+1); }
    else { nconj=1; conj=XM(sizeof(T)); conj[0]=pat2; }
    if(P5){ KBs *mk=margs(kb); for(int i=0;i<nconj;i++) for(int j=0;j<mk->m_keys.n;j++) if(unify_any(conj[i],mk->m_keys.a[j])){ mb0(); mbs("p7-c fold over marginal projections "); mbt(pat2); raise_(); } }
    FCtx fc; memset(&fc,0,sizeof fc); fc.kb=kb; fc.pat2=pat2; fc.conj=conj; fc.nconj=nconj; fc.var=var; fc.b_var=sub(var,b);
    Bind e0; e0.n=0; joins(conj,nconj,&e0,NULL,1,cb_fold,&fc);
    T tot;
    if(fk==1){
      Num acc=num(init); int nv=fc.vals.n; Num *xs=XM((nv+1)*sizeof(Num)); int bad=!acc.k, anyf=acc.k==2;
      for(int i=0;i<nv;i++){ xs[i]=num(fc.vals.a[i]); if(!xs[i].k) bad=1; if(xs[i].k==2) anyf=1; }
      if(bad){ mb0(); mbs("p7-c non-numeric fold over "); mbt(pat2); raise_(); }
      if(anyf){ Num *all=XM((nv+2)*sizeof(Num)); all[0]=acc; for(int i=0;i<nv;i++) all[i+1]=xs[i];
        if(!exact_grain_n(all,nv+1)){ mb0(); mbs("p7-c float fold order "); mbt(pat2); raise_(); } XF(all); }
      for(int i=0;i<nv;i++){ if(acc.k==1&&xs[i].k==1) acc.i=acc.i+xs[i].i; else { double s=nd(acc)+nd(xs[i]); acc.k=2; acc.f=s; } }
      tot=fmtnum(acc); XF(xs);
    } else {
      if(cpx_is_tup(init)){ mb0(); mbs("p7-c fold init "); mbt(init); raise_(); }
      tot=init;
    }
    Bind nb2=*b; int ok=match(res,tot,&nb2);
    if(P2C){ Buf sb={0}; cpx_S(&sb,pat2); T ps=SY(sb.p); buf_free(&sb); int i=pmap_get(&foldg,kb,ps,-1);
      if(i<0){ GROW(fgv,nfgv,cfgv); i=nfgv++; memset(&fgv[i],0,sizeof(IVec)); pmap_put(&foldg,kb,ps,i); }
      fgv[i].n=0; for(int j=0;j<fc.sols.n;j++) ivec_push(&fgv[i],fc.sols.a[j]); }
    if(ok){ Buf sb={0}; cpx_S(&sb,pat2); ivec_push(gb,tup2(s_fcpu,SY(sb.p))); buf_free(&sb);
      int ne=els->n; for(int i=0;i<fc.used.n;i++) ivec_push(els,fc.used.a[i]);
      fold_joins(body+1,nb-1,&nb2,kb,gb,els,ec); gb->n--; els->n=ne; }
    XF(conj); XF(fc.vals.a); XF(fc.used.a); XF(fc.sols.a);
    return; }
  int n; T sp=sub(p,b); const int *cs=cands(sp,&n);
  for(int j=0;j<n;j++){ T a=cs[j]; Bind nb2=*b; if(match(p,a,&nb2)){ ivec_push(gb,a); fold_joins(body+1,nb-1,&nb2,kb,gb,els,ec); gb->n--; } }
}
static void eval_folds(int kb, Rule **FR, int nFR, Outs *res){
  KBs *k=&KB[kb]; int np=k->at.n; int *pool=XM((np+1)*sizeof(int)); if(np) memcpy(pool,k->at.a,np*sizeof(int)); ix_build(pool,np);
  memset(res,0,sizeof *res);
  for(int i=0;i<nFR;i++){ ECtx ec={res,FR[i]}; IVec gb={0}, els={0}; Bind b0; b0.n=0; fold_joins(FR[i]->parts,FR[i]->np,&b0,kb,&gb,&els,&ec); XF(gb.a); XF(els.a); }
  /* pool stays alive until the next ix_build (IX points into it) */
}
static int scmp(const void *x, const void *y){ return strcmp(*(char*const*)x,*(char*const*)y); }
static char **outs_key(Outs *o){
  char **ks=XM((o->n+1)*sizeof(char*)); Buf b={0};
  for(int i=0;i<o->n;i++){ b.n=0; buf_put(&b,"",0); cpx_S(&b,o->a[i].h); buf_put(&b,"\x01",1); buf_puts(&b,cpx_name(o->a[i].r->nm)); buf_put(&b,"\x01",1); cpx_S(&b,o->a[i].gbt); ks[i]=XS(b.p); }
  buf_free(&b); if(o->n) qsort(ks,o->n,sizeof(char*),scmp); return ks;
}
static int outs_same(Outs *a, Outs *b){
  if(a->n!=b->n) return 0; char **x=outs_key(a), **y=outs_key(b); int eq=1;
  for(int i=0;i<a->n&&eq;i++) if(strcmp(x[i],y[i])) eq=0;
  for(int i=0;i<a->n;i++){ XF(x[i]); XF(y[i]); } XF(x); XF(y); return eq;
}
/* p2c item 5 (stratified ground_fold), = export_kb3.py fold_feeds / fold_reads / fold_splice / subseq */
static void cb_stop(const Bind *b, void *vc){ (void)b; (void)vc; JSTOP=1; }
static T fold_item(const Out *o){ return tup3(o->h,o->r->nm,o->gbt); }
static int is_or_head(T h){ return cpx_is_tup(h)&&cpx_len(h)>=1&&cpx_at(h,0)==s_or; }
static int fold_feeds(int kb, Rule **BR, int nBR, const IVec *heads, OSet *An){
  (void)kb; IVec nw={0}, old={0};
  for(int i=0;i<heads->n;i++){ if(oset_has(An,heads->a[i])) ivec_push(&old,heads->a[i]); else ivec_push(&nw,heads->a[i]); }
  for(int q=0;q<old.n;q++){ T h=old.a[q];
    for(int i=0;i<nBR;i++){ Rule *r=BR[i];
      for(int p=0;p<r->np;p++) if(unify_any(r->parts[p],h)) return 1;
      if((r->kind==K_ONE||r->kind==K_OR)&&unify_any(r->head,h)) return 1; }
    if(is_or_head(h)) return 1; }
  if(!nw.n) return 0;
  int np=An->n+nw.n; int *pool=XM((np+1)*sizeof(int)); if(An->n) memcpy(pool,An->a,An->n*sizeof(int)); memcpy(pool+An->n,nw.a,nw.n*sizeof(int));
  OSet delta={0}; for(int i=0;i<nw.n;i++) oset_add(&delta,nw.a[i]);
  for(int i=0;i<nw.n;i++) if(is_or_head(nw.a[i])) return 1;
  for(int i=0;i<An->n;i++){ T o=An->a[i]; if(is_or_head(o)&&cpx_len(o)==3&&(oset_has(&delta,cpx_at(o,1))||oset_has(&delta,cpx_at(o,2)))) return 1; }
  ix_build(pool,np);
  for(int i=0;i<nBR;i++){ Rule *r=BR[i];
    if(r->kind==K_KEX||r->kind==K_ERES){ for(int p=0;p<r->np;p++) for(int q=0;q<nw.n;q++) if(unify_any(r->parts[p],nw.a[q])) return 1; continue; }
    if(r->kind==K_EX){ for(int q=0;q<nw.n;q++) if(match0(r->parts[0],nw.a[q])) return 1; continue; }
    JSTOP=0; Bind b0; b0.n=0; joins(r->parts,r->np,&b0,&delta,0,cb_stop,NULL);
    if(JSTOP){ JSTOP=0; return 1; }
    if(r->kind==K_ONE||r->kind==K_OR) for(int q=0;q<nw.n;q++) if(match0(r->head,nw.a[q])) return 1; }
  return 0;
}
static int reads_any(T q, const IVec *heads){ for(int j=0;j<heads->n;j++) if(unify_any(q,heads->a[j])) return 1; return 0; }
static int fold_reads(Rule **FR, int nFR, const IVec *heads){
  for(int i=0;i<nFR;i++){ Rule *r=FR[i];
    for(int p=0;p<r->np;p++){ T x=r->parts[p]; if(is_compute(x)) continue;
      if(is_fold(x)){ T pat=cpx_at(x,1);
        if(cpx_is_tup(pat)&&head0(pat)==s_and&&cpx_len(pat)>2){ for(int q=1;q<cpx_len(pat);q++) if(reads_any(cpx_at(pat,q),heads)) return 1; }
        else if(reads_any(pat,heads)) return 1; }
      else if(reads_any(x,heads)) return 1; } }
  return 0;
}
static void seed_der(DM *D, Out *o){ Der *d=der_push(dm_at(D,o->h)); d->kind=DK_MP; d->r=o->r; for(int i=0;i<cpx_len(o->gbt);i++) ivec_push(&d->gb,cpx_at(o->gbt,i)); d->ga=-1; }
static void fold_splice(int kb, DM *D0, Outs *G, Outs *seed, DM *Dg, OSet *Ag){
  KBs *k=&KB[kb]; IMap ng={0};
  for(int i=0;i<G->n;i++) imap_put(&ng,G->a[i].h,imap_get(&ng,G->a[i].h,0)+1);
  DM D; dm_copy(&D,D0);
  for(int i=0;i<seed->n;i++) seed_der(&D,&seed->a[i]);
  IVec head={0}; for(int i=0;i<D.keys.n;i++) ivec_push(&head,D.keys.a[i]);
  for(int i=0;i<Dg->keys.n;i++){ T h=Dg->keys.a[i]; DerList *v=dm_get(Dg,h); DerList *z=D0?dm_get(D0,h):NULL;
    int skip=(z?z->n:0)+imap_get(&ng,h,0); DerList *t=dm_at(&D,h);
    for(int j=skip;j<v->n;j++){ Der tmp; der_copy(&tmp,&v->d[j]); *der_push(t)=tmp; } }
  OSet atoms={0}; for(int i=0;i<k->nf;i++) oset_add(&atoms,k->f[i].key);
  add_p5_conj(k,&atoms);
  for(int i=0;i<head.n;i++) oset_add(&atoms,head.a[i]);
  for(int i=0;i<Ag->n;i++) oset_add(&atoms,Ag->a[i]);
  k->der=D; k->at=atoms; XF(head.a); imap_free(&ng);
}
static int subseq(Outs *G, Outs *seed){
  int j=0; for(int i=0;i<G->n;i++){ T x=fold_item(&G->a[i]); while(j<seed->n&&fold_item(&seed->a[j])!=x) j++; if(j==seed->n) return 0; j++; } return 1;
}
static PMap FOLDW;   /* (kb, head) -> work measure */
static void ground_fold(int kb, DM *D0){
  KBs *k=&KB[kb]; int nFR=0, nBR=0; Rule **FR=XM((k->nr+1)*sizeof(Rule*)), **BRr=XM((k->nr+1)*sizeof(Rule*));
  for(int i=0;i<k->nr;i++){ if(k->r[i]->fold) FR[nFR++]=k->r[i]; else BRr[nBR++]=k->r[i]; }
  Outs outs={0}, nw={0}; int done=0;
  if(!FOLD_STRAT){
    for(int rnd=0;rnd<nFR+2;rnd++){
      DM D; dm_copy(&D,D0); for(int i=0;i<outs.n;i++) seed_der(&D,&outs.a[i]);
      ground_base(kb,&D,BRr,nBR); eval_folds(kb,FR,nFR,&nw);
      if(outs_same(&nw,&outs)){ outs=nw; done=1; break; }
      outs=nw;
    }
    if(!done){ mb0(); mbs("p7-c fold values reach no fixpoint (cyclic folds)"); raise_(); }
  } else {
    Outs G={0}; int haveG=0; DM Dg; OSet Ag; memset(&Dg,0,sizeof Dg); memset(&Ag,0,sizeof Ag); OSet cur={0};
    for(int rnd=0;rnd<nFR+2;rnd++){
      Outs seed=outs;
      if(haveG&&subseq(&G,&seed)){
        OSet gi={0}; for(int i=0;i<G.n;i++) oset_add(&gi,fold_item(&G.a[i]));
        IVec heads={0}; for(int i=0;i<seed.n;i++) if(!oset_has(&gi,fold_item(&seed.a[i]))) ivec_push(&heads,seed.a[i].h);
        if(!fold_feeds(kb,BRr,nBR,&heads,&Ag)){
          fold_splice(kb,D0,&G,&seed,&Dg,&Ag);
          IVec rh={0}; for(int i=0;i<seed.n;i++) if(!oset_has(&cur,fold_item(&seed.a[i]))) ivec_push(&rh,seed.a[i].h);
          if(fold_reads(FR,nFR,&rh)) eval_folds(kb,FR,nFR,&nw); else nw=outs;
          oset_free(&cur); for(int i=0;i<seed.n;i++) oset_add(&cur,fold_item(&seed.a[i]));
          if(outs_same(&nw,&outs)){ outs=nw; done=1; break; }
          outs=nw; continue;
        }
      }
      DM D; dm_copy(&D,D0); for(int i=0;i<seed.n;i++) seed_der(&D,&seed.a[i]);
      ground_base(kb,&D,BRr,nBR); G=seed; haveG=1; Dg=KB[kb].der; Ag=KB[kb].at;
      oset_free(&cur); for(int i=0;i<seed.n;i++) oset_add(&cur,fold_item(&seed.a[i]));
      eval_folds(kb,FR,nFR,&nw);
      if(outs_same(&nw,&outs)){ outs=nw; done=1; break; }
      outs=nw;
    }
    if(!done){ mb0(); mbs("p7-c fold values reach no fixpoint (cyclic folds)"); raise_(); }
  }
  k=&KB[kb];
  /* cycle check: no fold may count an element whose derivation uses that fold's own result */
  OSet fnm={0}; for(int i=0;i<nFR;i++) oset_add(&fnm,FR[i]->nm);
  int nw64=(fnm.n+63)/64; if(!nw64) nw64=1;
  IMap FEix={0}; IVec *FEv=NULL; int nFE=0, cFE=0;
  for(int i=0;i<outs.n;i++){ Out *o=&outs.a[i]; T key=tup3(o->h,o->r->nm,o->gbt); int j=imap_get(&FEix,key,-1);
    if(j<0){ GROW(FEv,nFE,cFE); j=nFE++; memset(&FEv[j],0,sizeof(IVec)); imap_put(&FEix,key,j); }
    for(int q=0;q<o->els.n;q++) ivec_push(&FEv[j],o->els.a[q]); }
  IMap FDix={0}; unsigned long long *FDb=NULL; int nFD=0, cFD=0;
  unsigned long long *s=XM(nw64*8);
  #define FDGET(a) (imap_get(&FDix,(a),-1))
  int ch=1;
  while(ch){ ch=0;
    for(int ai=0;ai<k->der.keys.n;ai++){ T a=k->der.keys.a[ai]; DerList *ds=dm_get(&k->der,a); int fa=FDGET(a);
      if(fa>=0) memcpy(s,FDb+(size_t)fa*nw64,nw64*8); else memset(s,0,nw64*8);
      for(int di=0;di<ds->n;di++){ Der *d=&ds->d[di];
        if(d->kind==DK_MP&&d->r&&oset_has(&fnm,d->r->nm)){ int bi=imap_get(&fnm.ix,d->r->nm,-1); s[bi/64]|=1ULL<<(bi%64);
          T gbt=cpx_tup(d->gb.a,d->gb.n); int j=imap_get(&FEix,tup3(a,d->r->nm,gbt),-1);
          if(j>=0) for(int q=0;q<FEv[j].n;q++){ int f2=FDGET(FEv[j].a[q]); if(f2>=0) for(int w=0;w<nw64;w++) s[w]|=FDb[(size_t)f2*nw64+w]; } }
        for(int q=0;q<d->gb.n;q++){ int f2=FDGET(d->gb.a[q]); if(f2>=0) for(int w=0;w<nw64;w++) s[w]|=FDb[(size_t)f2*nw64+w]; } }
      int differ=0, nz=0; for(int w=0;w<nw64;w++){ if(s[w]) nz=1; if(fa>=0?s[w]!=FDb[(size_t)fa*nw64+w]:s[w]!=0) differ=1; }
      (void)nz;
      if(differ){ if(fa<0){ if(nFD>=cFD){ cFD=cFD?cFD*2:64; FDb=XR(FDb,(size_t)cFD*nw64*8); } fa=nFD++; imap_put(&FDix,a,fa); }
        memcpy(FDb+(size_t)fa*nw64,s,nw64*8); ch=1; } } }
  for(int i=0;i<outs.n;i++){ Out *o=&outs.a[i]; int bi=imap_get(&fnm.ix,o->r->nm,-1);
    for(int q=0;q<o->els.n;q++){ int f2=FDGET(o->els.a[q]);
      if(f2>=0&&(FDb[(size_t)f2*nw64+bi/64]>>(bi%64)&1)){ mb0(); mbs("p7-c fold-on-fold cycle through "); mbt(o->els.a[q]); raise_(); } } }
  #undef FDGET
  /* work measure for the budget floor */
  for(int i=0;i<outs.n;i++){ Out *o=&outs.a[i]; OSet seen={0}; IVec st={0}; for(int q=0;q<o->els.n;q++) ivec_push(&st,o->els.a[q]);
    while(st.n){ T a=st.a[--st.n]; if(!oset_add(&seen,a)) continue;
      DerList *ds=dm_get(&k->der,a); if(ds) for(int di=0;di<ds->n;di++) for(int q=0;q<ds->d[di].gb.n;q++){ T g2=ds->d[di].gb.a[q]; if(cpx_is_tup(g2)&&!is_fcpu(g2)) ivec_push(&st,g2); } }
    pmap_put(&FOLDW,kb,o->h,pmap_get(&FOLDW,kb,o->h,0)+seen.n); oset_free(&seen); XF(st.a); }
}
static int any_rule(KBs *k, int fold){ for(int i=0;i<k->nr;i++) if(fold?k->r[i]->fold:k->r[i]->comp) return 1; return 0; }
static void ground(int kb, DM *D0){
  if(!P7_ON||!any_rule(&KB[kb],0)){ ground_base(kb,D0,KB[kb].r,KB[kb].nr); return; }
  DM *D1=NULL; if(D0){ D1=XM(sizeof(DM)); dm_copy(D1,D0); }
  jmp_buf jb; jmp_buf *save=RJ; RJ=&jb;
  if(!setjmp(jb)){ if(any_rule(&KB[kb],1)) ground_fold(kb,D0); else ground_base(kb,D0,KB[kb].r,KB[kb].nr); RJ=save; }
  else { RJ=save; KB[kb].kbref=XS(MB.p); P7_ON=0; ground_base(kb,D1,KB[kb].r,KB[kb].nr); P7_ON=1; }
}
static int kbref_hits(int kb, T pat){
  KBs *k=&KB[kb]; IVec T2={0}; for(int i=0;i<k->nr;i++) if(k->r[i]->comp) ivec_push(&T2,k->r[i]->head);
  int ch=1;
  while(ch){ ch=0;
    for(int i=0;i<k->nr;i++){ Rule *r=k->r[i]; int in=0; for(int j=0;j<T2.n;j++) if(T2.a[j]==r->head){ in=1; break; } if(in) continue;
      int hit=0; for(int p=0;p<r->np&&!hit;p++) for(int j=0;j<T2.n&&!hit;j++) if(unify_any(r->parts[p],T2.a[j])) hit=1;
      if(hit){ ivec_push(&T2,r->head); ch=1; } } }
  int hit=0;
  if(cpx_is_tup(pat)&&cpx_len(pat)&&cpx_at(pat,0)==s_and){ for(int p=1;p<cpx_len(pat)&&!hit;p++) for(int j=0;j<T2.n&&!hit;j++) if(unify_any(cpx_at(pat,p),T2.a[j])) hit=1; }
  else for(int j=0;j<T2.n&&!hit;j++) if(unify_any(pat,T2.a[j])) hit=1;
  XF(T2.a); return hit;
}
/* ---- evidence sets: sorted unique int arrays (symbol ids of fact names and 'rule:<nm>') ---- */
typedef struct { int *a; int n; } Ev;
static int icmp(const void *x, const void *y){ int a=*(const int*)x, b=*(const int*)y; return (a>b)-(a<b); }
static Ev ev_union(const Ev *xs, int k){
  int tot=0; for(int i=0;i<k;i++) tot+=xs[i].n; Ev r={XM((tot+1)*sizeof(int)),0};
  for(int i=0;i<k;i++) for(int j=0;j<xs[i].n;j++) r.a[r.n++]=xs[i].a[j];
  if(r.n) qsort(r.a,r.n,sizeof(int),icmp);
  int w=0; for(int i=0;i<r.n;i++) if(!w||r.a[w-1]!=r.a[i]) r.a[w++]=r.a[i]; r.n=w; return r;
}
static Ev ev_u2(Ev a, Ev b){ Ev two[2]={a,b}; return ev_union(two,2); }
static Ev ev_add(Ev e, int x){ Ev one={&x,1}; return ev_u2(e,one); }
static int ev_disj(const Ev *a, const Ev *b){ int i=0,j=0; while(i<a->n&&j<b->n){ if(a->a[i]==b->a[j]) return 0; if(a->a[i]<b->a[j]) i++; else j++; } return 1; }
static int ev_sub(const Ev *a, const Ev *b){ int i=0,j=0; while(i<a->n){ while(j<b->n&&b->a[j]<a->a[i]) j++; if(j==b->n||b->a[j]!=a->a[i]) return 0; i++; j++; } return 1; }   /* a <= b */
static Ev ev_inter(const Ev *a, const Ev *b){ Ev r={XM((a->n+1)*sizeof(int)),0}; int i=0,j=0; while(i<a->n&&j<b->n){ if(a->a[i]==b->a[j]){ r.a[r.n++]=a->a[i]; i++; j++; } else if(a->a[i]<b->a[j]) i++; else j++; } return r; }
static Ev ev_facts(const Ev *a){ Ev r={XM((a->n+1)*sizeof(int)),0}; for(int i=0;i<a->n;i++) if(strncmp(cpx_name(a->a[i]),"rule:",5)) r.a[r.n++]=a->a[i]; return r; }   /* fact_ev */
/* ---- output ---- */
static Buf OUT; static int nout, cnode; static Ev *EV; static char **mpl; static size_t *LOFF;
static TV *TVCv; static char *TVCok, *N57v; static signed char *U57v; static T *JS_S; static int *JS_j, *JS_leaf;
static int new_node(const char *line, Ev e, const char *lab){
  int i=nout++; char num[16]; snprintf(num,sizeof num,"%d",i);
  if(i>=cnode){ cnode=cnode?cnode*2:1024; EV=XR(EV,cnode*sizeof(Ev)); mpl=XR(mpl,cnode*sizeof(char*)); LOFF=XR(LOFF,cnode*sizeof(size_t));
    TVCv=XR(TVCv,cnode*sizeof(TV)); TVCok=XR(TVCok,cnode); N57v=XR(N57v,cnode); U57v=XR(U57v,cnode); JS_S=XR(JS_S,cnode*sizeof(T)); JS_j=XR(JS_j,cnode*sizeof(int)); JS_leaf=XR(JS_leaf,cnode*sizeof(int)); }
  LOFF[i]=OUT.n; TVCok[i]=0; N57v[i]=0; U57v[i]=-1; JS_S[i]=-1; JS_j[i]=0; JS_leaf[i]=0;
  for(const char *p=line;*p;p++){ if(*p=='@') buf_puts(&OUT,num); else buf_put(&OUT,p,1); } buf_put(&OUT,"\n",1);
  EV[i].n=e.n; EV[i].a=XM((e.n+1)*sizeof(int)); if(e.n) memcpy(EV[i].a,e.a,e.n*sizeof(int));
  size_t L=strlen(lab)+strlen(num)+2; mpl[i]=XM(L); snprintf(mpl[i],L,"%s %s",num,lab); return i;
}
static void map_append(int i, const char *s){ size_t L0=strlen(mpl[i]), L1=strlen(s); mpl[i]=XR(mpl[i],L0+L1+1); memcpy(mpl[i]+L0,s,L1+1); }
static void map_eq(int i, T a){ Buf sa={0}; buf_puts(&sa," = "); cpx_S(&sa,a); map_append(i,sa.p); buf_free(&sa); }
static char opc(int i){ return OUT.p[LOFF[i]]; }
static void ids_join(Buf *b, const int *ch, int n){ char t[16]; for(int i=0;i<n;i++){ if(i) buf_put(b," ",1); snprintf(t,sizeof t,"%d",ch[i]); buf_puts(b,t); } }
static void fmt_nums(Buf *b, const double *v, int n){ char t[40]; for(int i=0;i<n;i++){ py_repr_double(t,v[i]); buf_put(b," ",1); buf_puts(b,t); } }
static Ev ev_of(const int *ch, int n){ Ev *es=XM((n+1)*sizeof(Ev)); for(int i=0;i<n;i++) es[i]=EV[ch[i]]; Ev e=ev_union(es,n); XF(es); return e; }
static Ev ev_name(T nm){ Ev e={XM(sizeof(int)),1}; e.a[0]=nm; return e; }
static int leaf_node(double s, double c, Ev e, const char *lab){ Buf ln={0}; double v[2]={s,c}; buf_puts(&ln,"L @"); fmt_nums(&ln,v,2); int i=new_node(ln.p,e,lab); buf_free(&ln); return i; }
/* ---- TV of a DAG node as pln_kernel3 computes it (export_kb3.py tve) ---- */
typedef struct { char *buf; char **p; int n; } Tok;   /* a DAG line split on spaces (tracked memory) */
static Tok ntok(int i){
  Tok t; size_t L=0; const char *q=OUT.p+LOFF[i]; while(q[L]&&q[L]!='\n') L++;
  t.buf=XM(L+1); memcpy(t.buf,q,L); t.buf[L]=0; t.p=XM((L/2+2)*sizeof(char*)); t.n=0;
  char *s=t.buf; while(*s){ while(*s==' ') s++; if(!*s) break; t.p[t.n++]=s; while(*s&&*s!=' ') s++; if(*s) *s++=0; } return t;
}
static void tok_free(Tok *t){ XF(t->buf); XF(t->p); }
static TV tve(int i);
static TV tve_(int i){
  Tok tk=ntok(i); char **p=tk.p; char op=p[0][0]; TV r={0,0};
  #define FL(k) strtod(p[k],NULL)
  #define CH(k) atoi(p[k])
  if(op=='L'){ r.s=FL(2); r.c=FL(3); }
  else if(op=='A'){ int k=CH(2); r=tve(CH(3)); for(int j=1;j<k;j++) r=t_and(r,tve(CH(3+j))); }
  else if(op=='O'){ int k=CH(2); r.s=0.0; r.c=1.0; for(int j=0;j<k;j++) r=t_or(r,tve(CH(3+j))); }
  else if(op=='B'){ int k=CH(2); r=tve(CH(3)); for(int j=1;j<k;j++) r=t_or(r,tve(CH(3+j))); }
  else if(op=='R'){ int k=CH(2); r=tve(CH(3)); for(int j=1;j<k;j++){ TV b=tve(CH(3+j)); r=r.c>=b.c?t_merge(r,b):t_merge(b,r); } }
  else if(op=='X'){ int k=CH(2); r=tve(CH(3)); for(int j=1;j<k;j++){ TV b=tve(CH(3+j)); if(b.c>r.c) r=b; } }
  else if(op=='M'){ TV P={FL(3),FL(4)}, N={FL(5),FL(6)}; r=t_MP(tve(CH(2)),P,N); }
  else if(op=='C'){ TV a={FL(3),FL(4)}, b={FL(5),FL(6)}, ii={FL(7),FL(8)}; r=t_MP(tve(CH(2)),ii,t_hneg(a,b,ii)); }
  else if(op=='V'||op=='W'){ TV a={FL(3),FL(4)}, b={FL(5),FL(6)}, ii={FL(7),FL(8)}, P, N;
    if(!t_INV(a,b,ii,&P,&N)){ mb0(); mbs("p5 empty inversion inside a P5 candidate"); raise_(); } r=t_MP(tve(CH(2)),P,N); }
  else if(op=='U'){ TV ii={FL(5),FL(6)}, P, N; TV a=tve(CH(3)), b=tve(CH(4));
    if(!t_INV(a,b,ii,&P,&N)){ mb0(); mbs("p5 empty inversion inside a P5 candidate"); raise_(); } r=t_MP(tve(CH(2)),P,N); }
  else if(op=='P'){ r=t_orproj(tve(CH(2)),tve(CH(3))); }
  else if(op=='F'){ int k=CH(2); double w=0.0, cs=0.0; for(int j=0;j<k;j++){ TV a=tve(CH(3+j)); w=w+(a.s*a.c); cs=cs+a.c; } r.s=w/cs; r.c=cs/(cs+800.0); }
  else if(op=='G'){ TV a=tve(CH(3)); r.s=1.0-a.s; r.c=a.c; }
  else if(op=='J'){ r=t_marg(tve(CH(3))); }
  else { mb0(); mbs("p5 unknown op "); mbs(p[0]); raise_(); }
  #undef FL
  #undef CH
  tok_free(&tk); return r;
}
static TV tve(int i){ if(TVCok[i]) return TVCv[i]; TV r=tve_(i); TVCv[i]=r; TVCok[i]=1; return r; }
static int kids(int i, IVec *o){   /* o->n=0 first; children ids in line order */
  Tok tk=ntok(i); char **p=tk.p; char op=p[0][0]; o->n=0;
  if(op=='L'){}
  else if(op=='M'||op=='C'||op=='V'||op=='W') ivec_push(o,atoi(p[2]));
  else if(op=='U'){ ivec_push(o,atoi(p[2])); ivec_push(o,atoi(p[3])); ivec_push(o,atoi(p[4])); }
  else if(op=='P'){ ivec_push(o,atoi(p[2])); ivec_push(o,atoi(p[3])); }
  else { int k=atoi(p[2]); for(int j=0;j<k;j++) ivec_push(o,atoi(p[3+j])); }
  tok_free(&tk); return o->n;
}
static int uses57(int i){
  if(U57v[i]>=0) return U57v[i];
  int r=N57v[i]?1:0; if(!r){ IVec o={0}; kids(i,&o); for(int j=0;j<o.n&&!r;j++) if(uses57(o.a[j])) r=1; XF(o.a); }
  U57v[i]=r; return r;
}
static int needs_floor(int x){
  if(!uses57(x)) return 0;
  if(opc(x)=='X'){ IVec o={0}, fr={0}; kids(x,&o); for(int j=0;j<o.n;j++) if(!uses57(o.a[j])) ivec_push(&fr,o.a[j]);
    if(fr.n){ TV r=tve(fr.a[0]); for(int j=1;j<fr.n;j++){ TV b=tve(fr.a[j]); if(b.c>r.c) r=b; } return !tv_eq(r,tve(x)); } }
  return 1;
}
/* ---- per-query state ---- */
static PMap IDS, BUSY, SRCS; static IVec *srcv; static int nsrcv, csrcv;
/* p4b cycle-cut memo (= export_kb3.py MEMO/DEP/UOF; the rule and why it is exact are stated there). Per key, the entries
   in build order (MEMO -> first, MLAST -> last, me[].nx -> next; values stored +1): D = the busy keys its construction
   cut (its own key excluded), U = the keys of the node() results its sources hang on (its own key included), both sorted
   and unique, the node, and its sources (hs=0: none recorded, the P7 cpu leaf). An entry is reused only if every key of
   D is busy and no busy key is in U. dep: one D accumulator per open node() call; uofe/uofq: node id -> its entry (+1)
   for node() results of query uofq-1; bstk: the busy keys in push order (= BUSY, which also keeps the keys of calls a
   Refuse unwound). */
typedef struct { uint64_t *a; int n, c; } U64V;
typedef struct { uint64_t *d, *u; int nd, nu; int i, nx, hs; IVec src; } MEnt;
static PMap MEMO, MLAST; static MEnt *me; static int nme, cme; static U64V *dep; static int ndep, cdep;
static int *uofe, *uofq, nuof; static U64V bstk; static int curq;   /* curq: defined with USED57 below */
static uint64_t pkey(int kb, T a){ return ((uint64_t)(uint32_t)kb<<32)|(uint32_t)a; }
static void dep_push(void);
static void dep_add(uint64_t k){ if(!ndep) dep_push(); U64V *f=&dep[ndep-1]; GROW(f->a,f->n,f->c); f->a[f->n++]=k; }
static void dep_push(void){ GROW(dep,ndep,cdep); memset(&dep[ndep],0,sizeof(U64V)); ndep++; }
static int u64cmp(const void *x, const void *y);
static void dep_reset(void){ for(int j=0;j<ndep;j++) XF(dep[j].a); ndep=0; dep_push(); }
static void memo_reset(void){ for(int j=0;j<nme;j++){ XF(me[j].d); XF(me[j].u); XF(me[j].src.a); } nme=0; pmap_clear(&MEMO); pmap_clear(&MLAST); }
static void bstk_push(uint64_t k){ GROW(bstk.a,bstk.n,bstk.c); bstk.a[bstk.n++]=k; }
static void bstk_del(uint64_t k){ for(int j=bstk.n-1;j>=0;j--) if(bstk.a[j]==k){ memmove(bstk.a+j,bstk.a+j+1,(bstk.n-j-1)*sizeof(uint64_t)); bstk.n--; return; } }
static int u64_has(const uint64_t *a, int n, uint64_t k){ int lo=0, hi=n-1; while(lo<=hi){ int m=(lo+hi)/2; if(a[m]==k) return 1; if(a[m]<k) lo=m+1; else hi=m-1; } return 0; }
static void uof_set(int i, int e){
  if(i>=nuof){ int n=nuof?nuof:64; while(n<=i) n*=2; uofe=XR(uofe,n*sizeof(int)); uofq=XR(uofq,n*sizeof(int));
    for(int j=nuof;j<n;j++) uofe[j]=uofq[j]=0; nuof=n; }
  uofe[i]=e; uofq[i]=curq+1;
}
static int kids(int i, IVec *o);
/* = export_kb3.py ukeys: the U of the node() results below node i, through nodes that are not node() results */
static void ukeys(int i, U64V *acc){
  if(i<nuof&&uofq[i]==curq+1&&uofe[i]){ MEnt *m=&me[uofe[i]-1]; for(int j=0;j<m->nu;j++){ GROW(acc->a,acc->n,acc->c); acc->a[acc->n++]=m->u[j]; } return; }
  IVec o={0}; kids(i,&o); for(int j=0;j<o.n;j++) ukeys(o.a[j],acc); XF(o.a);
}
static int u64cmp(const void *x, const void *y){ uint64_t a=*(const uint64_t*)x, b=*(const uint64_t*)y; return a<b?-1:a>b; }
/* pop the top frame: sort, unique, drop self, merge into the new top; returns the frame (caller owns a) */
static U64V dep_pop(uint64_t self){
  U64V f=dep[--ndep]; if(f.n) qsort(f.a,f.n,sizeof(uint64_t),u64cmp);
  int w=0; for(int j=0;j<f.n;j++) if(f.a[j]!=self&&(!w||f.a[w-1]!=f.a[j])) f.a[w++]=f.a[j]; f.n=w;
  for(int j=0;j<f.n;j++) dep_add(f.a[j]); return f;
}
static void memo_add(int kb, T a, const uint64_t *d, int nd, const uint64_t *u, int nu, int i, const IVec *src){
  GROW(me,nme,cme); MEnt *e=&me[nme]; memset(e,0,sizeof(MEnt)); e->nd=nd; e->nu=nu; e->i=i; e->nx=0;
  if(nd){ e->d=XM(nd*sizeof(uint64_t)); memcpy(e->d,d,nd*sizeof(uint64_t)); }
  if(nu){ e->u=XM(nu*sizeof(uint64_t)); memcpy(e->u,u,nu*sizeof(uint64_t)); }
  if(src){ e->hs=1; for(int j=0;j<src->n;j++) ivec_push(&e->src,src->a[j]); }
  int last=pmap_get(&MLAST,kb,a,0); if(last) me[last-1].nx=nme+1; else pmap_put(&MEMO,kb,a,nme+1);
  pmap_put(&MLAST,kb,a,nme+1); nme++;
}
static void srcs_set(int kb, T a, const IVec *src){
  int si=pmap_get(&SRCS,kb,a,-1); if(si<0){ GROW(srcv,nsrcv,csrcv); si=nsrcv++; memset(&srcv[si],0,sizeof(IVec)); pmap_put(&SRCS,kb,a,si); }
  srcv[si].n=0; for(int i=0;i<src->n;i++) ivec_push(&srcv[si],src->a[i]);
}
static int USED57, curq; static T *BUD;
typedef struct { int i, kb; T ps; } Cpuf; static Cpuf *CPUF; static int ncpuf, ccpuf;
static IMap FCACHE;
static int node(int kb, T a);
static void gen_key(Buf *b, KBs *k){
  if(k->genk==0) buf_puts(b,"N"); else if(k->genk==1){ char t[32]; snprintf(t,sizeof t,"I%d",k->gen); buf_puts(b,t); }
  else { buf_puts(b,"S"); py_repr_term(b,k->genkb); char t[32]; snprintf(t,sizeof t,"|%d",k->gen); buf_puts(b,t); }
}
/* order_free (P9 (b)): exact grain or the reachable-state DP over count vectors */
typedef struct { int key; double w, c; } Trip;
typedef struct { Trip *a; size_t cap, n; } TSet;
static size_t th(int k, double w, double c){ uint64_t x,y; if(w==0) w=0.0; if(c==0) c=0.0; memcpy(&x,&w,8); memcpy(&y,&c,8); uint64_t h=(uint64_t)k*0x9e3779b97f4a7c15ULL^x*0xff51afd7ed558ccdULL^(y+0x632be59bd9b4e019ULL)*0xc4ceb9fe1a85ec53ULL; return (size_t)(h^(h>>29)); }
static int ts_add(TSet *s, int k, double w, double c){
  if((s->n+1)*2>s->cap){ size_t nc=s->cap?s->cap*2:256; Trip *na=XM(nc*sizeof(Trip)); for(size_t i=0;i<nc;i++) na[i].key=-1;
    for(size_t i=0;i<s->cap;i++) if(s->a[i].key>=0){ size_t j=th(s->a[i].key,s->a[i].w,s->a[i].c)&(nc-1); while(na[j].key>=0) j=(j+1)&(nc-1); na[j]=s->a[i]; }
    XF(s->a); s->a=na; s->cap=nc; }
  size_t j=th(k,w,c)&(s->cap-1);
  while(s->a[j].key>=0){ if(s->a[j].key==k&&s->a[j].w==w&&s->a[j].c==c) return 0; j=(j+1)&(s->cap-1); }
  s->a[j].key=k; s->a[j].w=w; s->a[j].c=c; s->n++; return 1;
}
static int order_free(const TV *ft, int n){
  if(n<=1) return 1;
  double *col=XM((n+1)*8); int ok=1;
  for(int i=0;i<n;i++) col[i]=ft[i].s*ft[i].c; if(!exact_grain_d(col,n)) ok=0;
  for(int i=0;i<n;i++) col[i]=ft[i].c; if(!exact_grain_d(col,n)) ok=0;
  XF(col); if(ok) return 1;
  int nv=0; TV *vals=XM((n+1)*sizeof(TV)); int *mx=XM((n+1)*sizeof(int));
  for(int i=0;i<n;i++){ int j; for(j=0;j<nv;j++) if(tv_eq(vals[j],ft[i])) break; if(j==nv){ vals[nv]=ft[i]; mx[nv]=0; nv++; } mx[j]++; }
  /* level sets: entries (count vector as an interned tuple of int symbols) -> set of (w, c) */
  char t[16]; T *syms_=XM((n+2)*sizeof(T)); for(int i=0;i<=n;i++){ snprintf(t,sizeof t,"%d",i); syms_[i]=SY(t); }
  T *vec=XM((nv+1)*sizeof(T));
  IMap ix={0}; int ne=1; T *ekey=XM(sizeof(T)); for(int i=0;i<nv;i++) vec[i]=syms_[0]; ekey[0]=cpx_tup(vec,nv); imap_put(&ix,ekey[0],0);
  TSet cur={0}; ts_add(&cur,0,0.0,0.0); long used=1; int res=0;
  for(int tot=1;tot<=n;tot++){
    IMap nix={0}; int nne=0, cne=0; T *nkey=NULL; TSet nxt={0};
    for(size_t si=0;si<cur.cap;si++){ if(cur.a[si].key<0) continue; int e=cur.a[si].key; double w=cur.a[si].w, c=cur.a[si].c; T kt=ekey[e];
      for(int i=0;i<nv;i++){ int cnt=atoi(cpx_name(cpx_at(kt,i))); if(cnt==mx[i]) continue;
        for(int q=0;q<nv;q++) vec[q]=cpx_at(kt,q); vec[i]=syms_[cnt+1]; T k2=cpx_tup(vec,nv); int e2=imap_get(&nix,k2,-1);
        if(e2<0){ GROW(nkey,nne,cne); e2=nne++; nkey[e2]=k2; imap_put(&nix,k2,e2); }
        ts_add(&nxt,e2,w+(vals[i].s*vals[i].c),c+vals[i].c); } }
    used+=(long)nxt.n;
    imap_free(&ix); XF(cur.a); XF(ekey); ix=nix; cur=nxt; ekey=nkey; ne=nne;
    if(used>P9_DP){ res=-1; break; }
  }
  if(res==0){ for(int q=0;q<nv;q++) vec[q]=syms_[mx[q]]; T kf=cpx_tup(vec,nv); int ef=imap_get(&ix,kf,-1); long cnt=0;
    for(size_t si=0;si<cur.cap;si++) if(cur.a[si].key>=0&&cur.a[si].key==ef) cnt++; res=cnt==1; }
  else res=0;
  (void)ne; imap_free(&ix); XF(cur.a); XF(ekey); XF(vec); XF(syms_); XF(vals); XF(mx);
  return res;
}
typedef struct { TV tv; int fi; Rule *r; T q; } DV;
static int p9_side(int kb, T pat, T ga, TV2 stored, T inst, Buf *lab){
  lab->n=0; buf_put(lab,"",0);
  if(stored.ok){ Ev e0={NULL,0}; int i=leaf_node(stored.s,stored.c,e0,"cpu"); br_prov(kb,inst,lab); return i; }
  KBs *k=&KB[kb];
  if(k->drop){ mb0(); mbs("p9-e unmodelled compileadd in kb "); mbt(pat); refuse_add(); return -1; }
  for(int i=0;i<k->scbr.n;i++) if(unify_any(k->scbr.a[i],pat)){ mb0(); mbs("p9-a store-computed-base-rate "); mbt(pat); refuse_add(); return -1; }
  IVec facts={0}; for(int i=0;i<k->nf;i++){ T a=k->f[i].key; if(a!=ga&&match0(pat,a)) ivec_push(&facts,i); }
  DV *dv=NULL; int ndv=0, cdv=0;
  for(int ai=0;ai<k->at.n;ai++){ T a=k->at.a[ai]; if(a==ga||!match0(pat,a)) continue;
    DerList *ds=dm_get(&k->der,a); if(!ds) continue;
    for(int di=0;di<ds->n;di++){ Der *d=&ds->d[di]; if(d->kind==DK_INV) continue;
      if(d->kind!=DK_MP||!d->r||!d->r->has_ctv||d->gb.n!=1){ mb0(); mbs("p9-shape "); mbs(DKN[d->kind]); mbs(" "); mbt(a); refuse_add(); return -1; }
      T q=d->gb.a[0]; Fact *Fq=fact_get(k,q); DerList *dq=dm_get(&k->der,q); int anyinv=0, anynon=0;
      if(dq) for(int j=0;j<dq->n;j++){ if(dq->d[j].kind==DK_INV) anyinv=1; else anynon=1; }
      if(q==ga||(!Fq&&anyinv)) continue;
      if(!Fq||anynon){ mb0(); mbs("p9-shape premise "); mbt(q); refuse_add(); return -1; }
      TV fa={Fq->s,Fq->c}, P={d->r->P[0],d->r->P[1]}, N={d->r->N[0],d->r->N[1]};
      GROW(dv,ndv,cdv); dv[ndv].tv=t_MP(fa,P,N); dv[ndv].fi=imap_get(&k->fix,q,-1); dv[ndv].r=d->r; dv[ndv].q=q; ndv++; } }
  for(int i=1;i<ndv;i++){ DV x=dv[i]; int j=i-1; while(j>=0&&(dv[j].tv.s<x.tv.s||(dv[j].tv.s==x.tv.s&&dv[j].fi>x.fi))){ dv[j+1]=dv[j]; j--; } dv[j+1]=x; }
  for(int i=1;i<ndv;i++) if(dv[i].tv.s==dv[i-1].tv.s&&!tv_eq(dv[i].tv,dv[i-1].tv)){ mb0(); mbs("p9-b tie "); mbt(pat); refuse_add(); return -1; }
  int n=facts.n+ndv; TV *ft=XM((n+1)*sizeof(TV));
  for(int i=0;i<facts.n;i++){ ft[i].s=k->f[facts.a[i]].s; ft[i].c=k->f[facts.a[i]].c; }
  for(int i=0;i<ndv;i++) ft[facts.n+i]=dv[i].tv;
  int of=order_free(ft,n); XF(ft);
  if(!of){ mb0(); mbs("p9-b fact order "); mbt(pat); refuse_add(); return -1; }
  if(n==0){ mb0(); mbs("p9-empty "); mbt(pat); refuse_add(); return -1; }
  if(n>P9_MAX){ mb0(); mbs("p9-c size "); mbi(n); mbs(" "); mbt(pat); refuse_add(); return -1; }
  T b=BUD[curq]; long bi=-1; const char *bs=cpx_is_tup(b)?NULL:cpx_name(b);
  if(bs&&*bs){ int dig=1; for(const char *p=bs;*p;p++) if(!isdg(*p)) dig=0; if(dig) bi=strlen(bs)>17?(1L<<62):atol(bs); }
  long need=P9_BMIN>P9_BPER*n?P9_BMIN:P9_BPER*n;
  if(bi<0||bi<need){ mb0(); mbs("p9-c budget "); { Buf t={0}; py_str_term(&t,b); mbs(t.p); buf_free(&t); } mbs(" n="); mbi(n); mbs(" "); mbt(pat); refuse_add(); return -1; }
  int *ch=XM((n+1)*sizeof(int)); int nch=0; Buf nm={0}; buf_put(&nm,"",0);
  for(int i=0;i<facts.n;i++){ Fact *f=&KB[kb].f[facts.a[i]]; ch[nch++]=leaf_node(f->s,f->c,ev_name(f->nm),cpx_name(f->nm)); if(i) buf_puts(&nm," "); buf_puts(&nm,cpx_name(f->nm)); }
  for(int i=0;i<ndv;i++){ Fact *f=fact_get(&KB[kb],dv[i].q); T fnm=f->nm; int l=leaf_node(f->s,f->c,ev_name(fnm),cpx_name(fnm)); Rule *r2=dv[i].r;
    char rl[1024]; snprintf(rl,sizeof rl,"rule:%s",cpx_name(r2->nm)); Ev e=ev_add(ev_name(fnm),SY(rl));
    Buf ln={0}; char t[32]; snprintf(t,sizeof t,"M @ %d",l); buf_puts(&ln,t); double v[4]={r2->P[0],r2->P[1],r2->N[0],r2->N[1]}; fmt_nums(&ln,v,4);
    Buf lb={0}; buf_puts(&lb,"by "); buf_puts(&lb,cpx_name(r2->nm)); ch[nch++]=new_node(ln.p,e,lb.p); buf_free(&ln); buf_free(&lb);
    if(nch>1) buf_puts(&nm," "); buf_puts(&nm,"(by "); buf_puts(&nm,cpx_name(r2->nm)); buf_puts(&nm," "); buf_puts(&nm,cpx_name(fnm)); buf_puts(&nm,")"); }
  Buf ck={0}; gen_key(&ck,&KB[kb]); buf_put(&ck,"\x01",1); cpx_S(&ck,pat); T ckt=SY(ck.p); buf_free(&ck);
  int hit=imap_get(&FCACHE,ckt,0); imap_put(&FCACHE,ckt,1);
  Buf ln={0}; char t[32]; snprintf(t,sizeof t,"F @ %d ",nch); buf_puts(&ln,t); ids_join(&ln,ch,nch);
  int fx=new_node(ln.p,ev_of(ch,nch),"fold"); buf_free(&ln);
  if(hit) buf_puts(lab,"cpu"); else { buf_puts(lab,"(foldall-proof "); buf_puts(lab,nm.p); buf_puts(lab,")"); }
  buf_free(&nm); XF(ch); return fx;
}
/* ---- node ---- */
static int hasx(T x, T v){ if(x==v) return 1; if(cpx_is_tup(x)) for(int i=0;i<cpx_len(x);i++) if(hasx(cpx_at(x,i),v)) return 1; return 0; }
static T subx(T x, T v){ if(x==v) return s_hyp; if(!cpx_is_tup(x)) return x; int n=cpx_len(x); T *ys=XM((n+1)*sizeof(T)); for(int i=0;i<n;i++) ys[i]=subx(cpx_at(x,i),v); T r=cpx_tup(ys,n); XF(ys); return r; }
static const char *OPA(void){ return IV?"I":"A"; }
static const char *OPB(void){ return IV?"J":"B"; }
static const char *OPM(void){ return IV?"N":"M"; }
static void node_der(int kb, T a, Der *d, IVec *src){
  int n=d->gb.n; int *ch=XM((n+1)*sizeof(int));
  int miss=0; for(int i=0;i<n;i++){ ch[i]=node(kb,d->gb.a[i]); if(ch[i]<0) miss=1; }   /* Python builds the whole list first */
  if(miss){ XF(ch); return; }
  KBs *k=&KB[kb]; Ev e=ev_of(ch,n); Rule *r=d->r; Buf lab={0}, ln={0}; char t[64];
  if(d->kind!=DK_PROJ){ const char *rn=d->kind==DK_MII?cpx_name(d->mf.nm):cpx_name(r->nm); buf_puts(&lab,"rule:"); buf_puts(&lab,rn); e=ev_add(e,SY(lab.p)); }
  #define LAB(s) (lab.n=0, buf_put(&lab,"",0), buf_puts(&lab,(s)))
  #define DONE(x) do{ ivec_push(src,(x)); goto out; }while(0)
  if(d->kind==DK_MII){
    TV2 bb=br(kb,a); if(!bb.ok){ Buf u={0}; buf_puts(&u,"mii-no-base "); cpx_S(&u,a); unsup(u.p); buf_free(&u); goto out; }
    TV2 ba=fold_br(kbase(kb),tup3(s_inh,s_dx,k->subj)); if(!ba.ok){ ba.s=0.5; ba.c=1e-06; }
    double v[6]={ba.s,ba.c,bb.s,bb.c,d->mf.s,d->mf.c}; snprintf(t,sizeof t,"C @ %d",ch[0]); buf_puts(&ln,t); fmt_nums(&ln,v,6);
    LAB("mii "); buf_puts(&lab,cpx_name(d->mf.nm)); DONE(new_node(ln.p,e,lab.p));
  }
  int anylift=0; if(d->kind==DK_MP) for(int i=0;i<n;i++) if(imap_get(&k->lift,d->gb.a[i],0)) anylift=1;
  if(anylift){
    IVec lc={0}; for(int i=0;i<n;i++) if(imap_get(&k->lift,d->gb.a[i],0)) ivec_push(&lc,ch[i]); for(int i=0;i<n;i++) if(!imap_get(&k->lift,d->gb.a[i],0)) ivec_push(&lc,ch[i]);
    int anyh=0; for(int i=0;i<n;i++) if(!imap_get(&k->lift,d->gb.a[i],0)&&hasx(d->gb.a[i],s_hyp)) anyh=1;
    if(!anyh){ int hn=node(kb,tup3(s_inh,s_hyp,KB[kb].subj)); if(hn>=0) ivec_push(&lc,hn); }
    int x; if(lc.n==1) x=lc.a[0]; else { Buf o={0}; snprintf(t,sizeof t,"A @ %d ",lc.n); buf_puts(&o,t); ids_join(&o,lc.a,lc.n); x=new_node(o.p,e,"lift-and"); buf_free(&o); }
    double v[2]; if(r->has_ctv){ v[0]=r->P[0]; v[1]=r->P[1]; } else { v[0]=r->sv[0]; v[1]=r->sv[1]; }
    snprintf(t,sizeof t,"M @ %d",x); buf_puts(&ln,t); fmt_nums(&ln,v,2); buf_puts(&ln," 0.0 1.0");
    LAB("lift "); buf_puts(&lab,cpx_name(r->nm)); XF(lc.a); DONE(new_node(ln.p,e,lab.p));
  }
  if(d->kind==DK_KEX){ Buf o={0}; snprintf(t,sizeof t,"O @ %d ",n); buf_puts(&o,t); ids_join(&o,ch,n); int x=new_node(o.p,e,"or-fold"); buf_free(&o);
    double v[4]={r->P[0],r->P[1],r->N[0],r->N[1]}; snprintf(t,sizeof t,"M @ %d",x); buf_puts(&ln,t); fmt_nums(&ln,v,4);
    LAB("by "); buf_puts(&lab,cpx_name(r->nm)); DONE(new_node(ln.p,e,lab.p)); }
  if(d->kind==DK_ERES){ Buf o={0}; snprintf(t,sizeof t,"O @ %d ",n-1); buf_puts(&o,t); ids_join(&o,ch+1,n-1);
    int oi=new_node(o.p,ev_of(ch+1,n-1),"or-fold"); buf_free(&o); snprintf(t,sizeof t,"P @ %d %d",ch[0],oi); int p=new_node(t,e,"eres");
    double v[4]={r->P[0],r->P[1],r->N[0],r->N[1]}; snprintf(t,sizeof t,"M @ %d",p); buf_puts(&ln,t); fmt_nums(&ln,v,4);
    LAB("by "); buf_puts(&lab,cpx_name(r->nm)); DONE(new_node(ln.p,e,lab.p)); }
  if(d->kind==DK_PROJ){ snprintf(t,sizeof t,"P @ %d %d",ch[0],ch[1]); char l2[32]; snprintf(l2,sizeof l2,"proj %d",d->ri); DONE(new_node(t,e,l2)); }
  int x;
  if(d->kind==DK_EX){ Buf o={0}; snprintf(t,sizeof t,"O @ %d ",n); buf_puts(&o,t); ids_join(&o,ch,n); x=new_node(o.p,e,"or-fold"); buf_free(&o); }
  else if(n==1) x=ch[0];
  else { static const char *KN[]={"one","and","or","ex","kex","eres"}; Buf o={0}; snprintf(t,sizeof t,"%s @ %d ",r->kind==K_AND?OPA():OPB(),n); buf_puts(&o,t); ids_join(&o,ch,n); x=new_node(o.p,e,KN[r->kind]); buf_free(&o); }
  if(d->kind==DK_INV){ TV2 ba=br(kb,d->ga), bb=br(kb,d->gb.a[0]);
    if(!ba.ok||!bb.ok){
      Buf la={0}, lb={0}; int fa=p9_side(kb,r->ant,d->ga,ba,d->ga,&la); int fb=fa>=0?p9_side(kb,r->head,d->ga,bb,d->gb.a[0],&lb):-1;
      if(fa<0||fb<0){ buf_free(&la); buf_free(&lb); goto out; }
      double v[4]={r->P[0],r->P[1],r->N[0],r->N[1]}; snprintf(t,sizeof t,"U @ %d %d %d",x,fa,fb); buf_puts(&ln,t); fmt_nums(&ln,v,4);
      Ev e3[3]={e,EV[fa],EV[fb]}; Ev eu=ev_union(e3,3);
      LAB("inverted "); buf_puts(&lab,cpx_name(r->nm)); buf_puts(&lab," with "); buf_puts(&lab,la.p); buf_puts(&lab," "); buf_puts(&lab,lb.p);
      buf_free(&la); buf_free(&lb); DONE(new_node(ln.p,eu,lab.p)); }
    if(r->has_ctv){ double v[8]={ba.s,ba.c,bb.s,bb.c,r->P[0],r->P[1],r->N[0],r->N[1]}; snprintf(t,sizeof t,"V @ %d",x); buf_puts(&ln,t); fmt_nums(&ln,v,8); }
    else { double v[6]={ba.s,ba.c,bb.s,bb.c,r->sv[0],r->sv[1]}; snprintf(t,sizeof t,"W @ %d",x); buf_puts(&ln,t); fmt_nums(&ln,v,6); }
    LAB("inverted "); buf_puts(&lab,cpx_name(r->nm)); buf_puts(&lab," with "); br_prov(kb,d->ga,&lab); buf_puts(&lab," "); br_prov(kb,d->gb.a[0],&lab);
    DONE(new_node(ln.p,e,lab.p)); }
  else if(r->has_ctv){ double v[4]={r->P[0],r->P[1],r->N[0],r->N[1]}; snprintf(t,sizeof t,"%s @ %d",OPM(),x); buf_puts(&ln,t); fmt_nums(&ln,v,4); LAB("by "); buf_puts(&lab,cpx_name(r->nm)); }
  else { TV2 ba=br(kb,d->ga), bb=br(kb,a); if(!bb.ok){ bb.s=0.0; bb.c=0.0; }
    if(!ba.ok){ LAB("stv-impl-without-base-rate "); buf_puts(&lab,cpx_name(r->nm)); unsup(lab.p); goto out; }
    double v[6]={ba.s,ba.c,bb.s,bb.c,r->sv[0],r->sv[1]}; snprintf(t,sizeof t,"C @ %d",x); buf_puts(&ln,t); fmt_nums(&ln,v,6); LAB("by "); buf_puts(&lab,cpx_name(r->nm)); }
  ivec_push(src,new_node(ln.p,e,lab.p));
  out:
  #undef LAB
  #undef DONE
  buf_free(&lab); buf_free(&ln); XF(ch);
}
static void refuse_msg_tv(const char *pre, TV st, TV mg, T a){ mb0(); mbs(pre); mbtv(st.s,st.c); mbs(" != marginal "); mbtv(mg.s,mg.c); mbs(" for "); mbt(a); }
/* (marginal-proj j S_) as a source of atom a: op J over S_'s leaf. Refusals (a) and (c). */
static int p5_marginal(int kb, T a, T S_, int j){
  KBs *k=&KB[kb]; Fact *Fs=fact_get(k,S_); T nm=Fs->nm; double s=Fs->s, c=Fs->c;
  DerList *dS=dm_get(&k->der,S_);
  if(dS&&dS->n){ mb0(); mbs("p5-c rule-derived proofs of the And source "); mbt(S_); refuse_add(); return -1; }
  int no=0; T others[256]; for(int i=1;i<cpx_len(S_);i++) if(i-1!=j&&no<256) others[no++]=cpx_at(S_,i);
  int allind=no>0;
  for(int i=0;i<no&&allind;i++){ T o=others[i]; DerList *dl=dm_get(&k->der,o); int ind=fact_get(k,o)||(dl&&dl->n);
    if(!ind){ IVec *mv=margs_get(kb,o); if(mv) for(int q=0;q<mv->n;q+=2) if(mv->a[q]!=S_) ind=1; }
    if(!ind) allind=0; }
  if(allind){
    int strong=1;
    for(int i=0;i<no&&strong;i++){ T o=others[i]; DerList *dl=dm_get(&k->der,o); if(!fact_get(k,o)||(dl&&dl->n)) strong=0;
      IVec *mv=margs_get(kb,o); if(mv) for(int q=0;q<mv->n;q+=2) if(mv->a[q]!=S_) strong=0; }
    if(!strong){ mb0(); mbs("p5-a strong projection over derived evidence for "); mbt(a); refuse_add(); return -1; }
    Fact *f0=fact_get(k,others[0]); TV e={f0->s,f0->c}; for(int i=1;i<no;i++){ Fact *fo=fact_get(k,others[i]); TV x={fo->s,fo->c}; e=t_and(e,x); }
    TV sc={s,c}; TV st=t_andproj(sc,e), mg=t_marg(sc);
    if(!tv_eq(st,mg)){ refuse_msg_tv("p5-a strong projection ",st,mg,a); refuse_add(); return -1; }
  }
  int leaf=leaf_node(s,c,ev_name(nm),cpx_name(nm)); USED57=1;
  char t[64]; snprintf(t,sizeof t,"J @ 1 %d",leaf); Buf lb={0}; char jj[32]; snprintf(jj,sizeof jj,"marginal-proj %d ",j); buf_puts(&lb,jj); buf_puts(&lb,cpx_name(nm));
  int i=new_node(t,ev_name(nm),lb.p); buf_free(&lb); JS_S[i]=S_; JS_j[i]=j; JS_leaf[i]=leaf; N57v[i]=1; N57v[leaf]=1; return i;
}
static int node(int kb, T a){
  if(pmap_get(&BUSY,kb,a,0)){ dep_add(pkey(kb,a)); return -1; }
  for(int x=pmap_get(&MEMO,kb,a,0);x;x=me[x-1].nx){ MEnt *e=&me[x-1]; int ok=1;
    for(int j=0;j<e->nd&&ok;j++) if(!pmap_get(&BUSY,(int)(uint32_t)(e->d[j]>>32),(T)(uint32_t)e->d[j],0)) ok=0;
    for(int j=0;j<bstk.n&&ok;j++) if(u64_has(e->u,e->nu,bstk.a[j])) ok=0;
    if(!ok) continue;
    for(int j=0;j<e->nd;j++) dep_add(me[x-1].d[j]);
    if(e->hs) srcs_set(kb,a,&me[x-1].src);
    return me[x-1].i; }
  pmap_put(&BUSY,kb,a,1); bstk_push(pkey(kb,a)); IVec src={0}; char t[64];
  if(P7_ON&&(is_compute(a)||is_fcpu(a))){
    pmap_put(&BUSY,kb,a,0); bstk_del(pkey(kb,a)); Ev e0={NULL,0}; int i=new_node("L @ 1.0 1.0",e0,"cpu"); pmap_put(&IDS,kb,a,i);
    { uint64_t k1=pkey(kb,a); memo_add(kb,a,NULL,0,&k1,1,i,NULL); uof_set(i,nme); } map_eq(i,a); USED57=1; N57v[i]=1;
    if(P2C&&is_fcpu(a)){ GROW(CPUF,ncpuf,ccpuf); CPUF[ncpuf].i=i; CPUF[ncpuf].kb=kb; CPUF[ncpuf].ps=cpx_at(a,1); ncpuf++; }
    return i;
  }
  dep_push();
  KBs *k=&KB[kb]; Fact *F=fact_get(k,a);
  if(F){ Ev e={NULL,0}; if(!hypnm(F->nm)) e=ev_name(F->nm); ivec_push(&src,leaf_node(F->s,F->c,e,cpx_name(F->nm))); }
  if(!F&&cpx_is_tup(a)&&(cpx_at(a,0)==s_and||cpx_at(a,0)==s_or)&&cpx_len(a)>2){
    int n=cpx_len(a)-1, ok=1; int *ch=XM(n*sizeof(int)); for(int i=0;i<n;i++){ ch[i]=node(kb,cpx_at(a,i+1)); if(ch[i]<0) ok=0; }
    if(ok){ Buf o={0}; snprintf(t,sizeof t,"%s @ %d ",cpx_at(a,0)==s_and?OPA():OPB(),n); buf_puts(&o,t); ids_join(&o,ch,n); ivec_push(&src,new_node(o.p,ev_of(ch,n),"connective")); buf_free(&o); }
    XF(ch); }
  DerList *L=dm_get(&KB[kb].der,a); int nl=L?L->n:0;
  for(int i=0;i<nl;i++){ L=dm_get(&KB[kb].der,a); node_der(kb,a,&L->d[i],&src); }
  if(P5){
    if(dand_has(kb,a)){ mb0(); mbs("p5-c rule-derived And source of "); mbt(a); refuse_add(); }
    else { IVec *mv=margs_get(kb,a); int nm=mv?mv->n:0;
      for(int q=0;q<nm;q+=2){ mv=margs_get(kb,a); int x=p5_marginal(kb,a,mv->a[q],mv->a[q+1]); if(x>=0) ivec_push(&src,x); } }
  }
  if(!(cpx_is_tup(a)&&cpx_len(a)&&cpx_at(a,0)==s_not)){ T na=tup2(s_not,a);
    if(dm_get(&KB[kb].der,na)){ int x=node(kb,na); if(x>=0){ snprintf(t,sizeof t,"G @ 1 %d",x); ivec_push(&src,new_node(t,EV[x],"negated")); } } }
  srcs_set(kb,a,&src);
  pmap_put(&BUSY,kb,a,0); bstk_del(pkey(kb,a));
  U64V D=dep_pop(pkey(kb,a));
  if(!src.n){ XF(src.a); XF(D.a); return -1; }
  int i;
  if(src.n==1) i=src.a[0];
  else { int disj=1; for(int x=0;x<src.n&&disj;x++) for(int y=x+1;y<src.n;y++) if(!ev_disj(&EV[src.a[x]],&EV[src.a[y]])){ disj=0; break; }
    Buf o={0}; snprintf(t,sizeof t,"%s @ %d ",disj?"R":"X",src.n); buf_puts(&o,t); ids_join(&o,src.a,src.n); i=new_node(o.p,ev_of(src.a,src.n),"rev"); buf_free(&o); }
  U64V Uk={0}; GROW(Uk.a,Uk.n,Uk.c); Uk.a[Uk.n++]=pkey(kb,a); for(int j=0;j<src.n;j++) ukeys(src.a[j],&Uk);
  qsort(Uk.a,Uk.n,sizeof(uint64_t),u64cmp); { int w=0; for(int j=0;j<Uk.n;j++) if(!w||Uk.a[w-1]!=Uk.a[j]) Uk.a[w++]=Uk.a[j]; Uk.n=w; }
  if(pmap_get(&IDS,kb,a,-1)<0) pmap_put(&IDS,kb,a,i); memo_add(kb,a,D.a,D.n,Uk.a,Uk.n,i,&src); uof_set(i,nme);
  XF(src.a); XF(D.a); XF(Uk.a); map_eq(i,a);
  return i;
}
/* ---- P5 And-statement queries ---- */
static TV rfold(const TV *tvs, int n){ TV r=tvs[0]; for(int i=1;i<n;i++){ TV b=tvs[i]; r=r.c>=b.c?t_merge(r,b):t_merge(b,r); } return r; }
/* all permutations of idx[0..n): calls f(order) for each; returns 0 to stop */
typedef int (*PermCb)(const int *ord, int n, void *ctx);
static int perm_rec(int *ord, int k, int n, PermCb f, void *ctx){
  if(k==n) return f(ord,n,ctx);
  for(int i=k;i<n;i++){ int t=ord[k]; ord[k]=ord[i]; ord[i]=t; int go=perm_rec(ord,k+1,n,f,ctx); t=ord[k]; ord[k]=ord[i]; ord[i]=t; if(!go) return 0; }
  return 1;
}
typedef struct { const TV *tvs; int any; TV first; int differ; } RfCtx;
static int rf_cb(const int *ord, int n, void *vc){ RfCtx *c=vc; TV tmp[8]; for(int i=0;i<n;i++) tmp[i]=c->tvs[ord[i]]; TV r=rfold(tmp,n);
  if(!c->any){ c->any=1; c->first=r; } else if(!tv_eq(r,c->first)){ c->differ=1; return 0; } return 1; }
/* gmerge: the chainer's goal-level merge over candidates (tv, ev, tree) */
typedef struct { TV tv; Ev e; int tree; } GI;
static int *gt_a, *gt_b, ngt, cgt, cgt2;   /* tree nodes: >= 0 internal index; leaves encoded -(cand+1) */
static int gt_new(int a, int b){ GROW(gt_a,ngt,cgt); GROW(gt_b,ngt,cgt2); gt_a[ngt]=a; gt_b[ngt]=b; return ngt++; }
static GI gmerge(const GI *items, const int *ord, int n){
  GI acc=items[ord[0]];
  for(int q=1;q<n;q++){ GI b=items[ord[q]];
    if(!ev_disj(&acc.e,&b.e)){
      if(acc.e.n&&b.e.n&&ev_sub(&acc.e,&b.e)) acc=b;
      else if(acc.e.n&&b.e.n&&ev_sub(&b.e,&acc.e)) ;
      else if(acc.tv.c>=b.tv.c) ;
      else acc=b;
    } else { TV t=acc.tv.c>=b.tv.c?t_merge(acc.tv,b.tv):t_merge(b.tv,acc.tv); GI r; r.tv=t; r.e=ev_u2(acc.e,b.e); r.tree=gt_new(acc.tree,b.tree); acc=r; }
  }
  return acc;
}
static int emit_merge(int tr, const int *cands_){
  if(tr<0) return cands_[-tr-1];
  int a=emit_merge(gt_a[tr],cands_), b=emit_merge(gt_b[tr],cands_); char t[64]; snprintf(t,sizeof t,"R @ 2 %d %d",a,b);
  return new_node(t,ev_u2(EV[a],EV[b]),"merge/revision");
}
typedef struct { const GI *items; int any; TV first; int differ; GI best; } GmCtx;
static int gm_cb(const int *ord, int n, void *vc){ GmCtx *c=vc; GI r=gmerge(c->items,ord,n);
  if(!c->any){ c->any=1; c->first=r.tv; c->best=r; } else if(!tv_eq(r.tv,c->first)){ c->differ=1; return 0; } return 1; }
typedef struct { int kind; int x; } Alt;   /* kind 0 ind/cpu, 1 pool */
typedef struct { T S; IVec ord; int nidx; IMap idx; Ev fe; int first, leaf; } Pool;
static int p5_goal(int kb, T g, int comp){
  KBs *k=&KB[kb]; Buf sb={0};
  DerList *dg=dm_get(&k->der,g); if(dg&&dg->n){ mb0(); mbs("p5-c rule-derived proofs of the And goal "); mbt(g); raise_(); }
  int nc=cpx_len(g)-1; Alt **alts=XM((nc+1)*sizeof(Alt*)); int *nalt=XM((nc+1)*sizeof(int));
  for(int ci=0;ci<nc;ci++){ T x=cpx_at(g,ci+1);
    if(is_compute(x)){ alts[ci]=XM(sizeof(Alt)); alts[ci][0].kind=0; alts[ci][0].x=node(kb,x); nalt[ci]=1; continue; }
    int n=node(kb,x); if(n<0) return -1;
    int si=pmap_get(&SRCS,kb,x,-1); int ns=si>=0?srcv[si].n:1; int *srcs=XM((ns+1)*sizeof(int));
    if(si>=0) memcpy(srcs,srcv[si].a,ns*sizeof(int)); else srcs[0]=n;
    alts[ci]=XM((ns+2)*sizeof(Alt)); nalt[ci]=0;
    for(int q=0;q<ns;q++){ alts[ci][q].kind=JS_S[srcs[q]]>=0?1:0; alts[ci][q].x=srcs[q]; nalt[ci]++; }
    if(ns>1){
      if(opc(n)!='R'){ mb0(); mbs("p5-b overlapping proofs of the conjunct "); mbt(x); raise_(); }
      TV *tvs=XM((ns+1)*sizeof(TV)); for(int q=0;q<ns;q++) tvs[q]=tve(srcs[q]);
      if(ns>6){ mb0(); mbs("p5-order merge of the conjunct "); mbt(x); raise_(); }
      RfCtx rc={tvs,0,{0,0},0}; int ord[8]; for(int q=0;q<ns;q++) ord[q]=q; perm_rec(ord,0,ns,rf_cb,&rc);
      if(rc.differ){ mb0(); mbs("p5-order merge of the conjunct "); mbt(x); raise_(); }
      alts[ci][nalt[ci]].kind=0; alts[ci][nalt[ci]].x=n; nalt[ci]++;
    }
    XF(srcs); }
  long tot=1; for(int ci=0;ci<nc;ci++){ tot*=nalt[ci]; if(tot>P5_MAXC) break; }
  if(tot>P5_MAXC){ mb0(); mbs("p5 frontier size "); { long t2=1; char tt[64]; double big=1; for(int ci=0;ci<nc;ci++){ t2*=nalt[ci]; big*=nalt[ci]; } (void)big; snprintf(tt,sizeof tt,"%ld",t2); mbs(tt); } raise_(); }
  IVec cands_={0}; int *pos=XC((nc+1)*sizeof(int));
  Fact *Fg=fact_get(&KB[kb],g);
  for(long cb_=0;cb_<tot;cb_++){
    if(cb_){ int ci=nc-1; while(ci>=0){ if(++pos[ci]<nalt[ci]) break; pos[ci]=0; ci--; } }
    Ev seen={NULL,0}; int np=0; int *pk=XM((nc+1)*sizeof(int)), *px=XM((nc+1)*sizeof(int)); Pool *pools=XM((nc+1)*sizeof(Pool)); int npool=0;
    IMap pix={0};   /* S_ -> pool index (latest) */
    int *combo=XM((nc+1)*sizeof(int));
    for(int ci=0;ci<nc;ci++){ Alt al=alts[ci][pos[ci]]; int x=al.x; combo[ci]=x; Ev fe=ev_facts(&EV[x]);
      if(al.kind==1){
        T S_=JS_S[x]; int j=JS_j[x], leaf=JS_leaf[x]; int pi=imap_get(&pix,S_,-1);
        if(pi>=0){ Ev in=ev_inter(&seen,&fe); int sub_=ev_sub(&in,&pools[pi].fe); XF(in.a);
          if(sub_){ Pool *pp=&pools[pi]; if(!imap_get(&pp->idx,j+1,0)){ imap_put(&pp->idx,j+1,1); pp->nidx++; } ivec_push(&pp->ord,j); pp->fe=ev_u2(pp->fe,fe); seen=ev_u2(seen,fe); continue; } }
        if(!ev_disj(&seen,&fe)){ mb0(); mbs("p5-b evidence overlap outside a same-source pool in "); mbt(g); raise_(); }
        Pool *pp=&pools[npool]; memset(pp,0,sizeof *pp); pp->S=S_; ivec_push(&pp->ord,j); imap_put(&pp->idx,j+1,1); pp->nidx=1; pp->fe=ev_u2(fe,(Ev){NULL,0}); pp->first=x; pp->leaf=leaf;
        imap_put(&pix,S_,npool); pk[np]=1; px[np]=npool; np++; npool++; seen=ev_u2(seen,fe);
      } else {
        if(!ev_disj(&seen,&fe)){ mb0(); mbs("p5-b evidence overlap outside a same-source pool in "); mbt(g); raise_(); }
        pk[np]=0; px[np]=x; np++; seen=ev_u2(seen,fe);
      } }
    int *pn=XM((np+1)*sizeof(int));
    for(int q=0;q<np;q++){ if(!pk[q]) pn[q]=px[q]; else { Pool *pp=&pools[px[q]]; pn[q]=pp->nidx==cpx_len(pp->S)-1?pp->leaf:pp->first; } }
    if(P2C) for(int q=0;q<np;q++) if(pk[q]&&pools[px[q]].ord.n>=2){ Pool *pp=&pools[px[q]];
      Buf lb={0}; char tt[64]; snprintf(tt,sizeof tt,"pool %d ",pp->ord.n); buf_puts(&lb,tt); ids_join(&lb,pp->ord.a,pp->ord.n); buf_puts(&lb," "); buf_puts(&lb,cpx_name(fact_get(&KB[kb],pp->S)->nm));
      snprintf(tt,sizeof tt,"X @ 1 %d",pn[q]); pn[q]=new_node(tt,EV[pn[q]],lb.p); buf_free(&lb); }
    Ev e=ev_of(combo,nc); int c;
    if(np==1) c=pn[0]; else { Buf o={0}; char tt[32]; snprintf(tt,sizeof tt,"A @ %d ",np); buf_puts(&o,tt); ids_join(&o,pn,np); c=new_node(o.p,e,"conjunction"); buf_free(&o); }
    if(comp){ char tt[64]; snprintf(tt,sizeof tt,"M @ %d 1.0 1.0 0.0 1.0",c); c=new_node(tt,e,"by query-compound"); }
    ivec_push(&cands_,c);
    XF(pk); XF(px); XF(pn); XF(combo); imap_free(&pix); XF(pools);
  }
  if(Fg){ Fg=fact_get(&KB[kb],g); ivec_push(&cands_,leaf_node(Fg->s,Fg->c,ev_name(Fg->nm),cpx_name(Fg->nm))); }
  if(!cands_.n) return -1;
  int x;
  if(cands_.n==1) x=cands_.a[0];
  else {
    if(cands_.n>P5_MAXM){ mb0(); mbs("p5-order "); mbi(cands_.n); mbs(" goal candidates"); raise_(); }
    int nm=cands_.n; GI *items=XM(nm*sizeof(GI)); for(int q=0;q<nm;q++){ items[q].tv=tve(cands_.a[q]); items[q].e=EV[cands_.a[q]]; items[q].tree=-(q+1); }
    ngt=0; GmCtx gc; memset(&gc,0,sizeof gc); gc.items=items; int ord[16]; for(int q=0;q<nm;q++) ord[q]=q; perm_rec(ord,0,nm,gm_cb,&gc);
    if(gc.differ){ mb0(); mbs("p5-order goal merge depends on proof order in "); mbt(g); raise_(); }
    x=emit_merge(gc.best.tree,cands_.a); XF(items);
  }
  map_eq(x,g); XF(cands_.a); buf_free(&sb); return x;
}
static int p5_atoms(int kb, IVec *o){
  KBs *k=&KB[kb]; o->n=0; for(int i=0;i<k->at.n;i++) ivec_push(o,k->at.a[i]);
  margs(kb); dand(kb); k=&KB[kb];
  for(int i=0;i<k->m_keys.n;i++){ T x=k->m_keys.a[i]; if(!oset_has(&k->at,x)) ivec_push(o,x); }
  for(int i=0;i<k->d_keys.n;i++){ T x=k->d_keys.a[i]; if(!oset_has(&k->at,x)&&imap_get(&k->m_ix,x,-1)<0) ivec_push(o,x); }
  return o->n;
}
typedef struct { T pat; IVec gs; } SaCtx;
static void cb_and(const Bind *b, void *vc){ SaCtx *c=vc; T g=sub(c->pat,b);
  if(cpx_hasv(g)){ mb0(); mbs("p5 unbound And goal "); mbt(g); raise_(); }
  for(int i=0;i<c->gs.n;i++) if(c->gs.a[i]==g) return; ivec_push(&c->gs,g); }
static void solve_and(int kb, T pat, IVec *ans){
  int np=cpx_len(pat)-1, comp=0; T *parts=XM((np+1)*sizeof(T)); for(int i=0;i<np;i++){ parts[i]=cpx_at(pat,i+1); if(is_compute(parts[i])) comp=1; }
  if(comp) USED57=1;
  if(comp&&!P7_ON){ mb0(); mbs("p7 off: Compute in an And query"); raise_(); }
  IVec pool={0}; p5_atoms(kb,&pool); ix_build(pool.a,pool.n);
  SaCtx c; c.pat=pat; memset(&c.gs,0,sizeof(IVec)); Bind b0; b0.n=0; joins(parts,np,&b0,NULL,1,cb_and,&c);
  for(int i=0;i<c.gs.n;i++){ int x=p5_goal(kb,c.gs.a[i],comp); if(x>=0) ivec_push(ans,x); }
  XF(parts); XF(c.gs.a);
}

/* ---- per-subject shape KB (export_kb3.py shape) ---- */
static int shape(int kb, T subj){
  Buf b={0}; kbstr(KB[kb].name,&b); buf_puts(&b,"#"); cpx_S(&b,subj); T key=SY(b.p); buf_free(&b);
  int ki=imap_get(&kbix,key,-1); if(ki>=0) return ki;
  ki=kb_new(key); KBs *k=&KB[kb], *s=&KB[ki];
  T hsub=tup3(s_inh,s_hyp,subj); fact_set(s,hsub,SY("hyp"),1.0,1.0); DM D; memset(&D,0,sizeof D);
  for(int i=0;i<k->nf;i++){ Fact f=k->f[i]; T a=f.key; int inh3=is_inh3(a);
    if(inh3&&cpx_at(a,1)==subj){ Der *d=der_push(dm_at(&D,tup3(s_inh,s_hyp,cpx_at(a,2)))); d->kind=DK_MII; d->mf=f; ivec_push(&d->gb,hsub); }
    else if(cpx_is_tup(a)&&hasx(a,subj)){ T r=subx(a,subj); fact_set(s,r,f.nm,f.s,f.c); imap_put(&s->lift,r,1); }
    else if(!cpx_hasv(a)&&!inh3) fact_set(s,a,f.nm,f.s,f.c);
    else if(SHAPE_ALL) fact_set(s,a,f.nm,f.s,f.c); }
  for(int i=0;i<k->nr;i++) rule_push(s,k->r[i]);
  for(int i=0;i<k->nf;i++){ Fact f=k->f[i]; T a=f.key;
    if(is_inh3(a)&&cpx_at(a,1)!=subj&&!cpx_hasv(a)){
      Rule *r=rule_new(); Buf nb={0}; buf_puts(&nb,"ii:"); buf_puts(&nb,cpx_name(f.nm)); r->nm=SY(nb.p); buf_free(&nb); r->kind=K_ONE;
      r->ant=tup3(s_inh,s_dx,cpx_at(a,1)); r->np=1; r->parts=XM(sizeof(T)); r->parts[0]=r->ant;
      r->head=tup3(s_inh,s_dx,cpx_at(a,2)); r->has_stv=1; r->sv[0]=f.s; r->sv[1]=f.c; rule_push(s,r); } }
  for(int i=0;i<k->nbr;i++) br_push(s,k->br[i].pat,k->br[i].s,k->br[i].c);
  s->base=kb; s->subj=subj; ground(ki,&D); return ki;
}
static void vs(T x, OSet *o){ if(cpx_isv(x)) oset_add(o,x); else if(cpx_is_tup(x)) for(int i=0;i<cpx_len(x);i++) vs(cpx_at(x,i),o); }
typedef struct { T t; char *s; } TS;
/* p4d (CPX_QINDEX, default on; needs the shared sorted pool, CPX_SNAP_SHARE): an index over the sorted query pool, built
   once per pool. m1: (head symbol, arity) -> list; m2: (constant, list id * 64 + position) -> list. Lists hold positions
   into the sorted pool in ascending order, so scanning the smallest list that the pattern selects visits a superset of
   the matching atoms in the same (sorted) order as the full scan: the same answers in the same order, byte-identical
   export. No term is created (keys are term ids), so term numbering is unchanged. */
typedef struct { PMap m1, m2; IVec *L; int nL, cL; const TS *ts; } SIx;
static SIx SIX; static int QIDX;
static int six_list(PMap *m, int a, int b){ int i=pmap_get(m,a,b,-1); if(i>=0) return i; GROW(SIX.L,SIX.nL,SIX.cL); memset(&SIX.L[SIX.nL],0,sizeof(IVec)); pmap_put(m,a,b,SIX.nL); return SIX.nL++; }
static void six_build(const TS *ts, int n){
  for(int i=0;i<SIX.nL;i++) XF(SIX.L[i].a); SIX.nL=0; pmap_clear(&SIX.m1); pmap_clear(&SIX.m2); SIX.ts=ts;
  for(int j=0;j<n;j++){ T a=ts[j].t; if(!cpx_is_tup(a)||!cpx_len(a)) continue; T h=cpx_at(a,0); if(cpx_is_tup(h)||cpx_isv(h)) continue; int L=cpx_len(a);
    int li=six_list(&SIX.m1,h,L); ivec_push(&SIX.L[li],j);
    for(int i=1;i<L&&i<64;i++){ T c=cpx_at(a,i); if(cpx_is_tup(c)||cpx_isv(c)) continue; int lj=six_list(&SIX.m2,c,li*64+i); ivec_push(&SIX.L[lj],j); } } }
/* the smallest candidate list for pat, or -1 (no index applies: full scan) */
static int six_cands(T pat, const int **out){
  if(!cpx_is_tup(pat)||!cpx_len(pat)) return -1; T h=cpx_at(pat,0); if(cpx_is_tup(h)||cpx_isv(h)) return -1; int L=cpx_len(pat);
  int li=pmap_get(&SIX.m1,h,L,-1); if(li<0){ *out=NULL; return 0; }
  const int *best=SIX.L[li].a; int bn=SIX.L[li].n;
  for(int i=1;i<L&&i<64&&bn;i++){ T c=cpx_at(pat,i); if(cpx_is_tup(c)||cpx_isv(c)) continue; int lj=pmap_get(&SIX.m2,c,li*64+i,-1);
    int ln=lj<0?0:SIX.L[lj].n; if(ln<bn){ bn=ln; best=lj<0?NULL:SIX.L[lj].a; } }
  *out=best; return bn; }
static int tscmp(const void *x, const void *y){ return strcmp(((const TS*)x)->s,((const TS*)y)->s); }
static int digits(T b){ if(cpx_is_tup(b)) return 0; const char *s=cpx_name(b); if(!*s) return 0; for(;*s;s++) if(!isdg(*s)) return 0; return 1; }
static int big_ge(T b, long need){   /* int(b) >= need, b all digits */
  const char *s=cpx_name(b); while(*s=='0'&&s[1]) s++; if(strlen(s)>18) return 1; return atol(s)>=need; }
static long ids_w57(void){
  long w=(long)IDS.n;
  for(size_t i=0;i<IDS.cap;i++) if(IDS.k[i]!=~0ULL){ int a=(int)(uint32_t)(IDS.k[i]>>32), b=(int)(uint32_t)IDS.k[i]; w+=pmap_get(&FOLDW,a,b,0); }
  return w;
}
static IVec QANS; static Buf ERRB;
static void query(int qi){
  T kbn=tests[qi].kbname, pat=tests[qi].pat; int kb=imap_get(&kbix,kbn,-1); char t[64];
  QANS.n=0;
  if(kb>=0&&KB[kb].kbref&&kbref_hits(kb,pat)){ mb0(); mbs(KB[kb].kbref); refuse_add(); }
  if(kb<0){ Buf u={0}; buf_puts(&u,"query-kb "); cpx_S(&u,kbn); unsup(u.p); buf_free(&u); }
  else if(cpx_is_tup(pat)&&cpx_at(pat,0)==s_impl&&cpx_len(pat)==3){
    OSet v={0}; vs(cpx_at(pat,1),&v); Bind bb; bb.n=0; for(int i=0;i<v.n;i++){ if(bb.n==NB) abort(); bb.v[bb.n]=v.a[i]; bb.x[bb.n]=s_hyp; bb.n++; } oset_free(&v);
    T ant=sub(cpx_at(pat,1),&bb), con=sub(cpx_at(pat,2),&bb);
    for(int tg=0;tg<2;tg++){ const char *tag=tg?"neg":"pos"; Buf b={0}; kbstr(kbn,&b); buf_puts(&b,"#"); buf_puts(&b,tag); cpx_S(&b,ant);
      int ki=kb_fresh(SY(b.p)); buf_free(&b); KBs *s=&KB[ki], *k=&KB[kb]; kb_copy_facts(s,k); snprintf(t,sizeof t,"hyp%s",tag); fact_set(s,ant,SY(t),tg?0.0:1.0,1.0);
      for(int i=0;i<k->nr;i++) rule_push(s,k->r[i]); for(int i=0;i<k->nbr;i++) br_push(s,k->br[i].pat,k->br[i].s,k->br[i].c); s->base=kb;
      ground(ki,NULL); int x=node(ki,con); if(x>=0) ivec_push(&QANS,x); }
  } else if(cpx_is_tup(pat)&&cpx_at(pat,0)==s_inh&&cpx_len(pat)==3&&!cpx_hasv(cpx_at(pat,1))&&!cpx_hasv(cpx_at(pat,2))){
    int sk=shape(kb,cpx_at(pat,1)); int x=node(sk,tup3(s_inh,s_hyp,cpx_at(pat,2))); if(x>=0) ivec_push(&QANS,x);
  } else if(P5&&cpx_is_tup(pat)&&cpx_at(pat,0)==s_and&&cpx_len(pat)>2){
    jmp_buf jb; RJ=&jb;
    if(!setjmp(jb)){ solve_and(kb,pat,&QANS); RJ=NULL; }
    else { RJ=NULL; JSTOP=0; refuse_add(); QANS.n=0; }
  } else {
    IVec pool={0}; if(P5) p5_atoms(kb,&pool); else for(int i=0;i<KB[kb].at.n;i++) ivec_push(&pool,KB[kb].at.a[i]);
    int n=pool.n; TS *ts;
    /* p4c (CPX_SNAP_SHARE=1): the S-sorted pool depends only on the pool, so queries over the same pool (the snapshots
       sharing a grounding) reuse it instead of rebuilding n strings each (quadratic memory: they live to the end) */
    if(SNAPSH && SPOOL_ts && SPOOL_n==n && (!n || !memcmp(SPOOL_a,pool.a,n*sizeof(int)))){ ts=(TS*)SPOOL_ts; XF(pool.a); pool.a=NULL; }
    else { ts=XM((n+1)*sizeof(TS)); for(int i=0;i<n;i++){ Buf s1={0}; buf_put(&s1,"",0); cpx_S(&s1,pool.a[i]); ts[i].t=pool.a[i]; ts[i].s=s1.p; }
      if(n) qsort(ts,n,sizeof(TS),tscmp);
      if(SNAPSH){ SPOOL_ts=ts; SPOOL_n=n; SPOOL_a=pool.a; pool.a=NULL; } }
    int got=0; const int *cl=NULL; int cn=-1;
    if(QIDX&&SNAPSH){ if(SIX.ts!=ts) six_build(ts,n); cn=six_cands(pat,&cl); }
    if(cn>=0){ for(int q=0;q<cn;q++){ int i=cl[q]; if(match0(pat,ts[i].t)){ got=1; int x=node(kb,ts[i].t); if(x>=0) ivec_push(&QANS,x); } } }
    else for(int i=0;i<n;i++) if(match0(pat,ts[i].t)){ got=1; int x=node(kb,ts[i].t); if(x>=0) ivec_push(&QANS,x); }
    if(!got&&!cpx_hasv(pat)){ int x=node(kb,pat); if(x>=0) ivec_push(&QANS,x); }
  }
  if(USED57&&QANS.n&&!nref){ int any=0; for(int i=0;i<QANS.n&&!any;i++) if(needs_floor(QANS.a[i])) any=1;
    if(any){ long w57=ids_w57(); T b57=BUD[qi]; long need=P57_BMIN+P57_BPER*w57;
      if(!(digits(b57)&&big_ge(b57,need))){ mb0(); mbs("p57-c budget "); { Buf x={0}; buf_put(&x,"",0); py_str_term(&x,b57); mbs(x.p); buf_free(&x); }
        mbs(" < "); mbi(P57_BMIN); mbs(" + "); mbi(P57_BPER); mbs("*"); mbi(w57); refuse_add(); } } }
  if(nref){ snprintf(t,sizeof t,"REFUSED %d ",qi); buf_puts(&ERRB,t); buf_puts(&ERRB,ref0); buf_puts(&ERRB,"\n"); QANS.n=0; }
  if(P2C&&QANS.n&&ncpuf){
    int sn=nref; char *s0=ref0; int n0=ncpuf;
    for(int c=0;c<n0;c++){ int i=CPUF[c].i, kb2=CPUF[c].kb; T ps=CPUF[c].ps; int gi=pmap_get(&foldg,kb2,ps,-1);
      if(gi<0||!fgv[gi].n) continue;
      Buf lab={0}; buf_puts(&lab,"cpu fold"); int ok=1; IVec gs=fgv[gi];
      for(int g=0;g<gs.n&&ok;g++){ T tu=gs.a[g]; int ne=cpx_len(tu); int *ns=XM((ne+1)*sizeof(int)); int miss=0;
        for(int q=0;q<ne;q++){ ns[q]=node(kb2,cpx_at(tu,q)); if(ns[q]<0) miss=1; }
        if(miss) ok=0;
        else { buf_puts(&lab," "); for(int q=0;q<ne;q++){ if(q) buf_puts(&lab,","); snprintf(t,sizeof t,"%d",ns[q]); buf_puts(&lab,t); } }
        XF(ns); }
      if(!ok){ lab.n=0; buf_puts(&lab,"cpu fold?"); }
      char pre[32]; int pl=snprintf(pre,sizeof pre,"%d cpu",i); Buf nl={0}; snprintf(t,sizeof t,"%d ",i); buf_puts(&nl,t); buf_puts(&nl,lab.p); buf_puts(&nl,mpl[i]+pl);
      XF(mpl[i]); mpl[i]=XS(nl.p); buf_free(&nl); buf_free(&lab); }
    nref=sn; ref0=s0;
  }
}
/* ---- exporter state: zeroed before and after every export (all its memory is tracked and released at once) ---- */
#define Z(x) memset(&(x),0,sizeof(x))
static void state_zero(void){
  P5=P7_ON=P9=P2C=FOLD_STRAT=SHAPE_ALL=IV=0; RJ=NULL; crashed=0; Z(MB); nref=0; ref0=NULL;
  KB=NULL; nkb=ckb=0; Z(kbix); tests=NULL; ntests=ctests=0; uns=NULL; nuns=cuns=0;
  Z(defix); defn=NULL; defh=defb=NULL; ndef=cdef=cdef2=cdef3=0;
  Z(fbmemo); fbv=NULL; nfbv=cfbv=0; Z(IX); JSTOP=0;
  Z(foldg); fgv=NULL; nfgv=cfgv=0; Z(FOLDW);
  Z(OUT); nout=cnode=0; EV=NULL; mpl=NULL; LOFF=NULL; TVCv=NULL; TVCok=N57v=NULL; U57v=NULL; JS_S=NULL; JS_j=JS_leaf=NULL;
  Z(IDS); Z(BUSY); Z(SRCS); srcv=NULL; nsrcv=csrcv=0; Z(MEMO); Z(MLAST); me=NULL; nme=cme=0; dep=NULL; ndep=cdep=0; uofe=uofq=NULL; nuof=0; Z(bstk); USED57=0; curq=0; BUD=NULL; CPUF=NULL; ncpuf=ccpuf=0; Z(FCACHE);
  gt_a=gt_b=NULL; ngt=cgt=cgt2=0; Z(QANS); Z(ERRB); SNAPSH=0; SPOOL_ts=NULL; SPOOL_n=0; SPOOL_a=NULL; Z(SIX); QIDX=0;
}
static int uscmp(const void *x, const void *y){ return strcmp(*(char*const*)x,*(char*const*)y); }
/* memory budget (C only; export_kb3.py has none): an export whose state exceeds CPX_MAX_MB (default 4096, 0 = none)
   stops with CPX_MEMORY_LIMIT on err, an empty DAG and return -1 (the caller falls back). On the p2c corpus only
   test_backward_open_query_results reaches it (its grounding grows exponentially; the Python export times out). */
static void xoom(void){ mb0(); mbs("CPX_MEMORY_LIMIT"); crashed=2; longjmp(CRASH,1); }
/* p4c hash-consing (default on; K3_HASHCONS=0 turns it off), export_kb3.py hashcons() byte for byte: nodes with the
   same op, printed constants, canonical children (in order) and full map label become one, renumbered in order of first
   occurrence; query roots and 'cpu fold' label ids are renamed. Values are unchanged (each canonical node computes the
   value of every node it replaces). Keys are interned as symbols (released with the export). */
static int hc_pos(char op, int *pos){ switch(op){ case 'L': return 0; case 'M': case 'C': case 'V': case 'W': case 'N': pos[0]=2; return 1;
  case 'U': pos[0]=2; pos[1]=3; pos[2]=4; return 3; case 'P': pos[0]=2; pos[1]=3; return 2; default: return -1; } }
static void hashcons(Buf *qs){
  if(!nout) return;
  int *canon=XM((size_t)nout*sizeof(int)); char **nl=XM((size_t)nout*sizeof(char*)); int nn=0; IMap tab={0};
  Buf no={0}, key={0}, rest={0}; buf_put(&no,"",0); char num[16];
  char **tok=NULL; int ntok=0, ctok=0;
  for(int i=0;i<nout;i++){
    const char *s=OUT.p+LOFF[i]; const char *e=strchr(s,'\n'); size_t L=(size_t)(e-s);
    char *cp=XM(L+1); memcpy(cp,s,L); cp[L]=0; ntok=0;
    for(char *p=cp;;){ GROW(tok,ntok,ctok); tok[ntok++]=p; char *q=strchr(p,' '); if(!q) break; *q=0; p=q+1; }
    char op=tok[0][0]; int pos[3]; int np=hc_pos(op,pos);
    char **cn=XM((size_t)(ntok+1)*sizeof(char*));
    for(int k=0;k<ntok;k++) cn[k]=tok[k];
    if(np<0){ int k=atoi(tok[2]); for(int j=0;j<k;j++){ snprintf(num,sizeof num,"%d",canon[atoi(tok[3+j])]); cn[3+j]=XS(num); } }
    else for(int j=0;j<np;j++){ snprintf(num,sizeof num,"%d",canon[atoi(tok[pos[j]])]); cn[pos[j]]=XS(num); }
    rest.n=0; buf_put(&rest,"",0); for(int k=2;k<ntok;k++){ if(k>2) buf_puts(&rest," "); buf_puts(&rest,cn[k]); }
    const char *lab=strchr(mpl[i],' '); lab=lab?lab+1:"";
    key.n=0; buf_put(&key,"",0); buf_puts(&key,tok[0]); buf_put(&key,"\001",1); buf_puts(&key,rest.p); buf_put(&key,"\001",1); buf_puts(&key,lab);
    T kt=cpx_sym(key.p,key.n); int j=imap_get(&tab,kt,-1);
    if(j<0){ j=nn++; imap_put(&tab,kt,j); buf_puts(&no,tok[0]); snprintf(num,sizeof num," %d",j); buf_puts(&no,num);
      if(ntok>2){ buf_puts(&no," "); buf_puts(&no,rest.p); } buf_puts(&no,"\n"); nl[j]=XS(lab); }
    canon[i]=j; }
  /* cpu fold labels: 'cpu fold g1 .. gn = STMT', each group comma-joined node ids */
  char **nm=XM((size_t)nn*sizeof(char*));
  for(int j=0;j<nn;j++){ const char *lab=nl[j]; const char *eq=strstr(lab," = "); Buf b={0}; snprintf(num,sizeof num,"%d ",j); buf_puts(&b,num);
    if(!strncmp(lab,"cpu fold ",9) && eq){ buf_puts(&b,"cpu fold "); const char *p=lab+9;
      while(p<eq){ if(*p>='0'&&*p<='9'){ int x=0; while(p<eq&&*p>='0'&&*p<='9'){ x=x*10+(*p-'0'); p++; } snprintf(num,sizeof num,"%d",canon[x]); buf_puts(&b,num); } else { buf_put(&b,p,1); p++; } }
      buf_puts(&b,eq); }
    else buf_puts(&b,lab);
    nm[j]=XS(b.p); buf_free(&b); }
  /* query roots */
  Buf q2={0}; buf_put(&q2,"",0);
  for(size_t a=0;a<qs->n;){ const char *s=qs->p+a; const char *e=memchr(s,'\n',qs->n-a); size_t L=(size_t)(e-s);
    /* 'Q qi k ids..' (export_kb3.py: ' '.join(t[:3])+' '+' '.join(ids)): the first three fields are kept */
    char *cp=XM(L+1); memcpy(cp,s,L); cp[L]=0; char *p1=strchr(cp,' '), *p2=p1?strchr(p1+1,' '):NULL, *p3=p2?strchr(p2+1,' '):NULL;
    if(!p3){ buf_put(&q2,s,L+1); } else { buf_put(&q2,cp,(size_t)(p3-cp)); buf_puts(&q2," "); char *p=p3+1; int first=1;
      while(*p){ char *sp=strchr(p,' '); if(sp) *sp=0; if(*p){ if(!first) buf_puts(&q2," "); snprintf(num,sizeof num,"%d",canon[atoi(p)]); buf_puts(&q2,num); first=0; } if(!sp) break; p=sp+1; }
      buf_puts(&q2,"\n"); }
    XF(cp); a+=L+1; }
  OUT=no; nout=nn; mpl=nm; *qs=q2; }
/* ---- entry: program text -> dag, map, err (stderr lines). Caller's Bufs are plain malloc. ---- */
int cpx_export(const char *text, Buf *dag, Buf *map, Buf *err){
  int otrack=cpx_track; cpx_track=1; state_zero(); cpx_term_reset(); int ret=0;
  SNAPSH=envb("CPX_SNAP_SHARE"); QIDX=envb("CPX_QINDEX");   /* p4d: both default on; =0 (any value but 1) turns either off */ P5=envb("K3_P5"); P7_ON=envb("K3_P7"); P9=envb("K3_P9"); P2C=envb("K3_P2C"); FOLD_STRAT=envb("K3_FOLD_STRAT"); SHAPE_ALL=envb("K3_SHAPE_ALL");
  P5_MAXC=envi("K3_P5_MAXC",4096); P5_MAXM=envi("K3_P5_MAXM",7); P57_BMIN=envi("K3_P57_BMIN",6); P57_BPER=envi("K3_P57_BPER",2);
  P9_MAX=envi("K3_P9_MAX",64); P9_BMIN=envi("K3_P9_BMIN",100); P9_BPER=envi("K3_P9_BPER",4); P9_DP=envi("K3_P9_DP",200000);
  Buf qs={0}, qm={0}; char t[64];
  cpx_xlimit=(size_t)envi("CPX_MAX_MB",4096)<<20; cpx_xoom=xoom;
  if(setjmp(CRASH)){
    /* a Refuse outside any handler (export_kb3.py dies with a traceback, no dag) or the memory budget: an empty
       export + a message */
    cpx_xoom=NULL; cpx_track=0; buf_puts(dag,"N 0\n\n"); buf_puts(map,"\n");
    if(crashed==2) buf_puts(err,"CPX_MEMORY_LIMIT\n"); else { buf_puts(err,"CPX_UNCAUGHT_REFUSE "); buf_puts(err,MB.p?MB.p:""); buf_puts(err,"\n"); }
    ret=-1; goto done;
  }
  syms(); T *top; int ntop=cpx_parse(text,&top); load_program(top,ntop); free(top);
  BUD=XM((ntests+1)*sizeof(T)); for(int i=0;i<ntests;i++) BUD[i]=tests[i].bud;
  for(int i=0,n=nkb;i<n;i++){ if(KB[i].alias1){ KBs *j=&KB[KB[i].alias1-1]; KB[i].der=j->der; KB[i].at=j->at; continue; } ground(i,NULL); }
  for(int qi=0;qi<ntests;qi++){
    pmap_clear(&IDS); nref=0; ref0=NULL; curq=qi; pmap_clear(&SRCS); nsrcv=0; USED57=0; ncpuf=0;
    memo_reset(); dep_reset();
    query(qi);
    snprintf(t,sizeof t,"Q %d %d ",qi,QANS.n); buf_puts(&qs,t); ids_join(&qs,QANS.a,QANS.n); buf_puts(&qs,"\n");
    snprintf(t,sizeof t,"Q %d ",qi); buf_puts(&qm,t); { Buf kb_={0}; buf_puts(&qm,kbstr(tests[qi].kbname,&kb_)); buf_free(&kb_); }
    buf_puts(&qm," "); cpx_S(&qm,tests[qi].pat); buf_puts(&qm," exp "); buf_puts(&qm,tests[qi].exp); buf_puts(&qm,"\n");
  }
  if(nuns) qsort(uns,nuns,sizeof(char*),uscmp);
  if(envb("K3_HASHCONS")) hashcons(&qs);
  cpx_track=0;
  snprintf(t,sizeof t,"N %d\n",nout); buf_puts(dag,t); if(OUT.n) buf_put(dag,OUT.p,OUT.n); if(qs.n) buf_put(dag,qs.p,qs.n); if(!OUT.n&&!qs.n) buf_puts(dag,"\n");
  for(int i=0;i<nout;i++){ buf_puts(map,mpl[i]); buf_puts(map,"\n"); } if(qm.n) buf_put(map,qm.p,qm.n); if(!nout&&!qm.n) buf_puts(map,"\n");
  if(ERRB.n) buf_put(err,ERRB.p,ERRB.n);
  for(int i=0;i<nuns;i++){ buf_puts(err,"UNSUPPORTED "); buf_puts(err,uns[i]); buf_puts(err,"\n"); }
  ret=nout;
  done:
  if(!dag->p) buf_put(dag,"",0); if(!map->p) buf_put(map,"",0); if(!err->p) buf_put(err,"",0);
  cpx_xoom=NULL; cpx_xlimit=0; cpx_track=1; cpx_xrelease(); state_zero(); cpx_term_reset(); cpx_track=otrack;
  return ret;
}
