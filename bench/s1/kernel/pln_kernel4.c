/* pln_kernel4.c (P4A, t-2026-12-07-cettapack-sc-p4a-w2-intervals): the exact PLN kernel with the emptiness fix, and
   the P4A interval evaluator (influence-mass pruning, outward-rounded intervals). docs/p4a-w2-intervals.md.

   Exact semantics = pln_kernel3.c (same ops, same bit-exact formulas from tvf3.h, same fold orders) except that "no
   proof" now propagates (P3B finding, order item 4):
     M, C        an empty child -> the node is empty (pln_kernel3 ran modus ponens on the empty node's stored TV)
     V, W        an inconsistent inversion -> empty (as before, premise not evaluated); else an empty premise -> empty
     U           an empty rate child or an empty premise -> empty; an inconsistent inversion -> empty (as before)
     X, R        empty children are no proofs and are skipped; all children empty -> empty (pln_kernel3 folded them in)
   A, B, O, P, F, J, G are unchanged (J and G already propagated). With no empty child anywhere below a node, its value
   is bit-identical to pln_kernel3's.

   usage: pln_kernel4 DAG MAP --exact                t_cert --all format (LOAD, Q, R, W lines; every node evaluated)
          pln_kernel4 DAG MAP --plain                pln_kernel3's query lines (Q qi node s c | Q qi node empty), %.17g
          pln_kernel4 DAG MAP --iv EPS_S EPS_C       P4A interval answers (format below)
          pln_kernel4 DAG MAP --check                structural emptiness == evaluated emptiness on supported nodes
          pln_kernel4 DAG MAP --serve-tv             the served observation, contract observation:full-closure-tv:
                                                     one line per query root (full-closure qN STMT (STV s c)) or ... ())
          pln_kernel4 DAG MAP --serve-iv EPS_S EPS_C contract observation:full-closure-interval:
                                                     (full-closure-interval qN STMT (STV-interval sl sh cl ch)) or ... ())
                                                     (decimal %.17g: round-trips to the certified doubles)
   --iv output (doubles as %a):
     LOAD n | P4A spec=p4a-iv-1 eps_s eps_c K ladder
     Q qi k kb
     A qi j root kind k tau mass E_s nprune nbox      kind E (no proof) | X (exact point) | I (interval); k: ladder
                                                      index (tau = 2^-k), 0 = no pruning
     R qi j root kind sl sh cl ch
     N id op kind iota sl sh cl ch wxs wxc            one per live node of the answer, children first; kind P pruned
                                                      (box = [0,1]x[0,1]) | E empty | X exact | B box; iota = influence
                                                      mass (an upper bound); wxs/wxc = X hull excess (0 otherwise)
   build: gcc -O2 -ffp-contract=off -Wall -o pln_kernel4 pln_kernel4.c -lm */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "tvf3.h"
#include "p4a_iv.h"
typedef struct { char op; int k, *ch; double p[8]; TV tv; int done, empty; } Node;
static Node *nd; static int NN;
static int nq, *qi_, *qk_, **qr_; static char **qkb_, **qst_; static int serve_;
static int branches(int i, TV *P, TV *Q){ Node *n=&nd[i]; double *p=n->p;
  if(n->op=='M'){ P->s=p[0]; P->c=p[1]; Q->s=p[2]; Q->c=p[3]; return 1; }
  if(n->op=='C'){ TV a={p[0],p[1]}, b={p[2],p[3]}, ii={p[4],p[5]}; CTV c=IMPLCTV(a,b,ii); *P=c.pos; *Q=c.neg; return 1; }
  if(n->op=='V'){ TV a={p[0],p[1]}, b={p[2],p[3]}; CTV c={{p[4],p[5]},{p[6],p[7]}}, iv; if(!INV(a,b,c,&iv)) return 0; *P=iv.pos; *Q=iv.neg; return 1; }
  if(n->op=='W'){ TV a={p[0],p[1]}, b={p[2],p[3]}, ii={p[4],p[5]}; CTV c=IMPLCTV(a,b,ii), iv; if(!INV(a,b,c,&iv)) return 0; *P=iv.pos; *Q=iv.neg; return 1; }
  return -1; }
