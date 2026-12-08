/* pln_td.c (P4D, t-2026-12-08-cettapack-sc-p4d-weak-family): a top-down certified pruned kernel for tree-shaped closures,
   docs/p4d-weak-family.md section 3. Not on any served path. Includes P4C's pln_prune.c unchanged (its exact kernel ev(),
   the P4A/P4C box arithmetic and its full-DAG pruned kernel, still reachable through --p4c-*).

   Why a new kernel: P4C's pruned kernel touches the whole closure on every ladder step (post-order, influence pass over all
   nodes), so it cannot be faster than one exact evaluation. This one expands nodes from the root and never touches a node
   below a pruned one, so its cost is proportional to the live region plus the pruned frontier.

   spec p4d-td-1 (the replayer, p4d_replay.py, checks every item):
   - domain guard (once per DAG, at load): every node is L, A or M and every L strength/confidence and M branch parameter
     is in [0,1]. Then no node can be empty and every value lies in [0,1] (P2H's nonnegative weight domain), so every
     non-root, non-L node is prunable. Without the guard the kernel refuses (exit 8).
   - tree: within one answer, every expanded or pruned node is reached from exactly one parent; a second arrival refuses
     the answer (exit 9). On a tree, the top-down influence (product of gains along the one path) equals P4C's
     sum-over-paths influence with pruned nodes not propagating.
   - strength upper bounds (local, sound for the kernel's doubles):
       U0(L) = s, U0(M) = min(1, up(max(P.s, N.s) + 2^-51)), U0(other) = 1
       U1(A) = min(1, U0(c0) * prod_{j>=1} U0(cj) * (1 + 2^-52))   (outward; one RN per AND step)
       U2(M with child a) = min(1, up(max(N.s, P.s U1(a) + N.s (1 - U1(a))) + 2^-51)), U2(L) = s, U2(other) = 1
     The kernel's double for M is RN-evaluated P.s a + N.s (1 - a) with a in [0, U1(a)]: affine in a, so its real value is
     at most the larger end, and the evaluation error is below 2^-51 (P4A_EPS_S).
   - gains: M: |P.s - N.s| (P4C); A, child j: prod_{i != j} U2(ci) (product rule: d(prod)/d(cj) = prod_{i != j} ci, and
     every box of ci is clipped to <= U2(ci)); P4D_GAIN=one gives P4C's gain 1 (ablation).
   - confidence floor: an M node's confidence is conf_from_var(..) >= 0.000001 (tvf3.h: mx(0.000001, ..), or 0.9999), so a
     pruned M node's box is [0, U2] x [0.000001, 1] (other pruned nodes [0, U2] x [0, 1]). Without the floor a pruned
     input's confidence interval contains 0, where AND's confidence jumps to 0, and every enclosing confidence is vacuous.
   - conf_from_var enclosed monotonically (td_cfv below), not by P4A's decoupled form.
   - boxes: P4C's (product or Frechet And, P4A's MP strength and K = 32 confidence), then the strength upper end of every
     M box clipped to U2; a pruned node's box is [0, U2] x [floor, 1] (below).
   - composition: for every A box, wx = max(0, width - sum_j g_j width(cj)) (outward), so that width(A) <= sum g w + wx
     holds by construction in both enclosures; E_s = mass + sum iota wx + sum iota slack (slack as P4C: MP 2^-48,
     A (k-1) 2^-51), mass = sum of the pruned nodes' influences (each pruned box has width <= 1).
   - ladder: tau = 2^-k for k = 1, 2, .. 60 in turn; a step whose mass exceeds eps_s is rejected before any box is
     evaluated; the first k with mass <= eps_s, E_s <= eps_s and confidence width <= eps_c is served. A step that prunes
     nothing (the whole closure is live), an exhausted ladder, or a fifth box step (P4D_MAXBOX=4 box steps at most: a
     cost cap, since each failed box step costs about 300 point evaluations per box) gives the exact answer (k = 0).

   usage: pln_td DAG MODE ...   (P4C_AND=frechet for the Frechet enclosure, P4D_GAIN=one for gain-1 And)
     --exact R | --sonly R      P4C's exact kernel (unchanged)
     --size                     per query: closure size by op and whether it is a tree (lines S ...)
     --prune EPS_S EPS_C R      lines  P qi root ns k tau mass E_s np nbox min_pruned_iota sl sh cl ch   (P4C's columns)
                                then   I qi root live ladder_steps box_steps exact_fallback   (P4D extras)
     --cert EPS_S EPS_C         certificate for p4d_replay.py: header P4D, A and R per answer, N per touched node
                                (N id op kind iota sl sh cl ch wx u2)
     --p4c-prune ... / --p4c-cert ...   P4C's full-DAG kernel (gain 1, no clipping) for comparison
   build: gcc -O2 -ffp-contract=off -Wno-unused-function -I../../s1/kernel -o pln_td pln_td.c -lm */
