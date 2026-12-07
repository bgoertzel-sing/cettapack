/* fe_check: fast edit-coverage check (sc-fe, opt-in). Decides in milliseconds whether an edited program stays
   inside what the base program's routed cache entry covers, so the edited file may route before its own chainer run.
   fe_check record BASE_PROGRAM REC_DIR      -> REC_DIR/{base.metta,spans.bin,mapped.txt}  (deps.txt + flags.txt: fe_base.py)
   fe_check check  REC_DIR EDITED_PROGRAM    -> one line: FE covered|not_covered reason=.. ms=.. base=[a,b) new=[c,d) kbs=..
   covered iff: base flags ok (routed, no specializing predicate in program, imports or loaded config), every dep file
   (import closure, chainer image .metta incl. logic_config + logic_configs/, lib/) has its recorded sha256, the
   changed forms (common prefix/suffix diff of top-level forms) are compileadd or query forms only (no directive
   change), mention no specializing predicate, and every head functor they use (relevance.py heads: connectives and
   Exists bodies flattened) is in the base KB's relevance map, with no variable heads in that KB. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#include <sys/stat.h>
/* ---- sha256 (FIPS 180-4) ---- */
typedef struct { uint32_t h[8]; uint64_t len; unsigned char b[64]; size_t n; } Sha;
static const uint32_t K256[64]={0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
#define ROR(x,n) (((x)>>(n))|((x)<<(32-(n))))
static void sha_blk(Sha *s, const unsigned char *p){
  uint32_t w[64],a,b,c,d,e,f,g,h; for(int i=0;i<16;i++) w[i]=(uint32_t)p[4*i]<<24|(uint32_t)p[4*i+1]<<16|(uint32_t)p[4*i+2]<<8|p[4*i+3];
  for(int i=16;i<64;i++){ uint32_t s0=ROR(w[i-15],7)^ROR(w[i-15],18)^(w[i-15]>>3), s1=ROR(w[i-2],17)^ROR(w[i-2],19)^(w[i-2]>>10); w[i]=w[i-16]+s0+w[i-7]+s1; }
  a=s->h[0];b=s->h[1];c=s->h[2];d=s->h[3];e=s->h[4];f=s->h[5];g=s->h[6];h=s->h[7];
  for(int i=0;i<64;i++){ uint32_t t1=h+(ROR(e,6)^ROR(e,11)^ROR(e,25))+((e&f)^(~e&g))+K256[i]+w[i], t2=(ROR(a,2)^ROR(a,13)^ROR(a,22))+((a&b)^(a&c)^(b&c)); h=g;g=f;f=e;e=d+t1;d=c;c=b;b=a;a=t1+t2; }
  s->h[0]+=a;s->h[1]+=b;s->h[2]+=c;s->h[3]+=d;s->h[4]+=e;s->h[5]+=f;s->h[6]+=g;s->h[7]+=h;
}
static void sha_init(Sha *s){ static const uint32_t H0[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19}; memcpy(s->h,H0,32); s->len=0; s->n=0; }
static void sha_up(Sha *s, const void *v, size_t n){ const unsigned char *p=v; s->len+=n; while(n){ size_t k=64-s->n; if(k>n) k=n; memcpy(s->b+s->n,p,k); s->n+=k; p+=k; n-=k; if(s->n==64){ sha_blk(s,s->b); s->n=0; } } }
static void sha_hex(Sha *s, char out[65]){
  uint64_t bits=s->len*8; unsigned char pad=0x80, z=0; sha_up(s,&pad,1); while(s->n!=56) sha_up(s,&z,1);
  unsigned char L[8]; for(int i=0;i<8;i++) L[i]=(unsigned char)(bits>>(56-8*i)); sha_up(s,L,8);
  for(int i=0;i<8;i++) sprintf(out+8*i,"%08x",s->h[i]); out[64]=0;
}
static void sha_str(const void *p, size_t n, char out[65]){ Sha s; sha_init(&s); sha_up(&s,p,n); sha_hex(&s,out); }
static char *slurp(const char *p, size_t *n){ FILE *f=fopen(p,"rb"); if(!f) return NULL; fseek(f,0,SEEK_END); long L=ftell(f); fseek(f,0,SEEK_SET);
  char *b=malloc(L+1); if(!b){ fclose(f); return NULL; } *n=fread(b,1,L,f); b[*n]=0; fclose(f); return b; }
static double now_ms(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec*1e3+t.tv_nsec/1e6; }
/* top-level form spans, same rule as bench/sc-inc/edits.py spans(): '!' included, comments and strings skipped.
   Scans t[from,to); a form still open at `to` makes the result -1 (unbalanced). */
typedef struct { uint32_t a, b; } Span;
static long spans(const char *t, size_t from, size_t to, Span **out){
  size_t i=from, cap=1024; long k=0; int d=0; size_t st=0; Span *o=malloc(cap*sizeof *o);
  while(i<to){ char c=t[i];
    if(c==';'){ while(i<to&&t[i]!='\n') i++; continue; }
    if(c=='"'){ i++; while(i<to&&t[i]!='"') i+=(t[i]=='\\')?2:1; }
    else if(c=='('){ if(d==0) st=(i>0&&t[i-1]=='!')?i-1:i; d++; }
    else if(c==')'){ d--; if(d==0){ if((size_t)k==cap){ cap*=2; o=realloc(o,cap*sizeof *o); } o[k].a=st; o[k].b=i+1; k++; } if(d<0){ free(o); return -1; } }
    i++; }
  if(d){ free(o); return -1; } *out=o; return k; }
/* ---- tiny s-expression reader (tokens as sigcache.py tok(): comments dropped, '(' ')' or a run of other chars) ---- */
typedef struct N { int list; char *sym; struct N **kid; int nk; } N;
static N *mk(int list){ N *n=calloc(1,sizeof *n); n->list=list; return n; }
static void addk(N *p, N *c){ p->kid=realloc(p->kid,(p->nk+1)*sizeof *p->kid); p->kid[p->nk++]=c; }
static void nfree(N *n){ if(!n) return; for(int i=0;i<n->nk;i++) nfree(n->kid[i]); free(n->kid); free(n->sym); free(n); }
static int neq(N *a, N *b){ /* structural equality */
  if(!a||!b) return a==b; if(a->list!=b->list||a->nk!=b->nk) return 0; if(!a->list) return !strcmp(a->sym?a->sym:"",b->sym?b->sym:"");
  for(int i=0;i<a->nk;i++) if(!neq(a->kid[i],b->kid[i])) return 0; return 1; }
static N *readf(const char *t, size_t a, size_t b){ /* first datum in t[a,b) */
  N *root=mk(1), *st[4096]; int sp=0; st[sp++]=root; size_t i=a;
  while(i<b){ char c=t[i];
    if(c==';'){ while(i<b&&t[i]!='\n') i++; continue; }
    if(c=='('){ if(sp>=4095){ nfree(root); return NULL; } N *n=mk(1); addk(st[sp-1],n); st[sp++]=n; i++; continue; }
    if(c==')'){ if(sp>1) sp--; i++; continue; }
    if(c==' '||c=='\t'||c=='\n'||c=='\r'){ i++; continue; }
    size_t j=i; while(j<b&&!strchr("() \t\n\r",t[j])&&!(t[j]==';')) j++;
    N *s=mk(0); s->sym=strndup(t+i,j-i); addk(st[sp-1],s); i=j; }
  N *f=NULL; for(int k=0;k<root->nk;k++) if(root->kid[k]->list){ f=root->kid[k]; root->kid[k]=NULL; break; }
  for(int k=0;k<root->nk;k++) if(root->kid[k]) nfree(root->kid[k]); free(root->kid); free(root); return f; }
static const char *hsym(N *x){ return x&&x->list&&x->nk&&!x->kid[0]->list?x->kid[0]->sym:(x&&!x->list?x->sym:NULL); }
static int is(N *x, const char *s){ const char *h=hsym(x); return h&&x->list&&!strcmp(h,s); }
/* ---- heads, exactly as bench/sc-inc/relevance.py (head, prem_heads, rule/fact/query cases) ---- */
typedef struct { const char *v[256]; int n, var, bad; } HS;
static void hadd(HS *s, const char *h){ if(!h){ s->bad=1; return; } if(h[0]=='$') s->var=1;
  for(int i=0;i<s->n;i++) if(!strcmp(s->v[i],h)) return; if(s->n<256) s->v[s->n++]=h; else s->bad=1; }
static void prem_heads(N *a, HS *s){
  if(is(a,"And")||is(a,"Or")||is(a,"Not")){ for(int i=1;i<a->nk;i++) prem_heads(a->kid[i],s); return; }
  if(is(a,"Exists")||is(a,"KnownExistential")||is(a,"ExistentialResidual")||is(a,"ExistentialClaim")){ if(a->nk>1) prem_heads(a->kid[a->nk-1],s); else s->bad=1; return; }
  hadd(s,hsym(a)); }
/* kind: 1 compileadd, 2 query (bare, collapse, test), 0 other top-level form (a directive), -1 not understood */
static int form_heads(N *f, const char **kb, HS *s){
  memset(s,0,sizeof *s); *kb=NULL; if(!f||!f->list||!f->nk) return -1;
  if(is(f,"compileadd")){
    if(f->nk<3||f->kid[1]->list) return -1; *kb=f->kid[1]->sym; N *g=f->kid[2];
    if(!is(g,":")||g->nk<3) return -1; N *b=g->kid[2];
    if(is(b,"Implication")){ if(b->nk<3) return -1; N *con=b->kid[2]; if(is(con,"Exists")&&con->nk>2) con=con->kid[2];
      prem_heads(b->kid[1],s); prem_heads(con,s); }
    else hadd(s,hsym(b));
    return s->bad?-1:1; }
  int q=is(f,"query")||(is(f,"collapse")&&f->nk>1&&is(f->kid[1],"query"))||(is(f,"test")&&f->nk>1&&(is(f->kid[1],"query")||is(f->kid[1],"collapse")));
  if(!q) return 0;
  N *x=f; int guard=0; while(!is(x,"query")){ if(x->nk<2||++guard>4) return -1; x=x->kid[1]; }
  if(x->nk<4||x->kid[2]->list||!is(x->kid[3],":")||x->kid[3]->nk<3) return -1;
  *kb=x->kid[2]->sym; N *pat=x->kid[3]->kid[2];
  if(is(pat,"Implication")&&pat->nk>2){ prem_heads(pat->kid[1],s); prem_heads(pat->kid[2],s); } else prem_heads(pat,s);
  return s->bad?-1:2; }
static const char *qbudget(N *f){ /* budget literal of the query inside f, NULL if not a plain symbol */
  N *x=f; int guard=0; while(x&&!is(x,"query")){ if(!x->list||x->nk<2||++guard>4) return NULL; x=x->kid[1]; }
  return x&&x->nk>1&&!x->kid[1]->list?x->kid[1]->sym:NULL; }
static N *qnode(N *f){ N *x=f; int g=0; while(x&&!is(x,"query")){ if(!x->list||x->nk<2||++g>4) return NULL; x=x->kid[1]; } return x&&x->nk>1?x:NULL; }
static int same_but_budget(N *x, N *y){ /* x and y equal as forms once the query budget is ignored */
  N *qx=qnode(x), *qy=qnode(y); if(!qx||!qy) return 0; N *s=qx->kid[1]; qx->kid[1]=qy->kid[1]; int r=neq(x,y); qx->kid[1]=s; return r; }
/* sc-fe-followups Do 1 (review finding 1): a budget change on an EXISTING query is refused, whatever the new value.
   Existing = the edit's removed base range has a query on the same KB. Its partner is the removed query that equals x
   once the budget is ignored; with no such partner, x must keep the budget of every removed query on that KB.
   Returns 1 (and fills why) when x changes an existing query's budget; 0 when x is a new query or keeps the budget. */
static int budget_changed(N *x, const char *kb, const char *B, Span *bs, long i0, long i1, char *why, size_t wn){
  N *qx=qnode(x); if(!qx) return 0; int any=0, partner=0, differ=0; char old[200]="";
  for(long k=i0;k<i1;k++){ if(B[bs[k].a]!='!') continue; N *y=readf(B,bs[k].a,bs[k].b); const char *kb2; HS h2;
    if(form_heads(y,&kb2,&h2)==2&&kb2&&!strcmp(kb2,kb)){ N *qy=qnode(y);
      if(qy){ any=1; int eqb=neq(qx->kid[1],qy->kid[1]);
        if(same_but_budget(x,y)){ if(!partner){ partner=1; differ=!eqb; if(!eqb&&!qy->kid[1]->list) snprintf(old,sizeof old,"%s",qy->kid[1]->sym); } }
        else if(!partner&&!eqb){ differ=1; if(!qy->kid[1]->list) snprintf(old,sizeof old,"%s",qy->kid[1]->sym); } } }
    nfree(y); }
  if(!any||!differ) return 0;
  snprintf(why,wn,"query_budget_change:%s:%s->%s",kb,*old?old:"?",!qx->kid[1]->list?qx->kid[1]->sym:"?"); return 1; }
/* sc-fe-v3 Do 1 (P2F result s2): an ADDED query (no equal form in the edit's removed base range) has no base capture of
   its own: no P2C closed-query check (capqc) and no P2D write capture (capw) for it. Two classes are refused, by cause:
   query_add_connective:G - the goal is an Or/And/Not. The native kernel builds connectives itself, the chainer only
     through the compiled connective rules (machine_failure_inversion e19/e20: kernel answers, chainer finds nothing).
   query_add_ctx_ids:KB  - the base answers carry (ctx ..) ids, which the chainer numbers in run order across queries
     (raveninduction e19/e20: chainer ctx 2,3, kernel route 0,1). 'ctxids ?' or no line = unknown = refused. */
static int new_query(N *x, const char *B, Span *bs, long i0, long i1){
  for(long k=i0;k<i1;k++){ N *y=readf(B,bs[k].a,bs[k].b); int e=neq(x,y); nfree(y); if(e) return 0; } return 1; }
static const char *qgoal_head(N *x){ N *q=qnode(x); if(!q||q->nk<4) return NULL; N *p=q->kid[3]; return is(p,":")&&p->nk>2?hsym(p->kid[2]):NULL; }
static int mentions_spec(const char *t, size_t a, size_t b){ /* any specializing-predicate token except the reader specializing-predicate? */
  const char *k="specializing-predicate"; size_t L=strlen(k);
  for(size_t i=a;i+L<=b;i++) if(t[i]=='s'&&!memcmp(t+i,k,L)&&!(i+L<b&&t[i+L]=='?')) return 1; return 0; }
/* ---- string set: "kb\thead" lines, sorted ---- */
typedef struct { char **v; long n, cap; } SS;
static void ssadd(SS *s, const char *a, const char *b){ if(s->n==s->cap){ s->cap=s->cap?2*s->cap:1024; s->v=realloc(s->v,s->cap*sizeof *s->v); }
  size_t la=strlen(a), lb=strlen(b); char *x=malloc(la+lb+2); memcpy(x,a,la); x[la]='\t'; memcpy(x+la+1,b,lb+1); s->v[s->n++]=x; }
static int scmp(const void *a, const void *b){ return strcmp(*(char*const*)a,*(char*const*)b); }
static int sshas(SS *s, const char *a, const char *b){ char k[2048]; snprintf(k,sizeof k,"%s\t%s",a,b); const char *kp=k; return bsearch(&kp,s->v,s->n,sizeof *s->v,scmp)!=NULL; }
static int record(const char *prog, const char *rec){
  size_t n; char *t=slurp(prog,&n); if(!t){ fprintf(stderr,"fe_check: cannot read %s\n",prog); return 2; }
  Span *sp; long k=spans(t,0,n,&sp); if(k<0){ fprintf(stderr,"fe_check: unbalanced base\n"); return 2; }
  char p[4200]; FILE *f;
  snprintf(p,sizeof p,"%s/base.metta",rec); f=fopen(p,"wb"); if(!f) return 2; fwrite(t,1,n,f); fclose(f);
  snprintf(p,sizeof p,"%s/spans.bin",rec); f=fopen(p,"wb"); fwrite(sp,sizeof *sp,k,f); fclose(f);
  SS m={0}; long nk[3]={0};
  for(long i=0;i<k;i++){ N *x=readf(t,sp[i].a,sp[i].b); const char *kb; HS s; int kd=form_heads(x,&kb,&s);
    if(kd>0&&t[sp[i].a]!='!') kd=0; /* not executed: maps nothing (review-1 F4) */
    if(kd>0){ nk[kd]++; for(int j=0;j<s.n;j++) ssadd(&m,kb,s.v[j]); if(s.var) ssadd(&m,"!var",kb); }
    if(kd==2){ char kbb[600]; const char *bu=qbudget(x); snprintf(kbb,sizeof kbb,"%s %s",kb,bu?bu:"?"); ssadd(&m,"!budget",kbb); }
    else if(kd<0) ssadd(&m,"!opaque",kb?kb:"*");
    nfree(x); }
  qsort(m.v,m.n,sizeof *m.v,scmp);
  snprintf(p,sizeof p,"%s/mapped.txt",rec); f=fopen(p,"w");
  for(long i=0;i<m.n;i++) if(!i||strcmp(m.v[i],m.v[i-1])) fprintf(f,"%s\n",m.v[i]); fclose(f);
  printf("RECORD forms=%ld compileadd=%ld query=%ld bytes=%zu\n",k,nk[1],nk[2],n); return 0; }
static int file_sha(const char *p, char out[65]){ size_t n; char *b=slurp(p,&n); if(!b) return -1; sha_str(b,n,out); free(b); return 0; }
#define MAXFORMS 64   /* larger edits take the full rebuild: compiling many forms alone is no longer fast */
static int check(const char *rec, const char *prog){
  double t0=now_ms(); char p[4200], why[600]="ok", line[8400]; int cov=1, nomerge=0, ntv=0, orfu=1; char orf[16384]="|", tvor[300]=""; int ctx0=0; long i0=0,i1=0,nnew=0; size_t S=0,Eb=0,Ee=0; char kbs[512]="";
#define NO(...) do{ if(cov){ cov=0; snprintf(why,sizeof why,__VA_ARGS__); } goto out; }while(0)
  snprintf(p,sizeof p,"%s/flags.txt",rec); FILE *f=fopen(p,"r"); if(!f) NO("no_flags");
  while(fgets(line,sizeof line,f)){ line[strcspn(line,"\n")]=0; if(!strcmp(line,"merge 0")) nomerge=1;
    /* sc-fe-v3 Do 1: 'orfold KB F' (fe_base) = functors feeding an OrFormula fold, whose witnesses the chainer orders
       by TV; no orfold line (old record) or 'orfold ?' = unknown = every TV edit refused. */
    if(!strcmp(line,"ctxids 0")) ctx0=1;
    if(!strncmp(line,"orfold ",7)){ if(!strcmp(line+7,"?")||!strncmp(line+7,"* ",2)) orfu=2; else { if(orfu==1) orfu=0; if(strlen(orf)+strlen(line)<sizeof orf-2){ strcat(orf,line+7); strcat(orf,"|"); } } } if(strncmp(line,"ok ",3)||strcmp(line,"ok 1")){ if(!strncmp(line,"ok ",3)){ fclose(f); NO("base:%s",line+3); } } }
  fclose(f);
  snprintf(p,sizeof p,"%s/deps.txt",rec); f=fopen(p,"r"); if(!f) NO("no_deps");
  /* deps.txt: sha256 size mtime_ns path. Same stat tuple (size, mtime_ns) -> trusted without rehash (the cpx_cache
     component-id rule); any stat difference -> rehash, and only a content difference makes the edit not covered. */
  while(fgets(line,sizeof line,f)){ char h[65], g[65], path[8200]; long long sz, mt; struct stat st; line[strcspn(line,"\n")]=0;
    if(sscanf(line,"%64s %lld %lld %8199[^\n]",h,&sz,&mt,path)!=4){ fclose(f); NO("deps_format"); }
    if(stat(path,&st)){ fclose(f); NO("dep_missing:%s",path); }
    if(st.st_size==sz&&(long long)st.st_mtim.tv_sec*1000000000LL+st.st_mtim.tv_nsec==mt) continue;
    if(file_sha(path,g)||strcmp(g,h)){ fclose(f); NO("dep_changed:%s",path); } }
  fclose(f);
  size_t Lb, Le; snprintf(p,sizeof p,"%s/base.metta",rec); char *B=slurp(p,&Lb), *E=slurp(prog,&Le); if(!B||!E) NO("read");
  snprintf(p,sizeof p,"%s/spans.bin",rec); size_t nsb; Span *bs=(Span*)slurp(p,&nsb); if(!bs) NO("no_spans"); long nb=nsb/sizeof(Span);
  size_t m=Lb<Le?Lb:Le, pre=0; while(pre<m&&B[pre]==E[pre]) pre++;
  if(pre==m&&Lb==Le) NO("identical");
  size_t suf=0; while(suf<m-pre&&B[Lb-1-suf]==E[Le-1-suf]) suf++;
  while(i0<nb&&bs[i0].b<=pre) i0++;
  S=i0?bs[i0-1].b:0; i1=i0; while(i1<nb&&bs[i1].a<Lb-suf) i1++;
  Eb=i1<nb?bs[i1].a:Lb; Ee=Eb-Lb+Le;
  Span *es; nnew=spans(E,S,Ee,&es); if(nnew<0) NO("unbalanced_edit");
  if(i1-i0+nnew>MAXFORMS) NO("too_many_forms:%ld",i1-i0+nnew);
  snprintf(p,sizeof p,"%s/mapped.txt",rec); size_t nm; char *M=slurp(p,&nm); if(!M) NO("no_map");
  SS ms={0}; for(char *q=M;*q;){ char *e=strchr(q,'\n'); if(!e) break; *e=0; if(ms.n==ms.cap){ ms.cap=ms.cap?2*ms.cap:4096; ms.v=realloc(ms.v,ms.cap*sizeof *ms.v); } ms.v[ms.n++]=q; q=e+1; }
  if(sshas(&ms,"!opaque","*")) NO("base_opaque");
  /* review-1 F1: covered edits may change a TV or remove forms, but may not add a derivation path. An added or
     re-bodied compileadd gives the chainer a new proof to merge or fold, and its merge/revision order depends on
     confidence and search arrival (PeTTaChainer proof rules), which the prior 1a proof does not fix. A TV change is
     covered only if the base proof has no merge/revision (flags 'merge 0', from the base capture). */
  for(long j=0;j<nnew;j++){ Span s=es[j]; if(E[s.a]!='!') continue; N *x=readf(E,s.a,s.b);
    if(!is(x,"compileadd")||x->nk<3||!is(x->kid[2],":")||x->kid[2]->nk<3){ nfree(x); continue; } N *g=x->kid[2]; int found=0;
    for(long k=i0;k<i1&&!found;k++){ if(B[bs[k].a]!='!') continue; N *y=readf(B,bs[k].a,bs[k].b);
      if(is(y,"compileadd")&&y->nk>=3&&is(y->kid[2],":")&&y->kid[2]->nk>=3&&neq(y->kid[1],x->kid[1])&&neq(y->kid[2]->kid[1],g->kid[1])){
        N *h=y->kid[2]; found=1; if(!neq(h->kid[2],g->kid[2])) found=2; else if(!neq(h,g)){ ntv++; const char *fh=g->nk>2?hsym(g->kid[2]):NULL;   /* (: NAME TYPE TV): the type's head */ char kf[600]; snprintf(kf,sizeof kf,"|%s %s|",x->kid[1]->list?"-":x->kid[1]->sym,fh?fh:"-");
          if(!*tvor&&(orfu||!fh||strstr(orf,kf))) snprintf(tvor,sizeof tvor,"%s",orfu?"unknown":(fh?fh:"-")); } }
      nfree(y); }
    if(found!=1){ snprintf(why,sizeof why,"%s:%s",found?"changes_derivation":"adds_derivation",!g->kid[1]->list&&g->kid[1]->sym?g->kid[1]->sym:"-"); cov=0; nfree(x); goto out; }
    nfree(x); }
  for(long j=0;j<(i1-i0)+nnew;j++){ int ed=j>=i1-i0; const char *T=ed?E:B; Span s=ed?es[j-(i1-i0)]:bs[i0+j];
    if(mentions_spec(T,s.a,s.b)) NO("spec_in_edit");
    N *x=readf(T,s.a,s.b); const char *kb; HS h; int kd=form_heads(x,&kb,&h);
    if(kd==0){ nfree(x); NO("directive_change"); }
    if(kd<0){ nfree(x); NO("form_not_understood"); }
    if(T[s.a]!='!'){ nfree(x); NO("not_executed_form"); } /* (compileadd ..)/(query ..) without ! is data, not run (review-1 F4) */
    if(sshas(&ms,"!opaque",kb)||sshas(&ms,"!var",kb)||h.var){ snprintf(why,sizeof why,"var_or_opaque_kb:%s",kb?kb:"-"); cov=0; nfree(x); goto out; } /* format before nfree: kb points into x (review-1 F5) */
    if(ed&&kd==2&&budget_changed(x,kb,B,bs,i0,i1,why,sizeof why)){ cov=0; nfree(x); goto out; }   /* existing query: any budget change */
    if(ed&&kd==2){ char kbb[600]; const char *bu=qbudget(x); snprintf(kbb,sizeof kbb,"%s %s",kb,bu?bu:"?");   /* review-1 F9: a new  */
      if(!bu||!sshas(&ms,"!budget",kbb)){ snprintf(why,sizeof why,"query_budget:%s",kbb); cov=0; nfree(x); goto out; } }  /* budget changes the search */
    if(ed&&kd==2&&new_query(x,B,bs,i0,i1)){ const char *gh=qgoal_head(x);
      if(gh&&(!strcmp(gh,"Or")||!strcmp(gh,"And")||!strcmp(gh,"Not"))){ snprintf(why,sizeof why,"query_add_connective:%s",gh); cov=0; nfree(x); goto out; }
      if(!ctx0){ snprintf(why,sizeof why,"query_add_ctx_ids:%s",kb); cov=0; nfree(x); goto out; } }
    for(int u=0;u<h.n;u++) if(!sshas(&ms,kb,h.v[u])){ snprintf(why,sizeof why,"unmapped_functor:%s:%s",kb,h.v[u]); cov=0; nfree(x); goto out; }
    if(!strstr(kbs,kb)&&strlen(kbs)+strlen(kb)+2<sizeof kbs){ if(*kbs) strcat(kbs,","); strcat(kbs,kb); }
    nfree(x); }
  if(ntv&&!nomerge) NO("tv_at_merge");
  if(*tvor) NO("tv_in_or_fold:%s",tvor);   /* sc-fe-v3 Do 1 (P2F existential_residual e1/e4): witness order follows TV */
  if(i1==i0&&nnew==0) snprintf(why,sizeof why,"comment_only");
out:
  printf("FE %s reason=%s ms=%.3f base=[%ld,%ld) new=%ld S=%zu Eb=%zu Ee=%zu kbs=%s\n",cov?"covered":"not_covered",why,now_ms()-t0,i0,i1,nnew,S,Eb,Ee,*kbs?kbs:"-");
  return cov?0:1; }
int main(int c, char **v){
  if(c==4&&!strcmp(v[1],"record")) return record(v[2],v[3]);
  if(c==4&&!strcmp(v[1],"check")) return check(v[2],v[3]);
  fprintf(stderr,"usage: fe_check record BASE_PROGRAM REC_DIR | fe_check check REC_DIR EDITED_PROGRAM\n"); return 2; }
