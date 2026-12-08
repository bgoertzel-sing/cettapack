/* pln_prune.c (P4C, t-2026-12-08-cettapack-sc-p4c-scale-test): the scale test's two kernels on one DAG.
   docs/p4c-scale-test.md. Not on any served path (pln_kernel4.c, the P4A kernel, is unchanged).

   exact kernel   the full closure, pln_kernel4's exact semantics (tvf3.h, empty-propagate), each query root evaluated
                  from scratch (memo reset per query): the cost of answering that query exactly.
   pruned kernel  P4A's influence-mass pruning (docs/p4a-w2-intervals.md 4.5-4.6), extended to And (op A), evaluated
                  without touching pruned sub-DAGs. Per query: one influence pass with tau = 0 gives every node's full
                  influence; if no prunable node has influence <= 1/2 (the largest ladder tau), nothing can be pruned at
                  any k (pruning only removes paths, so influence under pruning is <= full influence, and the top-most
                  pruned node keeps its full influence, which would have to be <= tau) and the answer is one exact
                  evaluation. Otherwise P4A's ladder (binary search over k = 1..60) with pruned interval evaluations.

   And (A, the kernel's left fold AND(AND(c0,c1),c2)..; strength = product, AndFormula): two enclosures.
     product  (default) the natural interval extension of the kernel's own product (P4A Lemma 1): encloses the
              kernel's double whatever the correlation of the inputs' errors (each occurrence taken independently).
              Width: prod h - prod l <= sum (h_i - l_i) for factors in [0,1] (telescoping), so the composed bound keeps
              C = 0; rounding slack (k-1) 2^-51 per A box node (rho term).
     frechet  (P4C_AND=frechet) the Frechet enclosure of a conjunction of k events under unknown dependence,
              [max(0, sum l_i - (k-1)), min h_i], one ulp outward; 1-Lipschitz in each input, so its width is
              <= sum of input widths + its own excess w_A, which enters E_s as iota(A) * w_A (like the X hull excess).
     Confidence (both modes): prod_conf over boxes (VarsB = V1 V2 + V1 s2^2 + s1^2 V2 is increasing in every input on
     the nonnegative domain), conf_from_var by P4A's iv_cfv; a zero lower confidence input adds 0 to the box.
   Gain of A for the influence mass: 1 (both enclosures are 1-Lipschitz in each input on [0,1]).

   usage: pln_prune DAG MODE ...
     --exact R                  per query: R timed exact evaluations; lines  T qi root ns s c  (ns = median per eval)
     --sonly R                  strength-only exact evaluation (no confidence arithmetic): lines  S qi root ns s
     --prune EPS_S EPS_C R      per query: R timed pruned answers; lines
                                P qi root ns k tau mass E_s np nbox minio sl sh cl ch   (doubles %a)
     --force D R                the soundness control on answers where pruning removes nodes: every prunable node at
                                distance >= D from the root is pruned (no budget; mass = their influence); same P
                                lines with k = -D
     --cert EPS_S EPS_C | --cert-force D
                                certificate lines for bench/sc1/p4c/p4c_replay.py: A, R per answer, N per live node
   build: gcc -O2 -ffp-contract=off -Wall -I../../s1/kernel -o pln_prune pln_prune.c -lm */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "tvf3.h"