#define main p4c_main
#include "../p4c/pln_prune.c"
#undef main


/* confidence enclosures for td (spec p4d-td-1). P4A's iv_cfv encloses n/(n+800) as [nl/(nh+800), nh/(nl+800)], taking
   the two occurrences of n independently; when the variance interval is wide (nh >> nl) that lower end is near 0 even
   for a tight n. n/(n+800) is increasing in n (n > -800), so [nl/(nl+800), nh/(nh+800)] (outward) encloses it and is
   the exact range. td uses this monotone form, through its own copies of P4A's iv_mpc1/iv_mpc and P4C's and_box
   (otherwise unchanged); P4A's served header and P4C's kernel are untouched. */
static Iv td_cfv(Iv S, Iv V){ Iv mv=iv_xx1(S); Iv v={ ivmn(V.l,mv.l), ivmn(V.h,mv.h) }; Iv r;
  if(V.h<=0.0){ r.l=0.9999; r.h=0.9999; return r; }
  if(v.l<=0.0){ r.l=0.000001; r.h=1.0; }
  else { double ql=div_dn(mv.l,v.h), qh=div_up(mv.h,v.l); double nl=sub_dn(ql,1.0), nh=sub_up(qh,1.0);
    double lo = nl<=0.0 ? 0.000001 : ivmx(0.000001, div_dn(nl,add_up(nl,800.0)));
    double hi = nh<=0.0 ? 0.000001 : ivmx(0.000001, div_up(nh,add_dn(nh,800.0)));
    r.l=lo; r.h=hi; }
  if(V.l<=0.0){ r.l=ivmn(r.l,0.9999); r.h=ivmx(r.h,0.9999); }
  return r; }
static Iv td_mpc1(Iv A, Iv C, double bsa,double bca,double bsn,double bcn){
  double Va=ivar(bsa,bca), Vna=ivar(bsn,bcn); Iv Vz=iv_ivar(A,C); Iv sB=iv_mps(bsa,bsn,A);
  Iv as2={ mul_dn(A.l,A.l), mul_up(A.h,A.h) }; Iv om={ sub_dn(1.0,A.h), sub_up(1.0,A.l) }; Iv om2={ mul_dn(om.l,om.l), mul_up(om.h,om.h) };
  double d=bsa-bsn, d2=d*d, VV=Va+Vna;
  Iv T1={ mul_dn(as2.l,Va), mul_up(as2.h,Va) }, T2={ mul_dn(om2.l,Vna), mul_up(om2.h,Vna) };
  Iv T3={ mul_dn(d2,Vz.l), mul_up(d2,Vz.h) }, T4={ mul_dn(Vz.l,VV), mul_up(Vz.h,VV) };
  Iv V={ add_dn(T1.l,add_dn(T2.l,add_dn(T3.l,T4.l))), add_up(T1.h,add_up(T2.h,add_up(T3.h,T4.h))) };
  return td_cfv(sB,V); }