static TV ev(int i){ Node *n=&nd[i]; if(n->done) return n->tv; TV r={0.0,0.0}; int *ch=n->ch;
  switch(n->op){
  case 'L': r=n->tv; break;
  case 'A': r=ev(ch[0]); for(int j=1;j<n->k;j++) r=AND(r,ev(ch[j])); break;
  case 'O': r=OR_ID; for(int j=0;j<n->k;j++) r=OR(r,ev(ch[j])); break;
  case 'B': r=ev(ch[0]); for(int j=1;j<n->k;j++) r=OR(r,ev(ch[j])); break;
  case 'P': r=ORPROJ(ev(ch[0]),ev(ch[1])); break;
  case 'F': { double w=0.0, cs=0.0; for(int j=0;j<n->k;j++){ TV a=ev(ch[j]); w=w+(a.s*a.c); cs=cs+a.c; } r.s=w/cs; r.c=cs/(cs+800.0); } break;
  case 'J': { TV a=ev(ch[0]); if(nd[ch[0]].empty){ n->empty=1; break; } double cn=a.s*c2n(a.c); r.s=a.s; r.c=cn/(cn+800.0); } break;
  case 'G': { TV a=ev(ch[0]); if(nd[ch[0]].empty){ n->empty=1; break; } r.s=1.0-a.s; r.c=a.c; } break;
  case 'M': case 'C': { TV P,Q; branches(i,&P,&Q); TV a=ev(ch[0]); if(nd[ch[0]].empty){ n->empty=1; break; } r=MP(a,P,Q); } break;
  case 'V': case 'W': { TV P,Q; if(!branches(i,&P,&Q)){ n->empty=1; break; } TV a=ev(ch[0]); if(nd[ch[0]].empty){ n->empty=1; break; } r=MP(a,P,Q); } break;
  case 'U': { TV a=ev(ch[1]), b=ev(ch[2]); if(nd[ch[1]].empty||nd[ch[2]].empty){ n->empty=1; break; }
    CTV c={{n->p[0],n->p[1]},{n->p[2],n->p[3]}}, iv; if(!INV(a,b,c,&iv)){ n->empty=1; break; }
    TV x=ev(ch[0]); if(nd[ch[0]].empty){ n->empty=1; break; } r=MP(x,iv.pos,iv.neg); } break;
  case 'R': { int f=0; for(int j=0;j<n->k;j++){ TV b=ev(ch[j]); if(nd[ch[j]].empty) continue; if(!f){ r=b; f=1; } else r= r.c>=b.c? MERGE(r,b):MERGE(b,r); } if(!f) n->empty=1; } break;
  case 'X': { int f=0; for(int j=0;j<n->k;j++){ TV b=ev(ch[j]); if(nd[ch[j]].empty) continue; if(!f){ r=b; f=1; } else if(b.c>r.c) r=b; } if(!f) n->empty=1; } break;
  default: fprintf(stderr,"pln_kernel4: unsupported op %c at node %d\n",n->op,i); exit(5); }
  if(n->empty){ r.s=0.0; r.c=0.0; } n->tv=r; n->done=1; return r; }
/* ---------------- P4A: structural emptiness, supported sub-DAGs, influence mass, interval evaluation ---------------- */
static signed char *semp_, *sup_;   /* -1 unknown */
static int is_mp(char op){ return op=='M'||op=='C'||op=='V'||op=='W'; }
static int semp(int i){ if(semp_[i]>=0) return semp_[i]; Node *n=&nd[i]; int e=0; TV P,Q;
  if(n->op=='L') e=0;
  else if(n->op=='M'||n->op=='C') e=semp(n->ch[0]);
  else if(n->op=='V'||n->op=='W') e = !branches(i,&P,&Q) || semp(n->ch[0]);
  else if(n->op=='X'){ e=1; for(int j=0;j<n->k;j++) if(!semp(n->ch[j])) e=0; }
  else { ev(i); e=n->empty; }   /* other ops: emptiness from evaluation (not used for pruning: they are unsupported) */
  semp_[i]=e; return e; }