#include "p4a_iv.h"
#pragma GCC diagnostic ignored "-Wmisleading-indentation"   /* dense one-line conditionals, as in pln_kernel4.c */
typedef struct { char op; int k, *ch; double p[8]; TV tv; int done, empty; } Node;
static Node *nd; static int NN; static int nq, *qi_, *qk_, **qr_;
static int FRECHET;
static int branches(int i, TV *P, TV *Q){ Node *n=&nd[i]; double *p=n->p;
  if(n->op=='M'){ P->s=p[0]; P->c=p[1]; Q->s=p[2]; Q->c=p[3]; return 1; }
  if(n->op=='C'){ TV a={p[0],p[1]}, b={p[2],p[3]}, ii={p[4],p[5]}; CTV c=IMPLCTV(a,b,ii); *P=c.pos; *Q=c.neg; return 1; }
  if(n->op=='V'){ TV a={p[0],p[1]}, b={p[2],p[3]}; CTV c={{p[4],p[5]},{p[6],p[7]}}, iv; if(!INV(a,b,c,&iv)) return 0; *P=iv.pos; *Q=iv.neg; return 1; }
  if(n->op=='W'){ TV a={p[0],p[1]}, b={p[2],p[3]}, ii={p[4],p[5]}; CTV c=IMPLCTV(a,b,ii), iv; if(!INV(a,b,c,&iv)) return 0; *P=iv.pos; *Q=iv.neg; return 1; }
  return -1; }
/* the exact kernel: pln_kernel4.c ev(), same formulas and fold orders (L A M C V W X; other ops refused) */
static TV ev(int i){ Node *n=&nd[i]; if(n->done) return n->tv; TV r={0.0,0.0}; int *ch=n->ch;
  switch(n->op){
  case 'L': r=n->tv; break;
  case 'A': r=ev(ch[0]); for(int j=1;j<n->k;j++) r=AND(r,ev(ch[j])); break;
  case 'M': case 'C': { TV P,Q; branches(i,&P,&Q); TV a=ev(ch[0]); if(nd[ch[0]].empty){ n->empty=1; break; } r=MP(a,P,Q); } break;
  case 'V': case 'W': { TV P,Q; if(!branches(i,&P,&Q)){ n->empty=1; break; } TV a=ev(ch[0]); if(nd[ch[0]].empty){ n->empty=1; break; } r=MP(a,P,Q); } break;
  case 'X': { int f=0; for(int j=0;j<n->k;j++){ TV b=ev(ch[j]); if(nd[ch[j]].empty) continue; if(!f){ r=b; f=1; } else if(b.c>r.c) r=b; } if(!f) n->empty=1; } break;
  default: fprintf(stderr,"pln_prune: unsupported op %c at node %d\n",n->op,i); exit(5); }
  if(n->empty){ r.s=0.0; r.c=0.0; } n->tv=r; n->done=1; return r; }
/* strength only (the cost floor of any scheme that skips confidence work): the kernel's strengths, bit for bit */
static double *sv_; static char *sd_;
static double evs(int i){ if(sd_[i]) return sv_[i]; Node *n=&nd[i]; double r=0.0; int *ch=n->ch;
  switch(n->op){ case 'L': r=n->tv.s; break;
  case 'A': r=evs(ch[0]); for(int j=1;j<n->k;j++) r=r*evs(ch[j]); break;
  case 'M': case 'C': case 'V': case 'W': { TV P,Q; branches(i,&P,&Q); double a=evs(ch[0]); r=(P.s*a)+(Q.s*(1-a)); } break;
  default: fprintf(stderr,"pln_prune: --sonly supports L A M C V W\n"); exit(5); }
  sd_[i]=1; sv_[i]=r; return r; }
static int is_mp(char op){ return op=='M'||op=='C'||op=='V'||op=='W'; }
static signed char *semp_, *sup_;
static int in01(double x){ return x>=0.0 && x<=1.0; }
static int semp(int i){ if(semp_[i]>=0) return semp_[i]; Node *n=&nd[i]; int e=0; TV P,Q;
  if(n->op=='L'||n->op=='A') e=0;                       /* A never empties (pln_kernel4: op unchanged) */
  else if(n->op=='M'||n->op=='C') e=semp(n->ch[0]);
  else if(n->op=='V'||n->op=='W') e = !branches(i,&P,&Q) || semp(n->ch[0]);
  else if(n->op=='X'){ e=1; for(int j=0;j<n->k;j++) if(!semp(n->ch[j])) e=0; }
  semp_[i]=e; return e; }