static Iv td_mpc(Iv A, Iv C, double bsa,double bca,double bsn,double bcn){
  int K = A.h>A.l ? P4A_K : 1; double w=A.h-A.l; Iv r={ 2.0, -1.0 };
  for(int k=0;k<K;k++){ double x0 = k==0 ? A.l : ivmn(A.l+(w*k)/K, A.h), x1 = k==K-1 ? A.h : ivmn(A.l+(w*(k+1))/K, A.h);
    Iv P={x0,x1}; Iv q=td_mpc1(P,C,bsa,bca,bsn,bcn); if(q.l<r.l) r.l=q.l; if(q.h>r.h) r.h=q.h; }
  return r; }
static void td_and_box(const Val *a, const Val *b, Val *o){
  Iv S={ mul_dn(a->sl,b->sl), mul_up(a->sh,b->sh) }; Iv C;
  if(a->ch<=0.0||b->ch<=0.0){ C.l=0.0; C.h=0.0; }
  else { Iv S1={a->sl,a->sh}, C1={ivmx(a->cl,0x1p-1074),a->ch}, S2={b->sl,b->sh}, C2={ivmx(b->cl,0x1p-1074),b->ch};
    Iv V1=iv_ivar(S1,C1), V2=iv_ivar(S2,C2);
    Iv s1q={ mul_dn(S1.l,S1.l), mul_up(S1.h,S1.h) }, s2q={ mul_dn(S2.l,S2.l), mul_up(S2.h,S2.h) };
    Iv V={ add_dn(mul_dn(V1.l,V2.l),add_dn(mul_dn(V1.l,s2q.l),mul_dn(s1q.l,V2.l))), add_up(mul_up(V1.h,V2.h),add_up(mul_up(V1.h,s2q.h),mul_up(s1q.h,V2.h))) };
    C=td_cfv(S,V); if(a->cl<=0.0||b->cl<=0.0) C.l=0.0; }
  if(C.l<0.0) C.l=0.0; if(C.h>1.0) C.h=1.0;
  o->kind='B'; o->sl=S.l; o->sh=S.h; o->cl=C.l; o->ch=C.h; o->wxs=0.0; }

static int GAIN_ONE, DEBUG_, MAXBOX_=4, U2NC_;   /* U2NC_ (P4D_U2_NOCACHE=1): forget every U2 after each answer (timing control) */
static double *u2c_;                  /* U2 memo (local function of a node and its descendants to depth 3; static per DAG) */
static int *stamp_, pass_id;          /* tree check */
static int *lst_, nlst_;              /* nodes touched by the current pass, in pre-order (reverse = children first) */
static int *stk_;
static double mass_, minpr_; static int npr_;

static double u0(int v){ Node *n=&nd[v]; if(n->op=='L') return n->tv.s; if(n->op=='M') return ivmn(1.0,add_up(ivmx(n->p[0],n->p[2]),0x1p-51)); return 1.0; }
static double u1(int v){ Node *n=&nd[v]; if(n->op!='A') return u0(v);
  double u=u0(n->ch[0]); for(int j=1;j<n->k;j++) u=mul_up(mul_up(u,u0(n->ch[j])),1.0+0x1p-52); return ivmn(1.0,u); }
static double u2(int v){ if(!(u2c_[v]<0.0)) return u2c_[v]; Node *n=&nd[v]; double u;
  if(n->op=='L') u=n->tv.s;
  else if(n->op=='M'){ double a=u1(n->ch[0]), P=n->p[0], Q=n->p[2];
    double hi=add_up(mul_up(P,a),mul_up(Q,sub_up(1.0,a))); u=ivmn(1.0,add_up(ivmx(Q,hi),0x1p-51)); }
  else u=1.0;
  u2c_[v]=u; return u; }
static double gainA(int v, int j){ if(GAIN_ONE) return 1.0; Node *n=&nd[v]; double g=1.0;
  for(int i=0;i<n->k;i++) if(i!=j) g=mul_up(g,u2(n->ch[i])); return g; }

