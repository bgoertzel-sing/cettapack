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
typedef struct { const char *kernel, *chainer, *tvlib, *deny, *replay, *memo; } CpxOpt;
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
typedef struct { char sig[65], dyn[65], kb[65], exporter[65], kernel[65], tvlib[65], deny[65], chainer[65]; int n_static, n_query, has_chainer; } Sig;
/* same JSON as sigcache.py json.dumps(components, sort_keys=True); chainer only when given (as in sigcache.py) */
static void comp_json(const Sig *s, char *js, size_t n){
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
  char js[800]; comp_json(s,js,sizeof js); sha_str(js,strlen(js),s->sig); s->n_static=ns; s->n_query=nq; return 0;
}
int cpx_sig_json(const char *program, const CpxOpt *o, char *out, size_t n){
  g_memo=o->memo; size_t L; char *text=slurp(program,&L); if(!text) return -1; Sig s; cpx_signature(text,o,&s); free(text);
  char js[800]; comp_json(&s,js,sizeof js);
  snprintf(out,n,"{\"components\": %s, \"dyn\": \"%s\", \"n_query\": %d, \"n_static\": %d, \"sig\": \"%s\"}",js,s.dyn,s.n_query,s.n_static,s.sig); return 0;
}
/* ---- compile: signature -> cache hit, or export in-process and store ---- */
static double now_ms(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec*1e3+t.tv_nsec/1e6; }
static int write_file(const char *path, const char *p, size_t n){ FILE *f=fopen(path,"wb"); if(!f) return -1; size_t w=fwrite(p,1,n,f); return fclose(f)||w!=n?-1:0; }
static void entry_dir(const char *program, const char *cache, const CpxOpt *o, Sig *s, char *key_out, char dir[4096], int *ok){
  size_t n; char *text=slurp(program,&n); *ok=0; if(!text) return; g_memo=o->memo; cpx_signature(text,o,s); free(text);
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
  if(access(man,R_OK)==0){ int st=(o->replay&&!replay_ok(dir,o->replay))?2:0; *ms_sig=now_ms()-t0; return st; }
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
  snprintf(t,sizeof t," \"exporter_impl\": \"%s (in-process C)\",\n \"n_query\": %d,\n \"n_static\": %d,\n \"program\": \"%s\",\n \"sig\": \"%s\"\n}\n",CPX_VERSION,s.n_query,s.n_static,program,s.sig); buf_puts(&j,t);
  snprintf(p,sizeof p,"%s/manifest.json",tmp); bad|=write_file(p,j.p,j.n);
  buf_free(&d); buf_free(&m); buf_free(&e); buf_free(&j);
  if(bad) return -3;
  if(rename(tmp,dir)){ /* lost a race: the other writer's entry has the same key, use it */ }
  return 1;
}
