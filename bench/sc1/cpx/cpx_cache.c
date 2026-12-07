/* cpx_cache.c: binding-time signature (same scheme as bench/sc1/sigcache.py) + on-disk export cache +
   in-process compile entry for the PLN kernel (sc-p1 Do 1/2b). */
#include "cpx_term.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#include <unistd.h>
#include <sys/stat.h>
#include <dirent.h>
#include <ctype.h>
#include <math.h>
int cpx_export(const char *text, Buf *dag, Buf *map, Buf *err);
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
static char *slurp(const char *path, size_t *n){
  FILE *f=fopen(path,"rb"); if(!f) return NULL; fseek(f,0,SEEK_END); long L=ftell(f); rewind(f);
  char *s=malloc(L+1); size_t r=fread(s,1,L,f); fclose(f); s[r]=0; if(n) *n=r; return s;
}
static void file_hash(const char *path, char out[65]){ if(!path||!*path){ sha_str("",0,out); return; } size_t n; char *s=slurp(path,&n); if(!s){ sha_str("",0,out); return; } sha_str(s,n,out); free(s); }
/* ---- signature: static = non-query forms + query position markers; dynamic = query forms ---- */
#ifndef CPX_VERSION
#define CPX_VERSION "cpx-export-1"
#endif
static T SYc(const char *s){ return cpx_sym(s,strlen(s)); }
static T hd(T t){ return cpx_is_tup(t)&&cpx_len(t)>0?cpx_at(t,0):-1; }
static int is_query(T f, T q, T col, T tst){
  if(!cpx_len(f)) return 0; T f0=cpx_at(f,0);
  if(f0==q) return 1;
  if(f0==col&&cpx_len(f)>1&&hd(cpx_at(f,1))==q) return 1;
  if(f0==tst&&cpx_len(f)>1&&(hd(cpx_at(f,1))==q||hd(cpx_at(f,1))==col)) return 1;
  return 0;
}
/* ---- component ids (review 1): content sha256 of a file, memoised by its stat tuple (dev, ino, size, mtime_ns,
   ctime_ns). Any write to the file changes its ctime, and ctime can't be set from user space, so a memo entry
   can't hand back a stale hash; a new or changed file is hashed in full once. Same values as sigcache.py fileh/dirh. */
typedef struct { const char *kernel, *chainer, *tvlib, *deny, *replay, *memo, *decl, *require, *use; } CpxOpt;
/* p2h: decl = registry file (bench/sc1/contracts/registry.txt); with it the key gains component "decl" =
   sha256(sha(registry) "\n" sha(override)), override = the program path with .metta replaced by .decl (absent: sha("")).
   require/use = the requesting context checked at load (cpx_compile): contract required, closed|open use. */