static int domain_guard(void){
  for(int i=0;i<NN;i++){ Node *n=&nd[i];
    if(n->op=='L'){ if(!in01(n->tv.s)||!in01(n->tv.c)) return 0; }
    else if(n->op=='M'){ for(int j=0;j<4;j++) if(!in01(n->p[j])) return 0; }
    else if(n->op!='A') return 0; }
  return 1; }

static void td_reset(void){ for(int t=0;t<nlst_;t++){ int v=lst_[t]; live_[v]=0; pr_[v]=0; val_[v].kind=0; val_[v].wxs=0.0; } nlst_=0; }
static void memo_clear(void){ for(int t=0;t<nlst_;t++){ int v=lst_[t]; nd[v].done=0; nd[v].empty=0; } }
/* one top-down pass at tau (tau <= 0: no pruning). Returns 0, or 9 if a node is reached twice. */
static int td_pass(int r, double tau){
  td_reset(); pass_id++; mass_=0.0; npr_=0; minpr_=INFINITY; int sp=0;
  stk_[sp++]=r; iota_[r]=1.0; stamp_[r]=pass_id;
  while(sp){ int v=stk_[--sp]; Node *n=&nd[v]; lst_[nlst_++]=v; live_[v]=1;
    if(v!=r && n->op!='L' && tau>0.0 && iota_[v]<=tau){ pr_[v]=1; mass_=add_up(mass_,iota_[v]); npr_++; if(iota_[v]<minpr_) minpr_=iota_[v]; continue; }
    if(n->op=='L') continue;
    double gm = n->op=='M' ? sub_up(ivmx(n->p[0],n->p[2]),ivmn(n->p[0],n->p[2])) : 0.0;
    for(int j=n->k-1;j>=0;j--){ int c=n->ch[j]; if(stamp_[c]==pass_id) return 9; stamp_[c]=pass_id;
      double g = n->op=='M' ? gm : gainA(v,j); iota_[c]=mul_up(iota_[v],g); stk_[sp++]=c; } }
  return 0; }
/* boxes over the touched nodes, children first; returns E_s */
static double td_boxes(void){ double xs=0.0, rho=0.0;
  for(int t=nlst_-1;t>=0;t--){ int v=lst_[t]; Node *n=&nd[v]; Val *o=&val_[v];
    if(pr_[v]){ o->kind='P'; o->sl=0.0; o->sh=u2(v); o->cl= n->op=='M' ? 0.000001 : 0.0; o->ch=1.0; o->wxs=0.0; continue; }
    if(n->op=='L'){ pointv(o,n->tv); continue; }
    int allx=1; for(int j=0;j<n->k;j++) if(val_[n->ch[j]].kind!='X') allx=0;
    if(allx){ pointv(o,ev(v)); continue; }
    if(n->op=='M'){ Val *a=&val_[n->ch[0]]; Iv A={a->sl,a->sh}, C={a->cl,a->ch};
      Iv s=iv_mps(n->p[0],n->p[2],A), c=td_mpc(A,C,n->p[0],n->p[1],n->p[2],n->p[3]); if(c.l<0.0) c.l=0.0; if(c.h>1.0) c.h=1.0;
      double U=u2(v); if(s.h>U) s.h=U;
      o->kind='B'; o->sl=s.l; o->sh=s.h; o->cl=c.l; o->ch=c.h; o->wxs=0.0;
      rho=add_up(rho,mul_up(iota_[v],0x1p-48)); continue; }
    /* A */
    Val acc=val_[n->ch[0]]; for(int j=1;j<n->k;j++){ Val r2; td_and_box(&acc,&val_[n->ch[j]],&r2); acc=r2; }
    if(FRECHET){ double sl=0.0, sh=1.0; int k=n->k;
      for(int j=0;j<k;j++){ Val *a=&val_[n->ch[j]]; sl=add_dn(sl,a->sl); if(a->sh<sh) sh=a->sh; }
      sl=sub_dn(sl,(double)(k-1)); sl=iv_rdn(sl); if(sl<0.0) sl=0.0; sh=iv_rup(sh); if(sh>1.0) sh=1.0; acc.sl=sl; acc.sh=sh; }
    double gw=0.0; for(int j=0;j<n->k;j++){ Val *a=&val_[n->ch[j]]; gw=add_dn(gw,mul_dn(gainA(v,j),sub_dn(a->sh,a->sl))); }
    double wx=ivmx(0.0,sub_up(sub_up(acc.sh,acc.sl),gw));
    o->kind='B'; o->sl=acc.sl; o->sh=acc.sh; o->cl=acc.cl; o->ch=acc.ch; o->wxs=wx;
    xs=add_up(xs,mul_up(iota_[v],wx)); rho=add_up(rho,mul_up(iota_[v],(double)(n->k-1)*0x1p-51)); }
  return add_up(mass_,add_up(xs,rho)); }