static int in01(double x){ return x>=0.0 && x<=1.0; }
static int sup(int i){ if(sup_[i]>=0) return sup_[i]; Node *n=&nd[i]; int s=1, np=0;
  switch(n->op){ case 'L': s=in01(n->tv.s)&&in01(n->tv.c); break; case 'M': np=4; break; case 'C': case 'W': np=6; break; case 'V': np=8; break; case 'X': break; default: s=0; }
  for(int j=0;j<np;j++) if(!in01(n->p[j])) s=0;
  for(int j=0;s&&j<n->k;j++) if(!sup(n->ch[j])) s=0;
  sup_[i]=s; return s; }
typedef struct { char kind; double sl,sh,cl,ch, wxs, wxc; } Val;   /* kind P E X B; 0 = not live */
static int *order_, norder_; static char *seen_;
static void post(int i){ if(seen_[i]) return; seen_[i]=1; for(int j=0;j<nd[i].k;j++) post(nd[i].ch[j]); order_[norder_++]=i; }
static double *iota_; static char *live_, *pr_; static Val *val_;
/* one evaluation of root r with threshold tau (tau <= 0: no pruning) */
static void iv_run(int r, double tau, double *mass, double *Es, int *npr, int *nbox){
  for(int t=0;t<norder_;t++){ int v=order_[t]; iota_[v]=0.0; live_[v]=0; pr_[v]=0; val_[v].kind=0; val_[v].wxs=val_[v].wxc=0.0; }
  iota_[r]=1.0; live_[r]=1;
  for(int t=norder_-1;t>=0;t--){ int v=order_[t]; Node *n=&nd[v]; if(!live_[v]) continue;
    if(v!=r && tau>0.0 && n->op!='L' && !semp(v) && sup(v) && iota_[v]<=tau){ pr_[v]=1; continue; }
    if(semp(v)) continue;            /* empty: its children do not reach the answer through it */
    double g; TV P,Q; int unsup=0;
    if(is_mp(n->op)){ branches(v,&P,&Q); g=sub_up(ivmx(P.s,Q.s),ivmn(P.s,Q.s)); } else if(n->op=='X') g=1.0; else { g=INFINITY; unsup=1; }
    for(int j=0;j<n->k;j++){ int c=n->ch[j]; live_[c]=1; iota_[c] = unsup ? INFINITY : add_up(iota_[c], mul_up(iota_[v],g)); } }
  *mass=0.0; *npr=0; *nbox=0; double xs=0.0, rho=0.0;
  for(int t=0;t<norder_;t++){ int v=order_[t]; Node *n=&nd[v]; Val *o=&val_[v]; if(!live_[v]) continue;
    if(pr_[v]){ o->kind='P'; o->sl=0.0; o->sh=1.0; o->cl=0.0; o->ch=1.0; continue; }
    if(semp(v)){ o->kind='E'; continue; }
    if(n->op=='L'){ o->kind='X'; o->sl=o->sh=n->tv.s; o->cl=o->ch=n->tv.c; continue; }
    if(is_mp(n->op)){ Val *a=&val_[n->ch[0]];
      if(a->kind=='X'){ TV t2=ev(v); o->kind='X'; o->sl=o->sh=t2.s; o->cl=o->ch=t2.c; continue; }
      TV P,Q; branches(v,&P,&Q); Iv A={a->sl,a->sh}, C={a->cl,a->ch};
      Iv s=iv_mps(P.s,Q.s,A), c=iv_mpc(A,C,P.s,P.c,Q.s,Q.c); if(c.l<0.0) c.l=0.0; if(c.h>1.0) c.h=1.0;
      o->kind='B'; o->sl=s.l; o->sh=s.h; o->cl=c.l; o->ch=c.h; continue; }
    if(n->op=='X'){ int allx=1; double m=-1.0; for(int j=0;j<n->k;j++){ Val *a=&val_[n->ch[j]]; if(a->kind=='E') continue; if(a->kind!='X') allx=0; if(a->cl>m) m=a->cl; }
      if(allx){ TV t2=ev(v); o->kind='X'; o->sl=o->sh=t2.s; o->cl=o->ch=t2.c; continue; }
      double sl=2.0, sh=-1.0, ch=-1.0, mws=0.0, mwc=0.0;
      for(int j=0;j<n->k;j++){ Val *a=&val_[n->ch[j]]; if(a->kind=='E' || a->ch<m) continue;
        double ws=sub_dn(a->sh,a->sl), wc=sub_dn(a->ch,a->cl);   /* candidate widths rounded down: the excess is rounded up */
        if(a->sl<sl){ sl=a->sl; } if(a->sh>sh){ sh=a->sh; } if(a->ch>ch){ ch=a->ch; } if(ws>mws){ mws=ws; } if(wc>mwc){ mwc=wc; } }
      o->kind='B'; o->sl=sl; o->sh=sh; o->cl=m; o->ch=ch; o->wxs=ivmx(0.0,sub_up(sub_up(sh,sl),mws)); o->wxc=ivmx(0.0,sub_up(sub_up(ch,m),mwc)); continue; }
    /* unsupported op: never has a pruned descendant (its children get infinite influence) */
    { TV t2=ev(v); if(nd[v].empty) o->kind='E'; else { o->kind='X'; o->sl=o->sh=t2.s; o->cl=o->ch=t2.c; } } }
  /* mass (ascending node id) and the composed strength bound: sum of pruned mass + sum over X hulls of iota*wxs
     + 2^-48 * sum over MP box nodes of iota (rounding slack); C = 0 for {M,C,V,W,X} with constant branches */
  for(int v=0; v<NN; v++){ if(!seen_[v]||!live_[v]) continue; Val *o=&val_[v];
    if(o->kind=='P'){ *mass=add_up(*mass,iota_[v]); (*npr)++; }
    else if(o->kind=='B'){ (*nbox)++; if(nd[v].op=='X') xs=add_up(xs,mul_up(iota_[v],o->wxs)); else rho=add_up(rho,mul_up(iota_[v],0x1p-48)); } }
  *Es=add_up(*mass,add_up(xs,rho)); }