static char g_ovr[4200];
static void ovr_path(const char *program){ size_t n=strlen(program); if(n>=6&&!strcmp(program+n-6,".metta")) snprintf(g_ovr,sizeof g_ovr,"%.*s.decl",(int)(n-6),program); else snprintf(g_ovr,sizeof g_ovr,"%s.decl",program); }
static const char *g_memo=NULL;
static void id_hash(const char *path, char out[65]){
  struct stat st; if(!path||!*path||stat(path,&st)){ sha_str("",0,out); return; }
  char k[4600], kh[65], mp[4700];
  snprintf(k,sizeof k,"%s|%llu|%llu|%lld|%lld.%09ld|%lld.%09ld",path,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,
    (long long)st.st_size,(long long)st.st_mtim.tv_sec,st.st_mtim.tv_nsec,(long long)st.st_ctim.tv_sec,st.st_ctim.tv_nsec);
  if(g_memo){ sha_str(k,strlen(k),kh); snprintf(mp,sizeof mp,"%s/%s",g_memo,kh); FILE *f=fopen(mp,"r");
    if(f){ int ok=fread(out,1,64,f)==64; fclose(f); out[64]=0; if(ok) return; } }
  file_hash(path,out);
  if(g_memo){ mkdir(g_memo,0700); char tp[4800]; snprintf(tp,sizeof tp,"%s.%d",mp,(int)getpid()); FILE *f=fopen(tp,"w");
    if(f){ fwrite(out,1,64,f); fclose(f); rename(tp,mp); } }
}
typedef struct { char **v; int n, cap; } SL;
static void sl_add(SL *l, const char *s){ if(l->n==l->cap){ l->cap=l->cap?2*l->cap:64; l->v=realloc(l->v,l->cap*sizeof(char*)); } l->v[l->n++]=strdup(s); }
static int ends_metta(const char *s){ size_t n=strlen(s); return n>=6&&!strcmp(s+n-6,".metta"); }
static int cmp_str(const void *a, const void *b){ return strcmp(*(char*const*)a,*(char*const*)b); }
/* like os.walk(followlinks=False): .metta files in the root and anywhere under lib/; symlinked dirs not entered */
static void walk_metta(const char *root, const char *rel, int in_lib, SL *l){
  char p[4096]; snprintf(p,sizeof p,"%s%s%s",root,*rel?"/":"",rel); DIR *d=opendir(p); if(!d) return; struct dirent *e;
  while((e=readdir(d))){ if(!strcmp(e->d_name,".")||!strcmp(e->d_name,"..")) continue;
    char r[4096], fp[8200]; snprintf(r,sizeof r,"%s%s%s",rel,*rel?"/":"",e->d_name); snprintf(fp,sizeof fp,"%s/%s",root,r);
    struct stat ls, st; if(lstat(fp,&ls)) continue;
    int isdir=S_ISDIR(ls.st_mode), linkdir=S_ISLNK(ls.st_mode)&&!stat(fp,&st)&&S_ISDIR(st.st_mode);
    if(linkdir) continue;
    if(isdir){ if(in_lib||(!*rel&&!strcmp(e->d_name,"lib"))) walk_metta(root,r,1,l); }
    else if(ends_metta(e->d_name)) sl_add(l,r);
  }
  closedir(d);
}
static void dir_hash(const char *root, char out[65]){
  SL l={0}; walk_metta(root,"",0,&l); qsort(l.v,l.n,sizeof(char*),cmp_str);
  Sha s; sha_init(&s); char fp[8200], h[65];
  for(int i=0;i<l.n;i++){ snprintf(fp,sizeof fp,"%s/%s",root,l.v[i]); id_hash(fp,h);
    if(i) sha_up(&s,"\n",1); sha_up(&s,l.v[i],strlen(l.v[i])); sha_up(&s," ",1); sha_up(&s,h,64); free(l.v[i]); }
  free(l.v); sha_hex(&s,out);
}
static void exe_id(char out[65]){ char b[4096]; ssize_t n=readlink("/proc/self/exe",b,sizeof b-1); if(n<=0){ sha_str("unknown",7,out); return; } b[n]=0; id_hash(b,out); }
typedef struct { char sig[65], dyn[65], kb[65], exporter[65], kernel[65], tvlib[65], deny[65], chainer[65], decl[65], reg_h[65], ovr_h[65]; int n_static, n_query, has_chainer, has_decl; } Sig;
/* same JSON as sigcache.py json.dumps(components, sort_keys=True); chainer only when given (as in sigcache.py) */
static void comp_json(const Sig *s, char *js, size_t n){
  if(s->has_decl){ /* p2h: same JSON as sigcache.py with --decl (sorted keys: chainer, decl, deny, ...) */
    if(s->has_chainer) snprintf(js,n,"{\"chainer\": \"%s\", \"decl\": \"%s\", \"deny\": \"%s\", \"exporter\": \"%s\", \"kb\": \"%s\", \"kernel\": \"%s\", \"tvlib\": \"%s\"}",s->chainer,s->decl,s->deny,s->exporter,s->kb,s->kernel,s->tvlib);
    else snprintf(js,n,"{\"decl\": \"%s\", \"deny\": \"%s\", \"exporter\": \"%s\", \"kb\": \"%s\", \"kernel\": \"%s\", \"tvlib\": \"%s\"}",s->decl,s->deny,s->exporter,s->kb,s->kernel,s->tvlib);
    return; }
  if(s->has_chainer) snprintf(js,n,"{\"chainer\": \"%s\", \"deny\": \"%s\", \"exporter\": \"%s\", \"kb\": \"%s\", \"kernel\": \"%s\", \"tvlib\": \"%s\"}",s->chainer,s->deny,s->exporter,s->kb,s->kernel,s->tvlib);
  else snprintf(js,n,"{\"deny\": \"%s\", \"exporter\": \"%s\", \"kb\": \"%s\", \"kernel\": \"%s\", \"tvlib\": \"%s\"}",s->deny,s->exporter,s->kb,s->kernel,s->tvlib);
}
/* key components (review 1): kb + dyn from the program; exporter = this C exporter build (the running executable);
   kernel = the cetta binary that runs the kernel (opt->kernel, as accept.sh passes --kernel $IMG/cetta to sigcache.py);
   chainer = PeTTaChainer image (.metta in the image dir + lib/); tvlib, deny = files. Empty path -> sha256(""). */
int cpx_signature(const char *text, const CpxOpt *o, Sig *s){
  cpx_term_reset(); T *fs; int n=cpx_parse(text,&fs); T q=SYc("query"), col=SYc("collapse"), tst=SYc("test");
  Sha st, dy; sha_init(&st); sha_init(&dy); Buf b={0}; int ns=0, nq=0;
  for(int i=0;i<n;i++){ T f=fs[i]; b.n=0;
    if(is_query(f,q,col,tst)){
      T x=f; while(cpx_is_tup(x)&&cpx_len(x)&&cpx_at(x,0)!=q){ if(cpx_len(x)<2){ x=-1; break; } x=cpx_at(x,1); }
      buf_puts(&b,"QUERY@"); if(x>=0&&cpx_is_tup(x)&&cpx_len(x)>2) cpx_S(&b,cpx_at(x,2)); else buf_puts(&b,"?");
      if(ns) sha_up(&st,"\n",1); sha_up(&st,b.p,b.n); ns++;
      b.n=0; cpx_S(&b,f); if(nq) sha_up(&dy,"\n",1); sha_up(&dy,b.p,b.n); nq++;
    } else { cpx_S(&b,f); if(ns) sha_up(&st,"\n",1); sha_up(&st,b.p?b.p:"",b.n); ns++; }
  }
  free(fs); buf_free(&b);
  sha_hex(&st,s->kb); sha_hex(&dy,s->dyn); exe_id(s->exporter); id_hash(o->kernel,s->kernel); id_hash(o->tvlib,s->tvlib); id_hash(o->deny,s->deny);
  s->has_chainer=o->chainer&&*o->chainer; if(s->has_chainer) dir_hash(o->chainer,s->chainer);
  s->has_decl=o->decl&&*o->decl;
  if(s->has_decl){ char t[200]; id_hash(o->decl,s->reg_h); id_hash(g_ovr,s->ovr_h); snprintf(t,sizeof t,"%s\n%s",s->reg_h,s->ovr_h); sha_str(t,strlen(t),s->decl); }
  char js[800]; comp_json(s,js,sizeof js); sha_str(js,strlen(js),s->sig); s->n_static=ns; s->n_query=nq; return 0;
}
int cpx_sig_json(const char *program, const CpxOpt *o, char *out, size_t n){
  g_memo=o->memo; ovr_path(program); size_t L; char *text=slurp(program,&L); if(!text) return -1; Sig s; cpx_signature(text,o,&s); free(text);
  char js[800]; comp_json(&s,js,sizeof js);
  snprintf(out,n,"{\"components\": %s, \"dyn\": \"%s\", \"n_query\": %d, \"n_static\": %d, \"sig\": \"%s\"}",js,s.dyn,s.n_query,s.n_static,s.sig); return 0;
}
/* ---------------- p2h: pack declaration (contract, scope, weight domain, folds) ----------------
   Derived here at export time (the MISS path) from the export's kb.dag/kb.map, the registry and the override, written
   to the entry as decl.json (canonical JSON: the same bytes as bench/sc1/contracts/p2h_decl.py derive, which is the
   independent re-derivation run as background verification) and summarised in manifest.json ("p2h"). At load
   (every cc lookup with --require) only the manifest summary and the sha of decl.json are read: p2h_check. */