typedef struct { int k, steps, boxsteps, fallback, live; double tau, mass, Es, minpr; int np, nb; Val root; } TAns;
static void td_answer_(int r, double es, double ec, TAns *A);
static void td_answer(int r, double es, double ec, TAns *A){ td_answer_(r,es,ec,A);
  if(U2NC_){ for(int t=0;t<nlst_;t++){ int v=lst_[t]; u2c_[v]=-1.0; Node *n=&nd[v]; for(int j=0;j<n->k;j++) u2c_[n->ch[j]]=-1.0; } } }
static void td_answer_(int r, double es, double ec, TAns *A){
  A->steps=A->boxsteps=A->fallback=0; int k;
  for(k=1;k<=60;k++){ double tau=ldexp(1.0,-k); A->steps++;
    if(td_pass(r,tau)){ fprintf(stderr,"pln_td: NOT_A_TREE root %d (a node is reached twice)\n",r); exit(9); }
    if(npr_==0) break;                         /* the whole closure is live: exact */
    if(DEBUG_) fprintf(stderr,"pass k=%d live=%d np=%d mass=%g\n",k,nlst_,npr_,mass_);
    if(mass_>es) continue;
    if(A->boxsteps>=MAXBOX_){ A->fallback=2; break; }   /* ladder policy: at most MAXBOX_ box steps, then exact */
    A->boxsteps++; double E=td_boxes(); Val *o=&val_[r];
    if(DEBUG_>1){ int v=r; while(1){ Val *b=&val_[v]; fprintf(stderr,"  node %d %c kind %c iota %g s[%.10g,%.10g] c[%.10g,%.10g] u2 %g\n",v,nd[v].op,b->kind,iota_[v],b->sl,b->sh,b->cl,b->ch,u2(v)); if(b->kind!='B') break; int nx=-1; for(int j=0;j<nd[v].k;j++){ char kk=val_[nd[v].ch[j]].kind; if(kk=='B'||kk=='P'){ nx=nd[v].ch[j]; break; } } if(nx<0) break; v=nx; } }
    if(DEBUG_) fprintf(stderr,"step k=%d live=%d np=%d mass=%g E=%g sw=%g cw=%g root s[%.17g,%.17g] c[%.17g,%.17g]\n",k,nlst_,npr_,mass_,E,o->sh-o->sl,o->ch-o->cl,o->sl,o->sh,o->cl,o->ch);
    if(sub_up(o->sh,o->sl)>E){ fprintf(stderr,"pln_td: COMPOSITION_VIOLATION root %d k=%d\n",r,k); exit(7); }
    if(E<=es && sub_up(o->ch,o->cl)<=ec){ A->k=k; A->tau=tau; A->mass=mass_; A->Es=E; A->np=npr_; A->minpr=minpr_; A->root=*o; A->live=nlst_;
      int nb=0; for(int t=0;t<nlst_;t++) if(val_[lst_[t]].kind=='B') nb++; A->nb=nb; memo_clear(); return; }
    memo_clear(); }
  /* exact answer: the whole closure (no pruning) */
  if(k>60) A->fallback=1;   /* fallback: 0 nothing pruned at some tau (whole closure live), 1 ladder exhausted, 2 box-step cap */
  memo_clear(); if(td_pass(r,0.0)){ fprintf(stderr,"pln_td: NOT_A_TREE root %d\n",r); exit(9); }
  TV t=ev(r); A->k=0; A->tau=0.0; A->mass=0.0; A->Es=0.0; A->np=0; A->nb=0; A->minpr=INFINITY; pointv(&A->root,t); A->live=nlst_;
  for(int q=0;q<nlst_;q++){ int v=lst_[q]; pointv(&val_[v],ev(v)); }
  memo_clear(); }