static void post_reset(void){ for(int t=0;t<norder_;t++) seen_[order_[t]]=0; norder_=0; }
static void hexpr(double x){ printf(" %a",x); }
static const char *qstmt(int qi){ for(int i=0;i<nq;i++) if(qi_[i]==qi && qst_[i]) return qst_[i]; return "?"; }
static void iv_query(int qi, int j, int r, double es, double ec){
  post_reset(); post(r); double mass=0, Es=0; int np=0, nb=0, k=0;
  if(serve_ && semp(r)){ printf("(full-closure-interval q%d %s ())\n",qi,qstmt(qi)); return; }
  if(semp(r)){ printf("A %d %d %d E 0 0x0p+0 0x0p+0 0x0p+0 0 0\nR %d %d %d E 0x0p+0 0x0p+0 0x0p+0 0x0p+0\n",qi,j,r,qi,j,r); iv_run(r,0.0,&mass,&Es,&np,&nb); }
  else if(!getenv("P4A_LINEAR")){
    /* the ladder rule: the first k (largest tau = 2^-k) whose answer meets the budget; k = 0 if none before pruning
       stops (np = 0). Pruning shrinks as k grows, so "meets the budget or prunes nothing" is monotone in k and a
       binary search finds the same k as the linear scan (P4A_LINEAR=1 runs the scan; item 6 replacement). */
    int lo=1, hi=61; while(lo<hi){ int mid=(lo+hi)/2; iv_run(r,ldexp(1.0,-mid),&mass,&Es,&np,&nb); Val *o=&val_[r];
      if(o->kind=='E'){ fprintf(stderr,"pln_kernel4: root %d empty under pruning\n",r); exit(6); }
      if(sub_up(o->sh,o->sl)>Es){ fprintf(stderr,"pln_kernel4: COMPOSITION_VIOLATION q%d k=%d\n",qi,mid); exit(7); }
      int ok = np==0 || (Es<=es && mass<=es && sub_up(o->ch,o->cl)<=ec); if(ok) hi=mid; else lo=mid+1; }
    k=lo; if(k<=60){ iv_run(r,ldexp(1.0,-k),&mass,&Es,&np,&nb); if(np==0) k=0; } else k=0;
    if(k==0) iv_run(r,0.0,&mass,&Es,&np,&nb);
    Val *o=&val_[r]; char kd = o->kind=='X' ? 'X' : 'I';
    if(serve_){ printf("(full-closure-interval q%d %s (STV-interval %.17g %.17g %.17g %.17g))\n",qi,qstmt(qi),o->sl,o->sh,o->cl,o->ch); return; }
    printf("A %d %d %d %c %d",qi,j,r,kd,k); hexpr(k?ldexp(1.0,-k):0.0); hexpr(mass); hexpr(Es); printf(" %d %d\n",np,nb);
    printf("R %d %d %d %c",qi,j,r,kd); hexpr(o->sl); hexpr(o->sh); hexpr(o->cl); hexpr(o->ch); printf("\n"); }
  else {
    for(k=1;k<=60;k++){ double tau=ldexp(1.0,-k); iv_run(r,tau,&mass,&Es,&np,&nb); if(np==0){ k=0; break; }
      Val *o=&val_[r]; if(o->kind=='E') { fprintf(stderr,"pln_kernel4: root %d empty under pruning\n",r); exit(6); }
      if(sub_up(o->sh,o->sl)>Es){ fprintf(stderr,"pln_kernel4: COMPOSITION_VIOLATION q%d k=%d width %a > E_s %a\n",qi,k,sub_up(o->sh,o->sl),Es); exit(7); }
      if(getenv("P4A_DEBUG")) fprintf(stderr,"DBG q%d k=%d np=%d mass=%g Es=%g sw=%g cw=%g box=[%.9g,%.9g]x[%.6g,%.6g]\n",qi,k,np,mass,Es,o->sh-o->sl,o->ch-o->cl,o->sl,o->sh,o->cl,o->ch);
      if(Es<=es && mass<=es && sub_up(o->ch,o->cl)<=ec) break; }
    if(k>60) k=0;
    if(k==0) iv_run(r,0.0,&mass,&Es,&np,&nb);
    Val *o=&val_[r]; char kd = o->kind=='X' ? 'X' : 'I';
    if(serve_){ printf("(full-closure-interval q%d %s (STV-interval %.17g %.17g %.17g %.17g))\n",qi,qstmt(qi),o->sl,o->sh,o->cl,o->ch); return; }
    printf("A %d %d %d %c %d",qi,j,r,kd,k); hexpr(k?ldexp(1.0,-k):0.0); hexpr(mass); hexpr(Es); printf(" %d %d\n",np,nb);
    printf("R %d %d %d %c",qi,j,r,kd); hexpr(o->sl); hexpr(o->sh); hexpr(o->cl); hexpr(o->ch); printf("\n"); }
  for(int t=0;t<norder_;t++){ int v=order_[t]; Val *o=&val_[v]; if(!live_[v]) continue;
    printf("N %d %c %c",v,nd[v].op,o->kind); hexpr(iota_[v]);
    if(o->kind=='E'){ hexpr(0.0); hexpr(0.0); hexpr(0.0); hexpr(0.0); } else { hexpr(o->sl); hexpr(o->sh); hexpr(o->cl); hexpr(o->ch); }
    hexpr(o->wxs); hexpr(o->wxc); printf("\n"); } }