static int sup(int i){ if(sup_[i]>=0) return sup_[i]; Node *n=&nd[i]; int s=1, np=0;
  switch(n->op){ case 'L': s=in01(n->tv.s)&&in01(n->tv.c); break; case 'M': np=4; break; case 'C': case 'W': np=6; break; case 'V': np=8; break; case 'X': case 'A': break; default: s=0; }
  for(int j=0;j<np;j++) if(!in01(n->p[j])) s=0;
  for(int j=0;s&&j<n->k;j++) if(!sup(n->ch[j])) s=0;
  sup_[i]=s; return s; }
typedef struct { char kind; double sl,sh,cl,ch, wxs; } Val;   /* kind P pruned, E empty, X exact point, B box */
static int *order_, norder_; static char *seen_; static double *iota_; static char *live_, *pr_; static Val *val_;
static void post(int i){ if(seen_[i]) return; seen_[i]=1; for(int j=0;j<nd[i].k;j++) post(nd[i].ch[j]); order_[norder_++]=i; }
static void post_reset(void){ for(int t=0;t<norder_;t++){ seen_[order_[t]]=0; nd[order_[t]].done=0; nd[order_[t]].empty=0; } norder_=0; }
static void memo_reset(void){ for(int t=0;t<norder_;t++){ nd[order_[t]].done=0; nd[order_[t]].empty=0; } }
static double gain(int v){ Node *n=&nd[v]; TV P,Q;
  if(is_mp(n->op)){ branches(v,&P,&Q); return sub_up(ivmx(P.s,Q.s),ivmn(P.s,Q.s)); }
  if(n->op=='X'||n->op=='A') return 1.0; return INFINITY; }
/* influence pass over the current order (root r); tau <= 0: no pruning. Returns the min influence over prunable nodes. */
static int FORCE_DEPTH, *dep_;   /* soundness control: prune every prunable node at distance >= FORCE_DEPTH from the root */
static double influence(int r, double tau){ double mn=INFINITY;
  for(int t=0;t<norder_;t++){ int v=order_[t]; iota_[v]=0.0; live_[v]=0; pr_[v]=0; val_[v].kind=0; val_[v].wxs=0.0; dep_[v]=1<<30; }
  iota_[r]=1.0; live_[r]=1; dep_[r]=0;
  for(int t=norder_-1;t>=0;t--){ int v=order_[t]; Node *n=&nd[v]; if(!live_[v]) continue;
    int prunable = v!=r && n->op!='L' && !semp(v) && sup(v);
    if(prunable && iota_[v]<mn) mn=iota_[v];
    if(prunable && (FORCE_DEPTH>0 ? dep_[v]>=FORCE_DEPTH : (tau>0.0 && iota_[v]<=tau))){ pr_[v]=1; continue; }
    if(semp(v)) continue;
    double g=gain(v);
    for(int j=0;j<n->k;j++){ int c=n->ch[j]; live_[c]=1; if(dep_[v]+1<dep_[c]) dep_[c]=dep_[v]+1; iota_[c] = g==INFINITY ? INFINITY : add_up(iota_[c], mul_up(iota_[v],g)); } }
  return mn; }
static void pointv(Val *o, TV t){ o->kind='X'; o->sl=o->sh=t.s; o->cl=o->ch=t.c; o->wxs=0.0; }
/* one AND step over boxes (product mode strength) */
static void and_box(const Val *a, const Val *b, Val *o){
  Iv S={ mul_dn(a->sl,b->sl), mul_up(a->sh,b->sh) }; Iv C;
  if(a->ch<=0.0||b->ch<=0.0){ C.l=0.0; C.h=0.0; }
  else { Iv S1={a->sl,a->sh}, C1={ivmx(a->cl,0x1p-1074),a->ch}, S2={b->sl,b->sh}, C2={ivmx(b->cl,0x1p-1074),b->ch};
    Iv V1=iv_ivar(S1,C1), V2=iv_ivar(S2,C2);
    Iv s1q={ mul_dn(S1.l,S1.l), mul_up(S1.h,S1.h) }, s2q={ mul_dn(S2.l,S2.l), mul_up(S2.h,S2.h) };
    Iv V={ add_dn(mul_dn(V1.l,V2.l),add_dn(mul_dn(V1.l,s2q.l),mul_dn(s1q.l,V2.l))), add_up(mul_up(V1.h,V2.h),add_up(mul_up(V1.h,s2q.h),mul_up(s1q.h,V2.h))) };
    C=iv_cfv(S,V); if(a->cl<=0.0||b->cl<=0.0) C.l=0.0; }
  if(C.l<0.0) C.l=0.0; if(C.h>1.0) C.h=1.0;
  o->kind='B'; o->sl=S.l; o->sh=S.h; o->cl=C.l; o->ch=C.h; o->wxs=0.0; }