int main(int argc,char**argv){
  if(argc<3){ fprintf(stderr,"usage: pln_td DAG MODE ... (see the header)\n"); return 2; }
  const char *mode=argv[2];
  if(!strncmp(mode,"--p4c-",6)||!strcmp(mode,"--exact")||!strcmp(mode,"--sonly")){ char m[64]; snprintf(m,sizeof m,"--%s",mode+(mode[2]=='p'&&mode[3]=='4'?6:2)); argv[2]=m; return p4c_main(argc,argv); }
  FRECHET = getenv("P4C_AND") && !strcmp(getenv("P4C_AND"),"frechet");
  GAIN_ONE = getenv("P4D_GAIN") && !strcmp(getenv("P4D_GAIN"),"one"); DEBUG_ = getenv("P4D_DEBUG") ? atoi(getenv("P4D_DEBUG")) : 0;
  if(getenv("P4D_MAXBOX")) MAXBOX_=atoi(getenv("P4D_MAXBOX"));
  U2NC_ = getenv("P4D_U2_NOCACHE") && !strcmp(getenv("P4D_U2_NOCACHE"),"1");
  FILE *f=fopen(argv[1],"r"); if(!f){ perror("dag"); return 2; }
  char t[4]; int N; if(fscanf(f,"%3s %d",t,&N)!=2||t[0]!='N') return 3; NN=N; nd=calloc(N?N:1,sizeof(Node));
  int cap=16; qi_=malloc(cap*sizeof(int)); qk_=malloc(cap*sizeof(int)); qr_=malloc(cap*sizeof(int*)); nq=0;
  while(fscanf(f,"%3s",t)==1){ int id; if(fscanf(f,"%d",&id)!=1) return 3;
    if(t[0]=='Q'){ int k; if(fscanf(f,"%d",&k)!=1) return 3; if(nq==cap){ cap*=2; qi_=realloc(qi_,cap*sizeof(int)); qk_=realloc(qk_,cap*sizeof(int)); qr_=realloc(qr_,cap*sizeof(int*)); }
      qi_[nq]=id; qk_[nq]=k; qr_[nq]=malloc((k?k:1)*sizeof(int)); for(int j=0;j<k;j++) if(fscanf(f,"%d",&qr_[nq][j])!=1) return 3; nq++; continue; }
    if(id<0||id>=N) return 4; Node *n=&nd[id]; n->op=t[0];
    if(t[0]=='L'){ if(fscanf(f,"%lf %lf",&n->tv.s,&n->tv.c)!=2) return 3; }
    else if(t[0]=='M'){ n->k=1; n->ch=malloc(sizeof(int)); if(fscanf(f,"%d %lf %lf %lf %lf",n->ch,&n->p[0],&n->p[1],&n->p[2],&n->p[3])!=5) return 3; }
    else if(t[0]=='A'){ if(fscanf(f,"%d",&n->k)!=1) return 3; n->ch=malloc((n->k?n->k:1)*sizeof(int)); for(int j=0;j<n->k;j++) if(fscanf(f,"%d",&n->ch[j])!=1) return 3; }
    else { fprintf(stderr,"pln_td: op %c outside the domain guard (L A M)\n",t[0]); return 8; } }
  fclose(f);
  if(!domain_guard()){ fprintf(stderr,"pln_td: domain guard failed (a parameter outside [0,1])\n"); return 8; }
  iota_=malloc(N*sizeof(double)); live_=calloc(N,1); pr_=calloc(N,1); val_=calloc(N,sizeof(Val)); u2c_=malloc(N*sizeof(double));
  for(int i=0;i<N;i++) u2c_[i]=-1.0; stamp_=calloc(N,sizeof(int)); lst_=malloc(N*sizeof(int)); stk_=malloc(N*sizeof(int)); pass_id=0;
  if(!strcmp(mode,"--size")){   /* structure check: closure size of every query root, and that it is a tree */
    for(int i=0;i<nq;i++) for(int j=0;j<qk_[i];j++){ int r=qr_[i][j]; int e=td_pass(r,0.0); int nl=0,nm=0,na=0;
      for(int t=0;t<nlst_;t++){ char op=nd[lst_[t]].op; nl+=op=='L'; nm+=op=='M'; na+=op=='A'; }
      printf("S %d %d closure %d L %d M %d A %d tree %s\n",qi_[i],r,nlst_,nl,nm,na,e?"NO":"yes"); td_reset(); }
    return 0; }
  if(!strcmp(mode,"--prune")){ double es=strtod(argv[3],NULL), ec=strtod(argv[4],NULL); int R=atoi(argv[5]); double *tt=malloc(R*sizeof(double));
    for(int i=0;i<nq;i++) for(int j=0;j<qk_[i];j++){ int r=qr_[i][j]; TAns A;
      for(int k=0;k<R;k++){ double a=now_ns(); td_answer(r,es,ec,&A); tt[k]=now_ns()-a; }
      printf("P %d %d %.0f %d",qi_[i],r,median(tt,R),A.k); hx(A.tau); hx(A.mass); hx(A.Es); printf(" %d %d",A.np,A.nb); hx(A.minpr);
      hx(A.root.sl); hx(A.root.sh); hx(A.root.cl); hx(A.root.ch); printf("\n");
      printf("I %d %d %d %d %d %d\n",qi_[i],r,A.live,A.steps,A.boxsteps,A.fallback); fflush(stdout); }
    return 0; }
  if(!strcmp(mode,"--cert")){ double es=strtod(argv[3],NULL), ec=strtod(argv[4],NULL);
    printf("P4D spec=p4d-td-1 and=%s gain=%s",FRECHET?"frechet":"product",GAIN_ONE?"one":"u2"); hx(es); hx(ec); printf("\n");
    for(int i=0;i<nq;i++) for(int j=0;j<qk_[i];j++){ int r=qr_[i][j]; TAns A; td_answer(r,es,ec,&A);
      printf("A %d %d %d %c %d",qi_[i],j,r,'I',A.k); hx(A.tau); hx(A.mass); hx(A.Es); printf(" %d %d",A.np,A.nb); hx(A.minpr); printf(" %d\n",A.live);
      printf("R %d %d",qi_[i],r); hx(A.root.sl); hx(A.root.sh); hx(A.root.cl); hx(A.root.ch); printf("\n");
      if(A.k==0){ td_reset(); continue; }   /* exact answers: no node records (checked against the oracle by p4c_table.py) */
      /* re-run the served step to print its nodes */
      td_pass(r,A.tau); td_boxes(); memo_clear();
      for(int q=0;q<nlst_;q++){ int v=lst_[q]; Val *o=&val_[v];
        printf("N %d %c %c",v,nd[v].op,o->kind); hx(iota_[v]); hx(o->sl); hx(o->sh); hx(o->cl); hx(o->ch); hx(o->wxs); hx(u2(v)); printf("\n"); }
      td_reset(); }
    return 0; }
  fprintf(stderr,"pln_td: unknown mode %s\n",mode); return 2; }