static double p4a_now_us(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec*1e6+t.tv_nsec/1e3; }
static double t_start_; static void p4a_prof(const char *what){ if(getenv("P4A_PROFILE")) fprintf(stderr,"P4A_PROFILE %s_us=%.1f\n",what,p4a_now_us()-t_start_); }
int main(int argc,char**argv){
  t_start_=p4a_now_us();
  if(argc<4){ fprintf(stderr,"usage: pln_kernel4 DAG MAP --exact|--plain|--check|--iv EPS_S EPS_C\n"); return 2; }
  FILE *f=fopen(argv[1],"r"); if(!f){ perror("dag"); return 2; }
  char t[4]; int N; if(fscanf(f,"%3s %d",t,&N)!=2||t[0]!='N') return 3; NN=N; nd=calloc(N,sizeof(Node));
  int cap=16; qi_=malloc(cap*sizeof(int)); qk_=malloc(cap*sizeof(int)); qr_=malloc(cap*sizeof(int*)); nq=0;
  while(fscanf(f,"%3s",t)==1){ int id; if(fscanf(f,"%d",&id)!=1) return 3;
    if(t[0]=='Q'){ int k; if(fscanf(f,"%d",&k)!=1) return 3; if(nq==cap){ cap*=2; qi_=realloc(qi_,cap*sizeof(int)); qk_=realloc(qk_,cap*sizeof(int)); qr_=realloc(qr_,cap*sizeof(int*)); }
      qi_[nq]=id; qk_[nq]=k; qr_[nq]=malloc((k?k:1)*sizeof(int)); for(int j=0;j<k;j++) if(fscanf(f,"%d",&qr_[nq][j])!=1) return 3; nq++; continue; }
    if(id<0||id>=N) return 4;
    Node *n=&nd[id]; n->op=t[0];
    if(t[0]=='L'){ if(fscanf(f,"%lf %lf",&n->tv.s,&n->tv.c)!=2) return 3; }
    else if(t[0]=='C'||t[0]=='W'||t[0]=='V'){ int np=t[0]=='V'?8:6; n->k=1; n->ch=malloc(sizeof(int)); if(fscanf(f,"%d",n->ch)!=1) return 3; for(int j=0;j<np;j++) if(fscanf(f,"%lf",&n->p[j])!=1) return 3; }
    else if(t[0]=='P'){ n->k=2; n->ch=malloc(2*sizeof(int)); if(fscanf(f,"%d %d",&n->ch[0],&n->ch[1])!=2) return 3; }
    else if(t[0]=='U'){ n->k=3; n->ch=malloc(3*sizeof(int)); if(fscanf(f,"%d %d %d %lf %lf %lf %lf",&n->ch[0],&n->ch[1],&n->ch[2],&n->p[0],&n->p[1],&n->p[2],&n->p[3])!=7) return 3; }
    else if(t[0]=='M'){ n->k=1; n->ch=malloc(sizeof(int)); if(fscanf(f,"%d %lf %lf %lf %lf",n->ch,&n->p[0],&n->p[1],&n->p[2],&n->p[3])!=5) return 3; }
    else { if(fscanf(f,"%d",&n->k)!=1) return 3; n->ch=malloc((n->k?n->k:1)*sizeof(int)); for(int j=0;j<n->k;j++) if(fscanf(f,"%d",&n->ch[j])!=1) return 3; } }
  fclose(f);
  qkb_=calloc(nq?nq:1,sizeof(char*)); qst_=calloc(nq?nq:1,sizeof(char*));
  FILE *m=fopen(argv[2],"r"); if(m){ char *line=NULL; size_t ln=0;
    while(getline(&line,&ln,m)>0){ if(strncmp(line,"Q ",2)) continue; int q, off=0; char kb[4096]; if(sscanf(line,"Q %d %4095s %n",&q,kb,&off)!=2) continue;
      char *st=line+off, *ex=strstr(st," exp "); if(ex) *ex=0; else { size_t L=strlen(st); while(L&&(st[L-1]=='\n'||st[L-1]==' ')) st[--L]=0; }
      for(int i=0;i<nq;i++) if(qi_[i]==q && !qkb_[i]){ qkb_[i]=strdup(kb); qst_[i]=strdup(st); } }
    free(line); fclose(m); }
  semp_=malloc(N); sup_=malloc(N); memset(semp_,-1,N); memset(sup_,-1,N); p4a_prof("parse");
  if(!strcmp(argv[3],"--plain")){
    for(int i=0;i<nq;i++){ for(int j=0;j<qk_[i];j++){ int a=qr_[i][j]; TV r=ev(a); if(nd[a].empty) printf("Q %d %d empty\n",qi_[i],a); else printf("Q %d %d %.17g %.17g\n",qi_[i],a,r.s,r.c); } if(!qk_[i]) printf("Q %d none\n",qi_[i]); }
    return 0; }
  if(!strcmp(argv[3],"--exact")){ printf("LOAD %d\n",nq);
    for(int i=0;i<nq;i++){ printf("Q %d %d %s\n",qi_[i],qk_[i],qkb_[i]?qkb_[i]:"-");
      for(int j=0;j<qk_[i];j++){ int a=qr_[i][j]; TV r=ev(a); printf("R %d %d %d %d %a %a\n",qi_[i],j,a,nd[a].empty,r.s,r.c); } }
    for(int i=0;i<N;i++) if(nd[i].op) ev(i);
    for(int i=0;i<N;i++){ if(!nd[i].done) continue; printf("W %d %c %d %a %a\n",i,nd[i].op,nd[i].empty,nd[i].tv.s,nd[i].tv.c); }
    return 0; }
  if(!strcmp(argv[3],"--check")){ int bad=0, n=0;
    for(int i=0;i<N;i++){ if(!nd[i].op) continue; ev(i); if(!sup(i)) continue; n++; if(semp(i)!=nd[i].empty){ bad++; printf("MISMATCH node %d op %c semp %d ev %d\n",i,nd[i].op,semp(i),nd[i].empty); } }
    printf("CHECK supported=%d mismatches=%d\n",n,bad); return bad?1:0; }
  if(!strcmp(argv[3],"--serve-tv")){
    for(int i=0;i<nq;i++) for(int j=0;j<qk_[i];j++){ int a=qr_[i][j]; TV r=ev(a);
      if(nd[a].empty) printf("(full-closure q%d %s ())\n",qi_[i],qst_[i]?qst_[i]:"?"); else printf("(full-closure q%d %s (STV %.17g %.17g))\n",qi_[i],qst_[i]?qst_[i]:"?",r.s,r.c); }
    return 0; }
  if(!strcmp(argv[3],"--serve-iv")) serve_=1;
  if((!strcmp(argv[3],"--iv")||serve_) && argc>=6){ double es=strtod(argv[4],NULL), ec=strtod(argv[5],NULL);
    order_=malloc(N*sizeof(int)); seen_=calloc(N,1); iota_=malloc(N*sizeof(double)); live_=calloc(N,1); pr_=calloc(N,1); val_=calloc(N,sizeof(Val));
    for(int i=0;i<N;i++) if(nd[i].op) ev(i);
    p4a_prof("exact_eval");
    if(!serve_){ printf("LOAD %d\nP4A spec=p4a-iv-1",nq); hexpr(es); hexpr(ec); printf(" %d 2^-k\n",P4A_K); }
    for(int i=0;i<nq;i++){ if(!serve_) printf("Q %d %d %s\n",qi_[i],qk_[i],qkb_[i]?qkb_[i]:"-"); for(int j=0;j<qk_[i];j++) iv_query(qi_[i],j,qr_[i][j],es,ec); }
    fflush(stdout); p4a_prof("ladder_and_print"); return 0; }
  fprintf(stderr,"pln_kernel4: unknown mode %s\n",argv[3]); return 2; }