static void iv_eval(double *mass, double *Es, int *npr, int *nbox){
  double xs=0.0, rho=0.0; *mass=0.0; *npr=0; *nbox=0;
  for(int t=0;t<norder_;t++){ int v=order_[t]; Node *n=&nd[v]; Val *o=&val_[v]; if(!live_[v]) continue;
    if(pr_[v]){ o->kind='P'; o->sl=0.0; o->sh=1.0; o->cl=0.0; o->ch=1.0; continue; }
    if(semp(v)){ o->kind='E'; continue; }
    if(n->op=='L'){ pointv(o,n->tv); continue; }
    int allx=1; for(int j=0;j<n->k;j++){ char kk=val_[n->ch[j]].kind; if(kk!='X'&&kk!='E') allx=0; }
    if(allx){ TV t2=ev(v); if(nd[v].empty) o->kind='E'; else pointv(o,t2); continue; }
    if(is_mp(n->op)){ Val *a=&val_[n->ch[0]]; TV P,Q; branches(v,&P,&Q); Iv A={a->sl,a->sh}, C={a->cl,a->ch};
      Iv s=iv_mps(P.s,Q.s,A), c=iv_mpc(A,C,P.s,P.c,Q.s,Q.c); if(c.l<0.0) c.l=0.0; if(c.h>1.0) c.h=1.0;
      o->kind='B'; o->sl=s.l; o->sh=s.h; o->cl=c.l; o->ch=c.h; o->wxs=0.0; continue; }
    if(n->op=='X'){ double m=-1.0; for(int j=0;j<n->k;j++){ Val *a=&val_[n->ch[j]]; if(a->kind=='E') continue; if(a->cl>m) m=a->cl; }
      double sl=2.0, sh=-1.0, ch=-1.0, mws=0.0;
      for(int j=0;j<n->k;j++){ Val *a=&val_[n->ch[j]]; if(a->kind=='E' || a->ch<m) continue; double ws=sub_dn(a->sh,a->sl);
        if(a->sl<sl) sl=a->sl; if(a->sh>sh) sh=a->sh; if(a->ch>ch) ch=a->ch; if(ws>mws) mws=ws; }
      o->kind='B'; o->sl=sl; o->sh=sh; o->cl=m; o->ch=ch; o->wxs=ivmx(0.0,sub_up(sub_up(sh,sl),mws)); continue; }
    if(n->op=='A'){ Val acc=val_[n->ch[0]]; if(acc.kind=='E'){ acc.kind='X'; acc.sl=acc.sh=acc.cl=acc.ch=0.0; }
      for(int j=1;j<n->k;j++){ Val b=val_[n->ch[j]]; if(b.kind=='E'){ b.kind='X'; b.sl=b.sh=b.cl=b.ch=0.0; } Val r2; and_box(&acc,&b,&r2); acc=r2; }
      double wx=0.0;
      if(FRECHET){ double sl=0.0, sh=1.0, ws=0.0; int k=n->k;
        for(int j=0;j<k;j++){ Val *a=&val_[n->ch[j]]; double al=a->kind=='E'?0.0:a->sl, ah=a->kind=='E'?0.0:a->sh; sl=add_dn(sl,al); if(ah<sh) sh=ah; ws=add_up(ws,sub_up(ah,al)); }
        sl=sub_dn(sl,(double)(k-1)); sl=iv_rdn(sl); if(sl<0.0) sl=0.0; sh=iv_rup(sh); if(sh>1.0) sh=1.0;   /* max(0, sum l - (k-1)), min h, one ulp out */
        acc.sl=sl; acc.sh=sh; wx=ivmx(0.0,sub_up(sub_up(sh,sl),ws)); }
      o->kind='B'; o->sl=acc.sl; o->sh=acc.sh; o->cl=acc.cl; o->ch=acc.ch; o->wxs=wx; continue; }
    fprintf(stderr,"pln_prune: op %c above a pruned node\n",n->op); exit(6); }
  for(int t=0;t<norder_;t++){ int v=order_[t]; Val *o=&val_[v]; if(!live_[v]) continue;
    if(o->kind=='P'){ *mass=add_up(*mass,iota_[v]); (*npr)++; }
    else if(o->kind=='B'){ (*nbox)++; char op=nd[v].op;
      if(op=='X'||op=='A') xs=add_up(xs,mul_up(iota_[v],o->wxs));
      double slack = op=='A' ? (double)(nd[v].k-1)*0x1p-51 : (op=='X' ? 0.0 : 0x1p-48);   /* A: 2 ulps (2^-52 each) per product; MP: P4A's 2^-48 */
      rho=add_up(rho,mul_up(iota_[v],slack)); } }
  *Es=add_up(*mass,add_up(xs,rho)); }