typedef struct { char op[8], cls[96], kind[64], scope[96]; } RRow;
typedef struct { char sel[96], kind[64], order[64], src[64]; } FRow;
typedef struct { char version[96], contract[160], weight[48]; RRow r[160]; int nr; FRow f[16]; int nf; } Reg;
static void reg_load(const char *path, Reg *R){
  memset(R,0,sizeof *R); strcpy(R->version,"?"); strcpy(R->contract,"ordered-stream"); strcpy(R->weight,"counting");
  size_t n; char *s=(path&&*path)?slurp(path,&n):NULL; if(!s) return;
  char *save=NULL;
  for(char *l=strtok_r(s,"\n",&save); l; l=strtok_r(NULL,"\n",&save)){
    char a[5][200]; int k=sscanf(l,"%199s %199s %199s %199s %199s",a[0],a[1],a[2],a[3],a[4]);
    if(k<1||a[0][0]=='#') continue;
    if(!strcmp(a[0],"version")&&k>=2) snprintf(R->version,sizeof R->version,"%s",a[1]);
    else if(!strcmp(a[0],"default")&&k>=3){ if(!strcmp(a[1],"contract")) snprintf(R->contract,sizeof R->contract,"%s",a[2]); else if(!strcmp(a[1],"weight")) snprintf(R->weight,sizeof R->weight,"%s",a[2]); }
    else if(!strcmp(a[0],"rule")&&k>=5&&R->nr<160){ RRow *r=&R->r[R->nr++]; snprintf(r->op,sizeof r->op,"%s",a[1]); snprintf(r->cls,sizeof r->cls,"%s",a[2]); snprintf(r->kind,sizeof r->kind,"%s",a[3]); snprintf(r->scope,sizeof r->scope,"%s",a[4]); }
    else if(!strcmp(a[0],"fold")&&k>=5&&R->nf<16){ FRow *f=&R->f[R->nf++]; snprintf(f->sel,sizeof f->sel,"%s",a[1]); snprintf(f->kind,sizeof f->kind,"%s",a[2]); snprintf(f->order,sizeof f->order,"%s",a[3]); snprintf(f->src,sizeof f->src,"%s",a[4]); }
  }
  free(s);
}
static int tokchar_ok(int c){ return (c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'||c==':'||c=='+'||c=='.'||c=='-'; }
static int valid_contract(const char *c){
  if(!strcmp(c,"ordered-stream")||!strcmp(c,"bag")||!strcmp(c,"set")) return 1;
  if(strncmp(c,"observation:",12)||strlen(c)<=12) return 0;
  for(const char *p=c;*p;p++) if(!tokchar_ok((unsigned char)*p)) return 0;
  return 1;
}
static void ovr_load(const char *path, char *contract, size_t nc, char *weight, size_t nw){
  size_t n; char *s=(path&&*path)?slurp(path,&n):NULL; if(!s) return; char *save=NULL;
  for(char *l=strtok_r(s,"\n",&save); l; l=strtok_r(NULL,"\n",&save)){
    char a[2][200]; int k=sscanf(l,"%199s %199s",a[0],a[1]); if(k<2||a[0][0]=='#') continue;
    if(!strcmp(a[0],"contract")) snprintf(contract,nc,"%s",a[1]); else if(!strcmp(a[0],"weight")) snprintf(weight,nw,"%s",a[1]);
  }
  free(s);
}
/* p4a (t-2026-12-07-cettapack-sc-p4a-w2-intervals): the budget of the full-closure interval observation, override lines
   "eps_s VALUE" / "eps_c VALUE", kept verbatim (sanitized as p2h_decl.py sanitize) in decl.json "p4a" and the manifest
   summary "p4a_eps"; absent from every pack whose override has neither line (their bytes are unchanged). */
static void p4a_sanitize(char *s){ for(char *p=s;*p;p++){ unsigned char c=(unsigned char)*p; if(!(isalnum(c)||c=='_'||c==':'||c=='+'||c=='.'||c=='-')) *p='_'; } }
static int ovr_p4a(const char *path, char *es, char *ec, size_t n){
  size_t m; char *s=(path&&*path)?slurp(path,&m):NULL; int found=0; es[0]=ec[0]=0; if(!s) return 0; char *save=NULL;
  for(char *l=strtok_r(s,"\n",&save); l; l=strtok_r(NULL,"\n",&save)){
    char a[2][200]; int k=sscanf(l,"%199s %199s",a[0],a[1]); if(k<2||a[0][0]=='#') continue;
    if(!strcmp(a[0],"eps_s")){ snprintf(es,n,"%s",a[1]); found=1; } else if(!strcmp(a[0],"eps_c")){ snprintf(ec,n,"%s",a[1]); found=1; } }
  free(s); p4a_sanitize(es); p4a_sanitize(ec); return found; }
static int p4a_eps_ok(const char *t){ if(!*t) return 0; for(const char *p=t;*p;p++) if(!strchr("0123456789abcdefABCDEFxXpP.+-",*p)) return 0;
  char *e; double x=strtod(t,&e); return *e==0 && isfinite(x) && x>0.0 && x<=1.0; }
typedef struct { char *p; size_t n, cap; } SB;
static void sb_put(SB *b, const char *s, size_t n){ if(b->n+n+1>b->cap){ b->cap=(b->n+n+1)*2+256; b->p=realloc(b->p,b->cap); } memcpy(b->p+b->n,s,n); b->n+=n; b->p[b->n]=0; }
static void sb_puts(SB *b, const char *s){ sb_put(b,s,strlen(s)); }
static void sb_printf(SB *b, const char *fmt, ...) __attribute__((format(printf,2,3)));
#include <stdarg.h>
static void sb_printf(SB *b, const char *fmt, ...){ char t[1024]; va_list ap; va_start(ap,fmt); int k=vsnprintf(t,sizeof t,fmt,ap); va_end(ap); if(k<0) return; if((size_t)k<sizeof t){ sb_put(b,t,k); return; }
  char *u=malloc(k+1); va_start(ap,fmt); vsnprintf(u,k+1,fmt,ap); va_end(ap); sb_put(b,u,k); free(u); }
/* JSON string as Python json.dumps (ensure_ascii) writes it, for ASCII text */
static void sb_jstr(SB *b, const char *s){ sb_puts(b,"\"");
  for(const unsigned char *p=(const unsigned char*)s;*p;p++){ char t[8];
    if(*p=='"') sb_puts(b,"\\\""); else if(*p=='\\') sb_puts(b,"\\\\"); else if(*p=='\n') sb_puts(b,"\\n"); else if(*p=='\r') sb_puts(b,"\\r");
    else if(*p=='\t') sb_puts(b,"\\t"); else if(*p=='\b') sb_puts(b,"\\b"); else if(*p=='\f') sb_puts(b,"\\f");
    else if(*p<0x20){ snprintf(t,sizeof t,"\\u%04x",*p); sb_puts(b,t); } else if(*p>=0x80) sb_puts(b,"?"); else sb_put(b,(const char*)p,1); }
  sb_puts(b,"\""); }
typedef struct { char op[8], match[112], kind[64], scope[96]; int n; } RAgg;
typedef struct { int type, node, n, count, ch0; const FRow *f; } FRec;   /* type 0: F node, 1: cpu-foldall, 2: (foldall-proof */
static int ragg_cmp(const void *a, const void *b){ const RAgg *x=a, *y=b; int c=strcmp(x->op,y->op); return c?c:strcmp(x->match,y->match); }
typedef struct { char contract[160], weight[48], scope[16], scope_by[300], obs[128], decl_sha[65]; int found; char p4a[420]; } P2hSum;
/* the declaration of one export: canonical JSON text (malloc'd) + summary */
static char *p2h_derive(const char *dag, const char *map, const char *reg_path, const char *ovr_path_, const char *reg_h, const char *ovr_h, P2hSum *S){
  static Reg R; reg_load(reg_path,&R);
  char contract[160], weight[48]; snprintf(contract,sizeof contract,"%s",R.contract); snprintf(weight,sizeof weight,"%s",R.weight);
  ovr_load(ovr_path_,contract,sizeof contract,weight,sizeof weight);
  char p4es[200], p4ec[200]; int p4=ovr_p4a(ovr_path_,p4es,p4ec,sizeof p4es);
  if(!valid_contract(contract)) strcpy(contract,"invalid");
  if(strcmp(weight,"counting")&&strcmp(weight,"bool")) strcpy(weight,"invalid");
  /* labels by node id (map lines "ID LABEL") */
  int maxid=-1; const char **lab=NULL; int *labn=NULL;
  for(const char *l=map; l&&*l; ){ const char *e=strchr(l,'\n'); size_t L=e?(size_t)(e-l):strlen(l);
    size_t i=0; while(i<L&&l[i]>='0'&&l[i]<='9') i++;
    if(i>0&&(i==L||l[i]==' ')){ long id=strtol(l,NULL,10);
      if(id>maxid){ lab=realloc(lab,(id+1)*sizeof *lab); labn=realloc(labn,(id+1)*sizeof *labn); for(long j=maxid+1;j<=id;j++){ lab[j]=NULL; labn[j]=0; } maxid=(int)id; }
      if(i<L){ lab[id]=l+i+1; labn[id]=(int)(L-i-1); } else { lab[id]=""; labn[id]=0; } }
    l=e?e+1:NULL; }
  RAgg *ag=NULL; int na=0, ca=0; FRec *fr=NULL; int nf=0, cf=0; int *chs=NULL; int nch=0, cch=0;
  const FRow *fF=NULL, *fC=NULL, *fL=NULL;
  for(int k=0;k<R.nf;k++){ if(!strcmp(R.f[k].sel,"op:F")&&!fF) fF=&R.f[k]; else if(!strcmp(R.f[k].sel,"class:cpu-foldall")&&!fC) fC=&R.f[k]; else if(!strcmp(R.f[k].sel,"label:(foldall-proof")&&!fL) fL=&R.f[k]; }
  for(const char *l=dag; l&&*l; ){ const char *e=strchr(l,'\n'); size_t L=e?(size_t)(e-l):strlen(l);
    char *line=malloc(L+1); memcpy(line,l,L); line[L]=0; l=e?e+1:NULL;
    char *sv=NULL, *t0=strtok_r(line," \t\r\v\f",&sv), *t1=t0?strtok_r(NULL," \t\r\v\f",&sv):NULL;
    if(!t0||!t1||!strcmp(t0,"N")||!strcmp(t0,"Q")){ free(line); continue; }
    int id=atoi(t1); char label[4096]; label[0]=0;
    if(id>=0&&id<=maxid&&lab[id]){ int m=labn[id]<4095?labn[id]:4095; memcpy(label,lab[id],m); label[m]=0; }
    char cls[112]; if(strstr(label,"= (foldall-cpu")) strcpy(cls,"cpu-foldall"); else { const char *sp=strchr(label,' '); size_t m=sp?(size_t)(sp-label):strlen(label); if(m>100) m=100; memcpy(cls,label,m); cls[m]=0; }
    const RRow *row=NULL; for(int k=0;k<R.nr;k++) if(!strcmp(R.r[k].op,t0)&&(!strcmp(R.r[k].cls,"*")||!strcmp(R.r[k].cls,cls))){ row=&R.r[k]; break; }
    RAgg key; memset(&key,0,sizeof key); snprintf(key.op,sizeof key.op,"%s",t0);
    if(row){ snprintf(key.match,sizeof key.match,"%s",row->cls); snprintf(key.kind,sizeof key.kind,"%s",row->kind); snprintf(key.scope,sizeof key.scope,"%s",row->scope); }
    else { char sc[112]; size_t m=0; for(const char *p=cls;*p&&m<100;p++) sc[m++]=tokchar_ok((unsigned char)*p)?*p:'_'; sc[m]=0; snprintf(key.match,sizeof key.match,"?%s",sc); strcpy(key.kind,"unregistered"); strcpy(key.scope,"unknown"); }
    int f=-1; for(int k=0;k<na;k++) if(!strcmp(ag[k].op,key.op)&&!strcmp(ag[k].match,key.match)&&!strcmp(ag[k].kind,key.kind)&&!strcmp(ag[k].scope,key.scope)){ f=k; break; }
    if(f<0){ if(na==ca){ ca=ca?2*ca:32; ag=realloc(ag,ca*sizeof *ag); } ag[na]=key; ag[na].n=0; f=na++; }
    ag[f].n++;
    if(!strcmp(t0,"F")){ char *tn=strtok_r(NULL," \t\r\v\f",&sv); int n=tn?atoi(tn):0;
      if(nf==cf){ cf=cf?2*cf:32; fr=realloc(fr,cf*sizeof *fr); } FRec *r=&fr[nf++]; r->type=0; r->node=id; r->n=n; r->count=0; r->ch0=nch; r->f=fF; int got=0;
      for(int k=0;k<n;k++){ char *tc=strtok_r(NULL," \t\r\v\f",&sv); if(!tc) break; if(nch==cch){ cch=cch?2*cch:256; chs=realloc(chs,cch*sizeof *chs); } chs[nch++]=atoi(tc); got++; }
      r->n=n; r->count=got; /* count = children actually present (Python slices p[3:3+n]) */ }
    if(!strcmp(cls,"cpu-foldall")){ if(nf==cf){ cf=cf?2*cf:32; fr=realloc(fr,cf*sizeof *fr); } FRec *r=&fr[nf++]; r->type=1; r->node=id; r->n=0; r->count=0; r->ch0=0; r->f=fC; }
    { int c=0; for(const char *p=label;(p=strstr(p,"(foldall-proof"));p+=14) c++;
      if(c){ if(nf==cf){ cf=cf?2*cf:32; fr=realloc(fr,cf*sizeof *fr); } FRec *r=&fr[nf++]; r->type=2; r->node=id; r->n=0; r->count=c; r->ch0=0; r->f=fL; } }
    free(line); }
  qsort(ag,na,sizeof *ag,ragg_cmp);
  /* pack scope */
  int unk=0, clo=0; char obs[128]=""; int nobs=0; char sb_[300]="";
  for(int k=0;k<nf;k++){ const char *s=fr[k].f?"closed":"unknown"; if(!strcmp(s,"unknown")) unk=1; else clo=1; }
  for(int k=0;k<na;k++){ const char *s=ag[k].scope; if(!strcmp(s,"unknown")) unk=1; else if(!strcmp(s,"closed")) clo=1;
    else if(!strncmp(s,"observation:",12)){ if(!nobs){ snprintf(obs,sizeof obs,"%s",s+12); nobs=1; } else if(strcmp(obs,s+12)){ nobs=2; } } }
  const char *scope;
  if(unk||nobs>1){ scope="unknown";
    for(int k=0;k<nf&&!*sb_;k++) if(!fr[k].f) snprintf(sb_,sizeof sb_,"fold:unregistered#%d",fr[k].node);
    for(int k=0;k<na&&!*sb_;k++) if(!strcmp(ag[k].scope,"unknown")) snprintf(sb_,sizeof sb_,"rule:%s:%s",ag[k].op,ag[k].match); }
  else if(clo){ scope="closed";
    for(int k=0;k<nf&&!*sb_;k++) snprintf(sb_,sizeof sb_,"fold:%s#%d:%s:%s",fr[k].f->kind,fr[k].node,fr[k].f->order,fr[k].f->src);
    for(int k=0;k<na&&!*sb_;k++) if(!strcmp(ag[k].scope,"closed")) snprintf(sb_,sizeof sb_,"rule:%s:%s:%s",ag[k].op,ag[k].match,ag[k].kind); }
  else if(na||nf) scope="any";
  else { scope="vacuous"; snprintf(sb_,sizeof sb_,"empty-pack"); }   /* p3a: an empty pack proves nothing; vacuous does not cover open reuse */
  char di[65], t[200]; snprintf(t,sizeof t,"%s\n%s",reg_h,ovr_h); sha_str(t,strlen(t),di);
  /* canonical JSON, keys sorted as json.dumps(sort_keys=True) */
  SB b={0}; sb_puts(&b,"{\"contract\": "); sb_jstr(&b,contract); sb_puts(&b,", \"decl_inputs\": "); sb_jstr(&b,di); sb_puts(&b,", \"folds\": [");
  for(int k=0;k<nf;k++){ FRec *r=&fr[k]; const char *kd=r->f?r->f->kind:"unregistered", *od=r->f?r->f->order:"?", *os=r->f?r->f->src:"?", *sc=r->f?"closed":"unknown";
    if(k) sb_puts(&b,", ");
    if(r->type==0){ sb_puts(&b,"{\"children\": ["); for(int j=0;j<r->count;j++) sb_printf(&b,"%s%d",j?", ":"",chs[r->ch0+j]); sb_puts(&b,"], \"kind\": "); sb_jstr(&b,kd); sb_printf(&b,", \"n\": %d, \"node\": %d",r->n,r->node); }
    else if(r->type==1){ sb_puts(&b,"{\"kind\": "); sb_jstr(&b,kd); sb_printf(&b,", \"node\": %d",r->node); }
    else { sb_printf(&b,"{\"count\": %d, \"kind\": ",r->count); sb_jstr(&b,kd); sb_printf(&b,", \"node\": %d",r->node); }
    sb_puts(&b,", \"order\": "); sb_jstr(&b,od); sb_puts(&b,", \"order_src\": "); sb_jstr(&b,os); sb_puts(&b,", \"scope\": "); sb_jstr(&b,sc); sb_puts(&b,"}"); }
  sb_puts(&b,"], \"obs\": "); sb_jstr(&b,nobs==1?obs:""); sb_puts(&b,", \"p2h\": \"p2h-decl-1\"");
  if(p4){ sb_puts(&b,", \"p4a\": {\"eps_c\": "); sb_jstr(&b,p4ec); sb_puts(&b,", \"eps_s\": "); sb_jstr(&b,p4es); sb_puts(&b,"}"); }
  sb_puts(&b,", \"registry\": "); sb_jstr(&b,R.version); sb_puts(&b,", \"rules\": [");
  for(int k=0;k<na;k++){ if(k) sb_puts(&b,", "); sb_puts(&b,"{\"kind\": "); sb_jstr(&b,ag[k].kind); sb_puts(&b,", \"match\": "); sb_jstr(&b,ag[k].match); sb_printf(&b,", \"n\": %d, \"op\": ",ag[k].n); sb_jstr(&b,ag[k].op); sb_puts(&b,", \"scope\": "); sb_jstr(&b,ag[k].scope); sb_puts(&b,"}"); }
  sb_puts(&b,"], \"scope\": "); sb_jstr(&b,scope); sb_puts(&b,", \"scope_by\": "); sb_jstr(&b,sb_); sb_puts(&b,", \"weight\": "); sb_jstr(&b,weight); sb_puts(&b,"}\n");
  memset(S,0,sizeof *S); snprintf(S->contract,sizeof S->contract,"%s",contract); snprintf(S->weight,sizeof S->weight,"%s",weight); snprintf(S->scope,sizeof S->scope,"%s",scope);
  snprintf(S->scope_by,sizeof S->scope_by,"%s",sb_); snprintf(S->obs,sizeof S->obs,"%s",nobs==1?obs:""); sha_str(b.p,b.n,S->decl_sha); S->found=1;
  if(p4) snprintf(S->p4a,sizeof S->p4a,"%s %s",p4es,p4ec);
  free(lab); free(labn); free(ag); free(fr); free(chs);
  return b.p;
}
/* manifest "p2h" summary -> S (the load path reads only this and decl.json's sha) */
static int mget(const char *s, const char *key, char *out, size_t n){
  char k[64]; snprintf(k,sizeof k,"\"%s\": \"",key); const char *p=strstr(s,k); out[0]=0; if(!p) return 0; p+=strlen(k);
  const char *e=strchr(p,'"'); if(!e) return 0; size_t m=(size_t)(e-p); if(m>=n) m=n-1; memcpy(out,p,m); out[m]=0; return 1; }
static int p2h_read_sum(const char *dir, P2hSum *S){
  char p[4300]; memset(S,0,sizeof *S); snprintf(p,sizeof p,"%s/manifest.json",dir); size_t n; char *m=slurp(p,&n); if(!m) return 0;
  const char *b=strstr(m,"\"p2h\": {"); if(!b){ free(m); return 0; } const char *e=strchr(b,'}'); if(!e){ free(m); return 0; }
  char blk[2048]; size_t L=(size_t)(e-b); if(L>=sizeof blk) L=sizeof blk-1; memcpy(blk,b,L); blk[L]=0; free(m);
  mget(blk,"contract",S->contract,sizeof S->contract); mget(blk,"weight",S->weight,sizeof S->weight); mget(blk,"scope",S->scope,sizeof S->scope);
  mget(blk,"scope_by",S->scope_by,sizeof S->scope_by); mget(blk,"obs",S->obs,sizeof S->obs); mget(blk,"decl_sha",S->decl_sha,sizeof S->decl_sha); S->found=1;
  mget(blk,"p4a_eps",S->p4a,sizeof S->p4a); return 1; }
/* does the declaration cover the requesting context? 1 yes, 0 refused (why) -- mirrors p2h_decl.py covers() */
static int p2h_covers(const P2hSum *S, const char *req, const char *use, char *why, size_t n){
  const char *c=S->contract, *w=S->weight, *s=S->scope;
  if(!*c||!*w||!strcmp(c,"invalid")||!strcmp(w,"invalid")){ snprintf(why,n,"decl-invalid"); return 0; }
  if(!*s||!strcmp(s,"unknown")){ snprintf(why,n,"scope-unknown:%s",S->scope_by); return 0; }
  if(*S->obs){ char o[160]; snprintf(o,sizeof o,"observation:%s",S->obs);
    if(strcmp(req,o)){ snprintf(why,n,"scope-observation:%s",S->obs); return 0; }
    if(strcmp(c,o)){ snprintf(why,n,"decl-inconsistent:obs=%s,contract=%s",S->obs,c); return 0; } }
  if(!(!strcmp(c,req)||!strcmp(c,"ordered-stream")||(!strcmp(c,"bag")&&!strcmp(req,"set")))){ snprintf(why,n,"contract:%s<%s",c,req); return 0; }
  /* p4a: a full-closure observation is not a projection of the chainer's ordered stream (the chainer's budgeted values
     are not the closure), so only the same declaration covers it */
  if(!strncmp(req,"observation:full-closure",24)&&strcmp(c,req)){ snprintf(why,n,"contract:%s<%s",c,req); return 0; }
  if(!strcmp(use,"open")&&strcmp(s,"any")){ snprintf(why,n,"scope:%s:%s",s,S->scope_by); return 0; }
  if(strcmp(use,"open")&&strcmp(use,"closed")){ snprintf(why,n,"use-unknown:%s",use); return 0; }
  /* p4a: mirrors p2h_decl.py p4a_check */
  if(!strcmp(c,"observation:full-closure-interval")){ char a1[210]="", a2[210]=""; const char *sp=strchr(S->p4a,' ');
    if(sp){ size_t k=(size_t)(sp-S->p4a); if(k<sizeof a1){ memcpy(a1,S->p4a,k); a1[k]=0; } snprintf(a2,sizeof a2,"%s",sp+1); }
    if(!sp||!p4a_eps_ok(a1)||!p4a_eps_ok(a2)||strchr(a2,' ')){ snprintf(why,n,"p4a:eps-invalid"); return 0; }
    if(strcmp(w,"counting")&&strcmp(w,"bool")){ snprintf(why,n,"p4a:mass-pruning-needs-nonnegative-weight"); return 0; } }
  else if(*S->p4a){ snprintf(why,n,"%s",!strcmp(c,"observation:full-closure-tv")?"p4a:eps-on-exact-contract":"p4a:eps-without-full-closure-contract"); return 0; }
  snprintf(why,n,"OK"); return 1; }
char cpx_p2h_reason[600]; double cpx_p2h_us=-1;
static double now_ms(void);
/* the load check: manifest summary + decl.json integrity (sha) + coverage of the requesting context */
static int p2h_check(const char *dir, const CpxOpt *o){
  double t0=now_ms(); P2hSum S; int ok;
  if(!p2h_read_sum(dir,&S)){ snprintf(cpx_p2h_reason,sizeof cpx_p2h_reason,"decl-missing"); ok=0; }
  else { char p[4300], h[65]; snprintf(p,sizeof p,"%s/decl.json",dir); size_t n; char *d=slurp(p,&n);
    if(!d){ snprintf(cpx_p2h_reason,sizeof cpx_p2h_reason,"decl-json-missing"); ok=0; }
    else { sha_str(d,n,h); free(d);
      if(strcmp(h,S.decl_sha)){ snprintf(cpx_p2h_reason,sizeof cpx_p2h_reason,"decl-sha-mismatch"); ok=0; }
      else ok=p2h_covers(&S,o->require,o->use?o->use:"closed",cpx_p2h_reason,sizeof cpx_p2h_reason); } }
  cpx_p2h_us=(now_ms()-t0)*1000.0; return ok; }
/* ---- compile: signature -> cache hit, or export in-process and store ---- */
static double now_ms(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec*1e3+t.tv_nsec/1e6; }
static int write_file(const char *path, const char *p, size_t n){ FILE *f=fopen(path,"wb"); if(!f) return -1; size_t w=fwrite(p,1,n,f); return fclose(f)||w!=n?-1:0; }
static void entry_dir(const char *program, const char *cache, const CpxOpt *o, Sig *s, char *key_out, char dir[4096], int *ok){
  size_t n; char *text=slurp(program,&n); *ok=0; if(!text) return; g_memo=o->memo; ovr_path(program); cpx_signature(text,o,s); free(text);
  snprintf(key_out,64,"%.32s-%.16s",s->sig,s->dyn); snprintf(dir,4096,"%s/%s",cache,key_out); *ok=1;
}
/* replay check (review 1): the captured replay file's sha256 is stored in the entry (replay.sha, by cpx_put_replay).
   On a HIT with opt->replay set, the file about to run is hashed in full and must match; else status 2 (run the chainer). */
/* v3.2 (review 2 finding 3): the replay file loads a dag/map by absolute path (cettapack_pln_load "<dag>" "<map>").
   cpx_put_replay also stores "<sha> <path>" for each loaded file; replay_ok re-hashes them, so the dag/map that is
   actually loaded is checked, not only the replay text. */
static int loaded_paths(const char *replay, char dag[4096], char map[4096]){
  size_t n; char *s=slurp(replay,&n); dag[0]=map[0]=0; if(!s) return 0;
  /* the loader reads its paths from (= (pln-load-args) ("<dag>" "<map>")) (gen_lazy.py), older files inline them */
  const char *k="(= (pln-load-args) (\"", *q=strstr(s,k); int ok=0;
  if(!q){ k="cettapack_pln_load \""; q=strstr(s,k); }
  if(q){ q+=strlen(k); const char *e=strchr(q,'"');
    if(e&&e-q<4096){ memcpy(dag,q,e-q); dag[e-q]=0; q=strchr(e+1,'"');
      if(q){ q++; e=strchr(q,'"'); if(e&&e-q<4096){ memcpy(map,q,e-q); map[e-q]=0; ok=1; } } } }
  if(!ok && strstr(s,"cettapack_pln_load")) ok=-1; /* loads a dag but the paths were not found: refuse, never skip */
  free(s); return ok;
}
static int replay_ok(const char *dir, const char *replay){
  char p[4300], want[65]={0}, got[65], line[8300]; snprintf(p,sizeof p,"%s/replay.sha",dir); FILE *f=fopen(p,"r"); if(!f) return 0;
  int r=fread(want,1,64,f)==64; if(!r){ fclose(f); return 0; } file_hash(replay,got); if(strcmp(want,got)){ fclose(f); return 0; }
  int nl=0; if(!fgets(line,sizeof line,f)) { fclose(f); return 0; } /* rest of line 1 */
  if(!fgets(line,sizeof line,f)) { fclose(f); return 0; } /* line 2: replay path */
  while(fgets(line,sizeof line,f)){ char h[65], path[8200];
    if(sscanf(line,"%64s %8199[^\n]",h,path)!=2){ fclose(f); return 0; }
    file_hash(path,got); if(strcmp(h,got)){ fclose(f); return 0; } nl++; }
  fclose(f); return nl==0||nl==2; /* the replay sha above fixes which of the two applies */
}
int cpx_put_replay(const char *program, const char *cache, const CpxOpt *o, char *key_out){
  Sig s; char dir[4096], man[4200], p[4300], h[65]; int ok; entry_dir(program,cache,o,&s,key_out,dir,&ok); if(!ok||!o->replay) return -1;
  snprintf(man,sizeof man,"%s/manifest.json",dir); if(access(man,R_OK)) return -2;
  char dag[4096], map[4096], hd[65], hm[65]; int ld=loaded_paths(o->replay,dag,map); /* 0: chainer-only replay, loads nothing */
  if(ld<0) return -4;
  file_hash(o->replay,h); char t[13000]; int L;
  if(ld){ file_hash(dag,hd); file_hash(map,hm); L=snprintf(t,sizeof t,"%s\n%s\n%s %s\n%s %s\n",h,o->replay,hd,dag,hm,map); }
  else L=snprintf(t,sizeof t,"%s\n%s\n",h,o->replay);
  snprintf(p,sizeof p,"%s/replay.sha",dir); return write_file(p,t,L);
}
/* status: 0 = HIT (and replay valid if asked), 1 = MISS (exported + stored), 2 = HIT but replay missing/changed, <0 error. */
int cpx_compile(const char *program, const char *cache, const CpxOpt *o, char *key_out, char *dag_out, char *map_out, double *ms_sig, double *ms_export){
  double t0=now_ms(); Sig s; char dir[4096], man[4200]; int ok; entry_dir(program,cache,o,&s,key_out,dir,&ok); if(!ok) return -1;
  *ms_export=0; snprintf(man,sizeof man,"%s/manifest.json",dir);
  snprintf(dag_out,4200,"%s/kb.dag",dir); snprintf(map_out,4200,"%s/kb.map",dir);
  if(access(man,R_OK)==0){ if(o->require&&s.has_decl&&!p2h_check(dir,o)){ *ms_sig=now_ms()-t0; return 3; }  /* p2h: refused at load */
    int st=(o->replay&&!replay_ok(dir,o->replay))?2:0; *ms_sig=now_ms()-t0; return st; }
  *ms_sig=now_ms()-t0;
  size_t n; char *text=slurp(program,&n); if(!text) return -1;
  mkdir(cache,0700); char tmp[4200]; snprintf(tmp,sizeof tmp,"%s/.build-%d-%ld",cache,(int)getpid(),(long)time(NULL)); if(mkdir(tmp,0700)){ free(text); return -2; }
  double t1=now_ms(); Buf d={0}, m={0}, e={0}; cpx_export(text,&d,&m,&e); *ms_export=now_ms()-t1; free(text);
  char p[4300]; int bad=0;
  snprintf(p,sizeof p,"%s/kb.dag",tmp); bad|=write_file(p,d.p?d.p:"",d.n);
  snprintf(p,sizeof p,"%s/kb.map",tmp); bad|=write_file(p,m.p?m.p:"",m.n);
  snprintf(p,sizeof p,"%s/export.err",tmp); bad|=write_file(p,e.p?e.p:"",e.n);
  Buf j={0}; char t[1400], js[800]; comp_json(&s,js,sizeof js);
  snprintf(t,sizeof t,"{\n \"components\": %s,\n \"dyn\": \"%s\",\n \"export_ms\": %.3f,\n",js,s.dyn,*ms_export); buf_puts(&j,t);
  if(s.has_decl){ /* p2h: the declaration of this export (decl.json) and its summary in the manifest */
    P2hSum S; char *dd=p2h_derive(d.p?d.p:"",m.p?m.p:"",o->decl,g_ovr,s.reg_h,s.ovr_h,&S);
    snprintf(p,sizeof p,"%s/decl.json",tmp); bad|=write_file(p,dd,strlen(dd)); free(dd);
    snprintf(t,sizeof t," \"exporter_impl\": \"%s (in-process C)\",\n \"n_query\": %d,\n \"n_static\": %d,\n",CPX_VERSION,s.n_query,s.n_static); buf_puts(&j,t);
    SB q={0}; sb_puts(&q," \"p2h\": {\"contract\": "); sb_jstr(&q,S.contract); sb_puts(&q,", \"decl_sha\": "); sb_jstr(&q,S.decl_sha); sb_puts(&q,", \"obs\": "); sb_jstr(&q,S.obs);
    if(*S.p4a){ sb_puts(&q,", \"p4a_eps\": "); sb_jstr(&q,S.p4a); }
    sb_puts(&q,", \"scope\": "); sb_jstr(&q,S.scope); sb_puts(&q,", \"scope_by\": "); sb_jstr(&q,S.scope_by); sb_puts(&q,", \"weight\": "); sb_jstr(&q,S.weight); sb_puts(&q,"},\n"); buf_puts(&j,q.p); free(q.p);
    snprintf(t,sizeof t," \"program\": \"%s\",\n \"sig\": \"%s\"\n}\n",program,s.sig); buf_puts(&j,t); }
  else { snprintf(t,sizeof t," \"exporter_impl\": \"%s (in-process C)\",\n \"n_query\": %d,\n \"n_static\": %d,\n \"program\": \"%s\",\n \"sig\": \"%s\"\n}\n",CPX_VERSION,s.n_query,s.n_static,program,s.sig); buf_puts(&j,t); }
  snprintf(p,sizeof p,"%s/manifest.json",tmp); bad|=write_file(p,j.p,j.n);
  buf_free(&d); buf_free(&m); buf_free(&e); buf_free(&j);
  if(bad) return -3;
  if(rename(tmp,dir)){ /* lost a race: the other writer's entry has the same key, use it */ }
  if(o->require&&s.has_decl&&!p2h_check(dir,o)) return 3;   /* p2h: built, but refused for the requesting context */
  return 1;
}