typedef struct { int k; double tau, mass, Es, minio; int np, nb; Val root; } Ans;
static void answer(int r, double es, double ec, double force, Ans *A){
  post_reset(); post(r); double minio=influence(r,0.0); A->minio=minio; A->k=0; A->tau=0.0; A->np=A->nb=0; A->mass=A->Es=0.0;
  if(semp(r)){ A->root.kind='E'; return; }
  if(force>0.0){ FORCE_DEPTH=(int)force; influence(r,0.0); FORCE_DEPTH=0; iv_eval(&A->mass,&A->Es,&A->np,&A->nb); A->tau=0.0; A->k=-(int)force; A->root=val_[r];
    if(sub_up(A->root.sh,A->root.sl)>A->Es){ fprintf(stderr,"pln_prune: COMPOSITION_VIOLATION root %d (forced)\n",r); exit(7); } return; }
  if(!(minio<=0.5)){ /* nothing prunable at any ladder tau: one exact evaluation */
    TV t=ev(r); pointv(&A->root,t);
    for(int q=0;q<norder_;q++){ int v=order_[q]; if(!live_[v]) continue; if(semp(v)) val_[v].kind='E'; else pointv(&val_[v],ev(v)); }
    return; }
  int lo=1, hi=61;
  while(lo<hi){ int mid=(lo+hi)/2; influence(r,ldexp(1.0,-mid)); memo_reset();
    double m,E; int np,nb; iv_eval(&m,&E,&np,&nb); Val *o=&val_[r];
    if(sub_up(o->sh,o->sl)>E){ fprintf(stderr,"pln_prune: COMPOSITION_VIOLATION root %d k=%d\n",r,mid); exit(7); }
    int ok = np==0 || (E<=es && m<=es && sub_up(o->ch,o->cl)<=ec); if(ok) hi=mid; else lo=mid+1; }
  int k=lo; memo_reset();
  if(k<=60){ influence(r,ldexp(1.0,-k)); iv_eval(&A->mass,&A->Es,&A->np,&A->nb); if(A->np==0) k=0; } else k=0;
  if(k==0){ influence(r,0.0); memo_reset(); iv_eval(&A->mass,&A->Es,&A->np,&A->nb); }
  A->k=k; A->tau=k?ldexp(1.0,-k):0.0; A->root=val_[r];
  if(sub_up(A->root.sh,A->root.sl)>A->Es){ fprintf(stderr,"pln_prune: COMPOSITION_VIOLATION root %d\n",r); exit(7); } }
static double now_ns(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec*1e9+t.tv_nsec; }
static int dcmp(const void *a,const void *b){ double x=*(const double*)a,y=*(const double*)b; return x<y?-1:x>y; }
static double median(double *v,int n){ qsort(v,n,sizeof(double),dcmp); return n%2?v[n/2]:(v[n/2-1]+v[n/2])/2; }
static void hx(double x){ printf(" %a",x); }
int main(int argc,char**argv){
  if(argc<3){ fprintf(stderr,"usage: pln_prune DAG MODE ... (see the header)\n"); return 2; }
  FRECHET = getenv("P4C_AND") && !strcmp(getenv("P4C_AND"),"frechet");
  FILE *f=fopen(argv[1],"r"); if(!f){ perror("dag"); return 2; }
  char t[4]; int N; if(fscanf(f,"%3s %d",t,&N)!=2||t[0]!='N') return 3; NN=N; nd=calloc(N?N:1,sizeof(Node));
  int cap=16; qi_=malloc(cap*sizeof(int)); qk_=malloc(cap*sizeof(int)); qr_=malloc(cap*sizeof(int*)); nq=0;
  while(fscanf(f,"%3s",t)==1){ int id; if(fscanf(f,"%d",&id)!=1) return 3;
    if(t[0]=='Q'){ int k; if(fscanf(f,"%d",&k)!=1) return 3; if(nq==cap){ cap*=2; qi_=realloc(qi_,cap*sizeof(int)); qk_=realloc(qk_,cap*sizeof(int)); qr_=realloc(qr_,cap*sizeof(int*)); }
      qi_[nq]=id; qk_[nq]=k; qr_[nq]=malloc((k?k:1)*sizeof(int)); for(int j=0;j<k;j++) if(fscanf(f,"%d",&qr_[nq][j])!=1) return 3; nq++; continue; }
    if(id<0||id>=N) return 4; Node *n=&nd[id]; n->op=t[0];
    if(t[0]=='L'){ if(fscanf(f,"%lf %lf",&n->tv.s,&n->tv.c)!=2) return 3; }
    else if(t[0]=='C'||t[0]=='W'||t[0]=='V'){ int np=t[0]=='V'?8:6; n->k=1; n->ch=malloc(sizeof(int)); if(fscanf(f,"%d",n->ch)!=1) return 3; for(int j=0;j<np;j++) if(fscanf(f,"%lf",&n->p[j])!=1) return 3; }
    else if(t[0]=='M'){ n->k=1; n->ch=malloc(sizeof(int)); if(fscanf(f,"%d %lf %lf %lf %lf",n->ch,&n->p[0],&n->p[1],&n->p[2],&n->p[3])!=5) return 3; }
    else if(t[0]=='P'){ n->k=2; n->ch=malloc(2*sizeof(int)); if(fscanf(f,"%d %d",&n->ch[0],&n->ch[1])!=2) return 3; }
    else if(t[0]=='U'){ n->k=3; n->ch=malloc(3*sizeof(int)); if(fscanf(f,"%d %d %d %lf %lf %lf %lf",&n->ch[0],&n->ch[1],&n->ch[2],&n->p[0],&n->p[1],&n->p[2],&n->p[3])!=7) return 3; }
    else { if(fscanf(f,"%d",&n->k)!=1) return 3; n->ch=malloc((n->k?n->k:1)*sizeof(int)); for(int j=0;j<n->k;j++) if(fscanf(f,"%d",&n->ch[j])!=1) return 3; } }
  fclose(f);
  semp_=malloc(N?N:1); sup_=malloc(N?N:1); memset(semp_,-1,N); memset(sup_,-1,N);
  order_=malloc((N?N:1)*sizeof(int)); seen_=calloc(N?N:1,1); iota_=malloc((N?N:1)*sizeof(double)); live_=calloc(N?N:1,1); pr_=calloc(N?N:1,1); val_=calloc(N?N:1,sizeof(Val));
  sv_=malloc((N?N:1)*sizeof(double)); sd_=calloc(N?N:1,1); dep_=malloc((N?N:1)*sizeof(int));
  const char *mode=argv[2];
  if(!strcmp(mode,"--exact")||!strcmp(mode,"--sonly")){ int R=atoi(argv[3]); double *tt=malloc(R*sizeof(double)); int so=!strcmp(mode,"--sonly");
    for(int i=0;i<nq;i++) for(int j=0;j<qk_[i];j++){ int r=qr_[i][j]; TV res={0,0}; double s1=0;
      post_reset(); post(r);   /* the sub-DAG list only resets the memo between repetitions; not timed */
      for(int k=0;k<R;k++){ for(int q=0;q<norder_;q++){ int v=order_[q]; nd[v].done=0; nd[v].empty=0; sd_[v]=0; }
        double a=now_ns(); if(so) s1=evs(r); else res=ev(r); tt[k]=now_ns()-a; }
      if(so) printf("S %d %d %.0f %a\n",qi_[i],r,median(tt,R),s1);
      else if(nd[r].empty) printf("T %d %d %.0f empty\n",qi_[i],r,median(tt,R));
      else printf("T %d %d %.0f %a %a\n",qi_[i],r,median(tt,R),res.s,res.c); }
    return 0; }
  if(!strcmp(mode,"--prune")||!strcmp(mode,"--force")){ int force=!strcmp(mode,"--force");
    double es=force?0:strtod(argv[3],NULL), ec=force?0:strtod(argv[4],NULL), tau=force?strtod(argv[3],NULL):0.0; int R=atoi(argv[force?4:5]);
    double *tt=malloc(R*sizeof(double));
    for(int i=0;i<nq;i++) for(int j=0;j<qk_[i];j++){ int r=qr_[i][j]; Ans A;
      for(int k=0;k<R;k++){ double a=now_ns(); answer(r,es,ec,tau,&A); tt[k]=now_ns()-a; }
      printf("P %d %d %.0f %d",qi_[i],r,median(tt,R),A.k); hx(A.tau); hx(A.mass); hx(A.Es); printf(" %d %d",A.np,A.nb); hx(A.minio);
      if(A.root.kind=='E') printf(" empty\n"); else { hx(A.root.sl); hx(A.root.sh); hx(A.root.cl); hx(A.root.ch); printf("\n"); } }
    return 0; }
  if(!strcmp(mode,"--cert")||!strcmp(mode,"--cert-force")){ int force=!strcmp(mode,"--cert-force");
    double es=force?0:strtod(argv[3],NULL), ec=force?0:strtod(argv[4],NULL), tau=force?strtod(argv[3],NULL):0.0;
    printf("P4C spec=p4c-iv-1 and=%s",FRECHET?"frechet":"product"); hx(es); hx(ec); hx(tau); printf("\n");
    for(int i=0;i<nq;i++) for(int j=0;j<qk_[i];j++){ int r=qr_[i][j]; Ans A; answer(r,es,ec,tau,&A);
      printf("A %d %d %d %c %d",qi_[i],j,r,A.root.kind=='E'?'E':A.root.kind=='X'?'X':'I',A.k); hx(A.tau); hx(A.mass); hx(A.Es); printf(" %d %d",A.np,A.nb); hx(A.minio); printf("\n");
      if(A.root.kind!='E'){ printf("R %d %d",qi_[i],r); hx(A.root.sl); hx(A.root.sh); hx(A.root.cl); hx(A.root.ch); printf("\n"); }
      for(int q=0;q<norder_;q++){ int v=order_[q]; Val *o=&val_[v]; if(!live_[v]) continue;
        printf("N %d %c %c",v,nd[v].op,o->kind?o->kind:'?'); hx(iota_[v]);
        if(o->kind=='E'||o->kind==0){ hx(0); hx(0); hx(0); hx(0); } else { hx(o->sl); hx(o->sh); hx(o->cl); hx(o->ch); } hx(o->wxs); printf("\n"); } }
    return 0; }
  fprintf(stderr,"pln_prune: unknown mode %s\n",mode); return 2; }
