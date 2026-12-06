/* kernel/joint/jsg.c: plan compiler (min-fill bucket tree, product-tree
 * fan-in, arena layout, op metadata, dirty-op graph) and the jt_run primitive.
 * See jsg.h for the API.  No dependency on the rest of cettapack. */
#include "jsg.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <stdint.h>
#include <math.h>

#define MAXCV 64              /* variables per op (odometer digits) */
#ifdef JSG_COUNT                /* instrumented build: count odometer steps and zero products */
long jsg_count_iters, jsg_count_zero, jsg_count_bigiters;
#endif

static char g_err[256];
const char *jsg_last_error(void) { return g_err; }
/* S6 plan-time budget: 0 = unlimited.  A plan over budget is refused before
 * its arena is allocated; jsg_last_error_kind() tells why (JSG_ERR_*). */
static long g_max_work = 0, g_max_table = 0;
static int g_errkind = 0;
void jsg_set_budget(long max_work, long max_table) { g_max_work = max_work; g_max_table = max_table; }
int jsg_last_error_kind(void) { return g_errkind; }
static void *xmalloc(size_t n) { void *p = malloc(n ? n : 1); if (!p) { fprintf(stderr, "jsg: out of memory\n"); abort(); } return p; }
static void *xcalloc(size_t n, size_t s) { void *p = calloc(n ? n : 1, s ? s : 1); if (!p) { fprintf(stderr, "jsg: out of memory\n"); abort(); } return p; }
static void *xrealloc(void *p, size_t n) { p = realloc(p, n ? n : 1); if (!p) { fprintf(stderr, "jsg: out of memory\n"); abort(); } return p; }

/* ---------------- model ---------------- */
typedef struct { int nv; int *vars; double *tab; long size; } factor_t;
struct jsg_model { int nvars; int *card; int nf, capf; factor_t *f; };

jsg_model *jsg_model_new(int nvars, const int *card) {
  if (nvars <= 0) return NULL;
  jsg_model *m = xcalloc(1, sizeof *m);
  m->nvars = nvars; m->card = xmalloc(sizeof(int) * nvars);
  for (int i = 0; i < nvars; i++) { if (card[i] < 1) { free(m->card); free(m); return NULL; } m->card[i] = card[i]; }
  return m;
}
int jsg_model_add_factor(jsg_model *m, int nv, const int *vars, const double *table) {
  if (nv < 0 || nv > MAXCV) return -1;
  long size = 1;
  for (int i = 0; i < nv; i++) {
    if (vars[i] < 0 || vars[i] >= m->nvars) return -1;
    for (int j = 0; j < i; j++) if (vars[j] == vars[i]) return -1;
    size *= m->card[vars[i]];
  }
  for (long i = 0; i < size; i++) if (!(table[i] >= 0.0) || isinf(table[i])) return -1;
  if (m->nf == m->capf) { m->capf = m->capf ? 2 * m->capf : 16; m->f = xrealloc(m->f, sizeof(factor_t) * m->capf); }
  factor_t *f = &m->f[m->nf];
  f->nv = nv; f->vars = xmalloc(sizeof(int) * nv); memcpy(f->vars, vars, sizeof(int) * nv);
  f->size = size; f->tab = xmalloc(sizeof(double) * size); memcpy(f->tab, table, sizeof(double) * size);
  return m->nf++;
}
int jsg_model_add_factors(jsg_model *m, int nf, const int *nv, const int *vars, const double *tabs) {
  for (int f = 0; f < nf; f++) {
    long sz = 1;
    if (jsg_model_add_factor(m, nv[f], vars, tabs) < 0) return -(f + 1);
    for (int i = 0; i < nv[f]; i++) sz *= m->card[vars[i]];
    vars += nv[f]; tabs += sz;
  }
  return 0;
}
void jsg_model_free(jsg_model *m) {
  if (!m) return;
  for (int i = 0; i < m->nf; i++) { free(m->f[i].vars); free(m->f[i].tab); }
  free(m->f); free(m->card); free(m);
}

/* ---------------- plan structures ---------------- */
typedef struct {                 /* arena slot (scope row-major), or a view into a factor table */
  long off, size; int ns; int *scope;
  double *src; long base; long *str;  /* view: data = src + base, strides str[] per scope var */
} region_t;
typedef struct {                 /* evidence reduction of one factor (or clamp slot) */
  double *src; long srcsize;     /* plan-owned table (editable) */
  int nu; int *ucard; long *ustr; /* unobserved vars: card and source stride */
  int no; int *oidx; long *ostr;  /* observed vars: index into obs[] and source stride */
  int reg;                        /* output region, -1 for a constant */
  double cval;                    /* constant value when reg < 0 */
  int dirty, zero;                /* zero: constant with value 0 */
} reduce_t;
typedef struct {
  int kind;                       /* 0 collect (normalise, log into logz), 1 normalise only */
  int n; int *card; long *ost;    /* op variables, output strides */
  int nin; int *inreg; long *ist; /* input regions and strides (nin * n) */
  int outreg; long iters;
  double lognorm;                /* log of the normaliser, used when uselog */
  double norm; int uselog;        /* linear normaliser (collect ops) */
  int failed;                     /* zero mass at the last run */
} op_t;

struct jsg_plan {
  int nvars; int *card;
  int nobs; int *obsvar; int *obsval;
  int nred; reduce_t *red;
  int *fid2red, nf;               /* model factor id -> reduce entry; number of model factors */
  int nreg, capreg; region_t *reg; int *regdirty;
  int nops, capops; op_t *ops;
  double *arena; long arena_n;
  int nq; int *qvar; int *qreg; int margn;
  int npairs; int *pairs; int *clampred; /* per pair: reduce entry of a's clamp slot */
  int *qindex;                    /* var -> query index or -1 */
  int ran;
  int nfailed, nzero;             /* impossibility is a property of the state */
  int *cons_off, *cons;           /* region -> consuming ops (CSR) */
  int *obsred_off, *obsred;       /* observation -> reduce entries (CSR) */
  int *dlist, ndl;
  int *constred, nconst;           /* fully observed factors */                /* reduce entries marked dirty */
  int *heap, nheap; char *opmark; /* pending dirty ops (min-heap by op index) */
  jsg_stats st;
};

static int new_region(jsg_plan *p, int ns, const int *scope) {
  if (p->nreg == p->capreg) { p->capreg = p->capreg ? 2 * p->capreg : 64; p->reg = xrealloc(p->reg, sizeof(region_t) * p->capreg); }
  region_t *r = &p->reg[p->nreg];
  r->ns = ns; r->scope = xmalloc(sizeof(int) * (ns ? ns : 1)); memcpy(r->scope, scope, sizeof(int) * ns);
  long size = 1; for (int i = 0; i < ns; i++) size *= p->card[scope[i]];
  r->size = size; r->off = p->arena_n; p->arena_n += size;
  r->src = NULL; r->base = 0; r->str = NULL;
  return p->nreg++;
}
static long region_stride(const jsg_plan *p, int reg, int var) {
  const region_t *r = &p->reg[reg]; long s = 1;
  if (r->str) { for (int i = 0; i < r->ns; i++) if (r->scope[i] == var) return r->str[i]; return 0; }
  for (int i = r->ns - 1; i >= 0; i--) { if (r->scope[i] == var) return s; s *= p->card[r->scope[i]]; }
  return 0;
}

/* op over the union of its input scopes and output scope */
static int new_op(jsg_plan *p, int kind, int nin, const int *inreg, int outns, const int *outscope) {
  int vars[MAXCV], n = 0;
  for (int i = 0; i < outns; i++) vars[n++] = outscope[i];
  for (int k = 0; k < nin; k++) {
    const region_t *r = &p->reg[inreg[k]];
    for (int i = 0; i < r->ns; i++) {
      int v = r->scope[i], seen = 0;
      for (int j = 0; j < n; j++) if (vars[j] == v) { seen = 1; break; }
      if (!seen) { if (n == MAXCV) return -1; vars[n++] = v; }
    }
  }
  int out = new_region(p, outns, outscope);
  if (p->nops == p->capops) { p->capops = p->capops ? 2 * p->capops : 64; p->ops = xrealloc(p->ops, sizeof(op_t) * p->capops); }
  op_t *o = &p->ops[p->nops];
  o->kind = kind; o->n = n; o->nin = nin; o->outreg = out; o->lognorm = 0.0; o->norm = 1.0; o->uselog = 0; o->failed = 0;
  o->card = xmalloc(sizeof(int) * (n ? n : 1)); o->ost = xmalloc(sizeof(long) * (n ? n : 1));
  o->inreg = xmalloc(sizeof(int) * (nin ? nin : 1)); o->ist = xmalloc(sizeof(long) * (nin * n > 0 ? nin * n : 1));
  long iters = 1;
  for (int j = 0; j < n; j++) { o->card[j] = p->card[vars[j]]; iters *= o->card[j]; o->ost[j] = region_stride(p, out, vars[j]); }
  for (int k = 0; k < nin; k++) { o->inreg[k] = inreg[k]; for (int j = 0; j < n; j++) o->ist[k * n + j] = region_stride(p, inreg[k], vars[j]); }
  o->iters = iters;
  p->st.work_units += iters * (nin + 1);
  if (p->st.work_units > (1L << 60)) p->st.work_units = 1L << 60;
  return p->nops++;
}

/* ---------------- elimination order: min-fill with a degree cap ---------------- */
typedef uint64_t word;
#define BIT(row, j) (((row)[(j) >> 6] >> ((j) & 63)) & 1)
#define SETB(row, j) ((row)[(j) >> 6] |= (word)1 << ((j) & 63))
#define CLRB(row, j) ((row)[(j) >> 6] &= ~((word)1 << ((j) & 63)))

/* h hidden vars (local ids 0..h-1), adjacency bit matrix adj (h rows of W words).
 * Fills order[] and clique lists (cl[pos] = vars of the clique formed by order[pos],
 * excluding the variable itself, in local ids). */
/* Returns the number of positions ordered: h, or pos + 1 when maxlog > 0 and
 * the clique of position pos has more than exp(maxlog) states (S6: the
 * table budget is refused as soon as the order shows it). */
static int elim_order(int h, int W, word *adj, const int *lcard, int degcap, double maxlog,
                      int *order, int **nbr, int *nnbr) {
  int *alive = xmalloc(sizeof(int) * h), *deg = xcalloc(h, sizeof(int)), *dirty = xmalloc(sizeof(int) * h);
  long *fill = xmalloc(sizeof(long) * h); double *wgt = xmalloc(sizeof(double) * h);
  word *alivem = xcalloc(W, sizeof(word));
  for (int v = 0; v < h; v++) { alive[v] = 1; dirty[v] = 1; SETB(alivem, v); }
  double *lc = xmalloc(sizeof(double) * (h ? h : 1));
  for (int v = 0; v < h; v++) lc[v] = log((double)lcard[v]);
  for (int v = 0; v < h; v++) { int d = 0; for (int w = 0; w < W; w++) d += __builtin_popcountll(adj[(long)v * W + w]); deg[v] = d; }
  /* clique weight (log states of v and its neighbours), kept up to date incrementally */
  for (int v = 0; v < h; v++) { word *rv = adj + (long)v * W; double wg = lc[v];
    for (int w = 0; w < W; w++) { word x = rv[w]; while (x) { int u = w * 64 + __builtin_ctzll(x); x &= x - 1; wg += lc[u]; } }
    wgt[v] = wg; }
  int *nb = xmalloc(sizeof(int) * h);
  for (int pos = 0; pos < h; pos++) {
    /* one ascending pass over the alive set: rescore dirty capped candidates
     * and keep the best (least fill, then least clique weight, then lowest index) */
    int best = -1;
    for (int aw = 0; aw < W; aw++) { word am = alivem[aw]; while (am) { int v = aw * 64 + __builtin_ctzll(am); am &= am - 1;
      if (dirty[v]) {
        dirty[v] = 0;
        word *rv = adj + (long)v * W;
        if (deg[v] > degcap) { fill[v] = -1; continue; }
        long f2 = 0;
        int wlo = 0, whi = W - 1;                 /* rv & ~ru is zero outside rv's nonzero words */
        while (wlo < W && !rv[wlo]) wlo++;
        while (whi > wlo && !rv[whi]) whi--;
        for (int w = wlo; w <= whi && w < W; w++) { word x = rv[w]; while (x) { int u = w * 64 + __builtin_ctzll(x); x &= x - 1;
          word *ru = adj + (long)u * W; long c = 0;
          for (int t = wlo; t <= whi; t++) c += __builtin_popcountll(rv[t] & ~ru[t]);
          f2 += c - 1; /* minus u itself */ } }
        fill[v] = f2 / 2;
      }
      if (fill[v] >= 0 && (best < 0 || fill[v] < fill[best] || (fill[v] == fill[best] && wgt[v] < wgt[best] - 1e-12))) best = v;
    } }
    if (best < 0) for (int v = 0; v < h; v++) if (alive[v]) {
      if (best < 0 || deg[v] < deg[best] || (deg[v] == deg[best] && wgt[v] < wgt[best] - 1e-12)) best = v;
    }
    int v = best; order[pos] = v;
    word *rv = adj + (long)v * W;
    int k = 0;
    for (int w = 0; w < W; w++) { word x = rv[w]; while (x) { nb[k++] = w * 64 + __builtin_ctzll(x); x &= x - 1; } }
    nbr[pos] = xmalloc(sizeof(int) * (k ? k : 1)); memcpy(nbr[pos], nb, sizeof(int) * k); nnbr[pos] = k;
    if (maxlog > 0 && wgt[v] > maxlog + 1e-9) {
      free(alive); free(deg); free(dirty); free(fill); free(wgt); free(alivem); free(nb); free(lc);
      return pos + 1;
    }
    /* connect neighbours; mark vars adjacent to both ends of a new edge dirty */
    for (int a = 0; a < k; a++) for (int b = a + 1; b < k; b++) {
      int x = nb[a], y = nb[b];
      word *rx = adj + (long)x * W, *ry = adj + (long)y * W;
      if (!BIT(rx, y)) {
        SETB(rx, y); SETB(ry, x); deg[x]++; deg[y]++; wgt[x] += lc[y]; wgt[y] += lc[x];
        /* a common neighbour z outside N(v) loses exactly one missing pair (x, y)
         * and nothing else changes around it: update its fill count in place
         * (same value a rescore would give); neighbours of v are rescored */
        for (int t = 0; t < W; t++) { word c = rx[t] & ry[t]; while (c) { int z = t * 64 + __builtin_ctzll(c); c &= c - 1;
          if (z == v || dirty[z]) continue;
          if (BIT(rv, z)) dirty[z] = 1; else if (fill[z] > 0) fill[z]--; } }
      }
    }
    for (int a = 0; a < k; a++) { int x = nb[a]; CLRB(adj + (long)x * W, v); deg[x]--; wgt[x] -= lc[v]; dirty[x] = 1; }
    memset(rv, 0, sizeof(word) * W); alive[v] = 0; CLRB(alivem, v);
  }
  free(alive); free(deg); free(dirty); free(fill); free(wgt); free(alivem); free(nb); free(lc);
  return h;
}

/* ---------------- compile ---------------- */
typedef struct { int n, cap; int *a; } ivec;
static void iv_push(ivec *v, int x) { if (v->n == v->cap) { v->cap = v->cap ? 2 * v->cap : 4; v->a = xrealloc(v->a, sizeof(int) * v->cap); } v->a[v->n++] = x; }

static int add_reduce(jsg_plan *p, int nv, const int *vars, const double *tab, const int *obsidx) {
  reduce_t *r = &p->red[p->nred];
  long size = 1; for (int i = 0; i < nv; i++) size *= p->card[vars[i]];
  r->src = xmalloc(sizeof(double) * size); memcpy(r->src, tab, sizeof(double) * size); r->srcsize = size;
  r->ucard = xmalloc(sizeof(int) * (nv ? nv : 1)); r->ustr = xmalloc(sizeof(long) * (nv ? nv : 1));
  r->oidx = xmalloc(sizeof(int) * (nv ? nv : 1)); r->ostr = xmalloc(sizeof(long) * (nv ? nv : 1));
  r->nu = r->no = 0; r->dirty = 1; r->zero = 0; r->cval = 1.0;
  int uscope[MAXCV]; long s = 1;
  long str[MAXCV]; for (int i = nv - 1; i >= 0; i--) { str[i] = s; s *= p->card[vars[i]]; }
  for (int i = 0; i < nv; i++) {
    if (obsidx[vars[i]] >= 0) { r->oidx[r->no] = obsidx[vars[i]]; r->ostr[r->no++] = str[i]; }
    else { uscope[r->nu] = vars[i]; r->ucard[r->nu] = p->card[vars[i]]; r->ustr[r->nu++] = str[i]; }
  }
  r->reg = -1;
  if (r->nu) {
    r->reg = new_region(p, r->nu, uscope);
    region_t *g = &p->reg[r->reg];
    p->arena_n -= g->size; g->off = -1;            /* no arena space: a view */
    g->src = r->src; g->str = xmalloc(sizeof(long) * r->nu);
    memcpy(g->str, r->ustr, sizeof(long) * r->nu);
  }
  return p->nred++;
}

jsg_plan *jsg_compile(const jsg_model *m, int nobs, const int *obsvars,
                      int nq, const int *qvars, int npairs, const int *pairs, int fan, int degcap) {
  g_err[0] = 0; g_errkind = 0;
  if (fan <= 0) fan = 12;
  if (fan < 2) fan = 2;
  if (fan > 4096) fan = 4096;
  if (degcap <= 0) degcap = 48;
  int N = m->nvars;
  jsg_plan *p = xcalloc(1, sizeof *p);
  p->nvars = N; p->card = xmalloc(sizeof(int) * N); memcpy(p->card, m->card, sizeof(int) * N);
  int *obsidx = xmalloc(sizeof(int) * N); for (int i = 0; i < N; i++) obsidx[i] = -1;
  p->nobs = nobs; p->obsvar = xmalloc(sizeof(int) * (nobs ? nobs : 1)); p->obsval = xcalloc(nobs, sizeof(int));
  for (int i = 0; i < nobs; i++) {
    int v = obsvars[i];
    if (v < 0 || v >= N || obsidx[v] >= 0) { snprintf(g_err, sizeof g_err, "bad or repeated observed var %d", v); goto fail; }
    obsidx[v] = i; p->obsvar[i] = v;
  }
  /* internal query list: user queries, then pair variables not already asked */
  p->qindex = xmalloc(sizeof(int) * N); for (int i = 0; i < N; i++) p->qindex[i] = -1;
  int *allq = xmalloc(sizeof(int) * (nq + 2 * npairs + 1)); int nall = 0;
  for (int i = 0; i < nq; i++) {
    int v = qvars[i];
    if (v < 0 || v >= N || obsidx[v] >= 0 || p->qindex[v] >= 0) { snprintf(g_err, sizeof g_err, "bad query var %d (observed or repeated)", v); free(allq); goto fail; }
    p->qindex[v] = nall; allq[nall++] = v;
  }
  p->nq = nq; p->margn = 0; for (int i = 0; i < nq; i++) p->margn += p->card[qvars[i]];
  p->npairs = npairs; p->pairs = xmalloc(sizeof(int) * (4 * npairs + 1));
  for (int i = 0; i < npairs; i++) {
    int a = pairs[4*i], va = pairs[4*i+1], b = pairs[4*i+2], vb = pairs[4*i+3];
    if (a < 0 || a >= N || b < 0 || b >= N || obsidx[a] >= 0 || obsidx[b] >= 0 || va < 0 || va >= p->card[a] || vb < 0 || vb >= p->card[b]) {
      snprintf(g_err, sizeof g_err, "bad pair %d", i); free(allq); goto fail; }
    memcpy(p->pairs + 4*i, pairs + 4*i, sizeof(int) * 4);
    if (p->qindex[a] < 0) { p->qindex[a] = nall; allq[nall++] = a; }
    if (p->qindex[b] < 0) { p->qindex[b] = nall; allq[nall++] = b; }
  }
  /* hidden variables and interaction graph */
  int *loc = xmalloc(sizeof(int) * N), h = 0;
  for (int v = 0; v < N; v++) loc[v] = obsidx[v] < 0 ? h++ : -1;
  int *hv = xmalloc(sizeof(int) * (h ? h : 1)), *lcard = xmalloc(sizeof(int) * (h ? h : 1));
  for (int v = 0; v < N; v++) if (loc[v] >= 0) { hv[loc[v]] = v; lcard[loc[v]] = p->card[v]; }
  p->st.nhidden = h;
  int W = (h + 63) / 64; if (W == 0) W = 1;
  word *adj = xcalloc((size_t)(h ? h : 1) * W, sizeof(word));
  /* edges from the factor scopes minus observed vars (the reduced regions'
   * scopes), so the order and the S6 table check come before any reduction */
  for (int f = 0; f < m->nf; f++) {
    const factor_t *fa = &m->f[f];
    for (int i = 0; i < fa->nv; i++) { int x = loc[fa->vars[i]]; if (x < 0) continue;
      for (int j = i + 1; j < fa->nv; j++) { int y = loc[fa->vars[j]]; if (y < 0) continue;
        SETB(adj + (long)x * W, y); SETB(adj + (long)y * W, x); } }
  }
  int *order = xmalloc(sizeof(int) * (h ? h : 1)), **nbr = xmalloc(sizeof(int *) * (h ? h : 1)), *nnbr = xmalloc(sizeof(int) * (h ? h : 1));
  int nord = elim_order(h, W, adj, lcard, degcap, g_max_table > 0 ? log((double)g_max_table) : 0.0, order, nbr, nnbr);
  free(adj);
  if (nord < h) {                 /* S6: a clique above the table budget; refused before any op or arena */
    int pos = nord - 1; long states = lcard[order[pos]];
    for (int k = 0; k < nnbr[pos]; k++) states = states > (1L << 48) ? (1L << 48) : states * lcard[nbr[pos][k]];
    g_errkind = JSG_ERR_TABLE;
    snprintf(g_err, sizeof g_err, "clique of %d vars, %ld states > %ld (at elimination step %d of %d)",
             nnbr[pos] + 1, states, g_max_table, nord, h);
    p->st.max_clique_vars = nnbr[pos] + 1; p->st.max_clique_states = states;
    for (int i = 0; i < nord; i++) free(nbr[i]);
    free(nbr); free(nnbr); free(order); free(loc); free(hv); free(lcard); free(allq);
    goto fail2;
  }
  /* evidence reduction entries: model factors, then one clamp slot per pair */
  p->red = xcalloc(m->nf + npairs + 1, sizeof(reduce_t));
  p->fid2red = xmalloc(sizeof(int) * (m->nf + 1)); p->nf = m->nf;
  for (int f = 0; f < m->nf; f++) p->fid2red[f] = add_reduce(p, m->f[f].nv, m->f[f].vars, m->f[f].tab, obsidx);
  p->clampred = xmalloc(sizeof(int) * (npairs + 1));
  for (int i = 0; i < npairs; i++) {
    int a = p->pairs[4*i]; double *ones = xmalloc(sizeof(double) * p->card[a]);
    for (int j = 0; j < p->card[a]; j++) ones[j] = 1.0;
    p->clampred[i] = add_reduce(p, 1, &a, ones, obsidx); free(ones);
  }
  int *posof = xmalloc(sizeof(int) * (h ? h : 1));
  for (int i = 0; i < h; i++) posof[order[i]] = i;
  /* buckets: clique of order[pos] = {v} u nbr; parent = earliest-eliminated neighbour */
  int *parent = xmalloc(sizeof(int) * (h ? h : 1));
  int **clq = xmalloc(sizeof(int *) * (h ? h : 1)), *nclq = xmalloc(sizeof(int) * (h ? h : 1));
  for (int pos = 0; pos < h; pos++) {
    int par = -1; long states = lcard[order[pos]];
    clq[pos] = xmalloc(sizeof(int) * (nnbr[pos] + 1)); nclq[pos] = 0;
    clq[pos][nclq[pos]++] = hv[order[pos]];
    for (int k = 0; k < nnbr[pos]; k++) {
      int u = nbr[pos][k]; clq[pos][nclq[pos]++] = hv[u]; states = states > (1L << 48) ? (1L << 48) : states * lcard[u];
      if (par < 0 || posof[u] < par) par = posof[u];
    }
    parent[pos] = par;
    if (g_max_table > 0 && states > g_max_table) {
      g_errkind = JSG_ERR_TABLE;
      snprintf(g_err, sizeof g_err, "clique of %d vars, %ld states > %ld", nclq[pos], states, g_max_table);
      if (states > p->st.max_clique_states) p->st.max_clique_states = states;
      for (int i = 0; i <= pos; i++) free(clq[i]);
      for (int i = 0; i < h; i++) free(nbr[i]);
      free(nbr); free(nnbr); free(clq); free(nclq); free(order); free(posof); free(parent);
      free(loc); free(hv); free(lcard); free(allq);
      goto fail2;
    }
    if (nclq[pos] > MAXCV) { snprintf(g_err, sizeof g_err, "clique of %d vars exceeds %d", nclq[pos], MAXCV); goto fail2; }
    if (nclq[pos] > p->st.max_clique_vars) p->st.max_clique_vars = nclq[pos];
    if (states > p->st.max_clique_states) p->st.max_clique_states = states;
  }
  p->st.ncliques = h;
  {
  ivec *inl = xcalloc(h ? h : 1, sizeof(ivec));
  for (int r = 0; r < p->nred; r++) {
    reduce_t *e = &p->red[r]; if (e->reg < 0) continue;
    region_t *g = &p->reg[e->reg]; int b = -1;
    for (int i = 0; i < g->ns; i++) { int ps = posof[loc[g->scope[i]]]; if (b < 0 || ps < b) b = ps; }
    iv_push(&inl[b], e->reg);
  }
  /* collect pass with product-tree fan-in */
  int capr = 0; int *chpar = NULL, *prodop = NULL;
#define ENSURE_REG() do { if (p->nreg > capr) { int oc = capr; capr = p->nreg * 2 + 64; chpar = xrealloc(chpar, sizeof(int) * capr); prodop = xrealloc(prodop, sizeof(int) * capr); for (int z = oc; z < capr; z++) { chpar[z] = -1; prodop[z] = -1; } } } while (0)
  ENSURE_REG();
  ivec *top = xcalloc(h ? h : 1, sizeof(ivec));
  int *upreg = xmalloc(sizeof(int) * (h ? h : 1));
  for (int pos = 0; pos < h; pos++) {
    ivec cur = inl[pos]; inl[pos].a = NULL; inl[pos].n = inl[pos].cap = 0;
    while (cur.n > fan) {
      ivec nxt = {0, 0, NULL};
      for (int i = 0; i < cur.n; i += fan) {
        int g = cur.n - i < fan ? cur.n - i : fan;
        if (g == 1) { iv_push(&nxt, cur.a[i]); continue; }
        int us[MAXCV], nu = 0;      /* union scope of the group, in clique order */
        for (int c = 0; c < nclq[pos]; c++) {
          int v = clq[pos][c], in = 0;
          for (int k = 0; k < g && !in; k++) { region_t *rg = &p->reg[cur.a[i + k]]; for (int t = 0; t < rg->ns; t++) if (rg->scope[t] == v) { in = 1; break; } }
          if (in) us[nu++] = v;
        }
        int o = new_op(p, 0, g, cur.a + i, nu, us);
        if (o < 0) { snprintf(g_err, sizeof g_err, "op too wide"); goto fail3; }
        int out = p->ops[o].outreg; ENSURE_REG(); prodop[out] = o;
        for (int k = 0; k < g; k++) chpar[cur.a[i + k]] = out;
        iv_push(&nxt, out);
      }
      free(cur.a); cur = nxt;
    }
    top[pos] = cur;
    int o = new_op(p, 0, cur.n, cur.a, nclq[pos] - 1, clq[pos] + 1);
    if (o < 0) { snprintf(g_err, sizeof g_err, "op too wide"); goto fail3; }
    upreg[pos] = p->ops[o].outreg; ENSURE_REG(); prodop[upreg[pos]] = o;
    if (parent[pos] >= 0) iv_push(&inl[parent[pos]], upreg[pos]);
  }
  /* buckets on a path to a query */
  int *need = xcalloc(h ? h : 1, sizeof(int));
  for (int i = 0; i < nall; i++) { int b = posof[loc[allq[i]]]; while (b >= 0 && !need[b]) { need[b] = 1; b = parent[b]; } }
  int *down = xmalloc(sizeof(int) * (h ? h : 1)); for (int i = 0; i < h; i++) down[i] = -1;
  int *cav = NULL; int capc = 0;
  int lst[MAXCV + 2 * 4096];  /* inputs of one cavity op: at most fan + 1 */
  for (int pos = h - 1; pos >= 0; pos--) {
    if (!need[pos] || parent[pos] < 0) continue;
    int P = parent[pos];
    /* chain from this bucket's up message to P's top level */
    int chain[256], nch = 0, x = upreg[pos];
    while (x >= 0) { if (nch == 256) { snprintf(g_err, sizeof g_err, "product tree too deep"); goto fail3; } chain[nch++] = x; x = chpar[x]; }
    /* cavity of each chain node from the top down; cav[region] memoised */
    if (capc < p->nreg + 1) { int oc = capc; capc = 2 * p->nreg + 64; cav = xrealloc(cav, sizeof(int) * capc); for (int z = oc; z < capc; z++) cav[z] = -1; }
    int prev = -1;  /* cavity region of the parent chunk of chain[i] */
    for (int i = nch - 1; i >= 0; i--) {
      int node = chain[i], n = 0;
      if (i < nch - 1) prev = cav[chain[i + 1]];
      if (i < nch - 1 && prev < 0) { snprintf(g_err, sizeof g_err, "internal: missing cavity"); goto fail3; }
      if (i == nch - 1) { if (down[P] >= 0) lst[n++] = down[P]; for (int k = 0; k < top[P].n; k++) if (top[P].a[k] != node) lst[n++] = top[P].a[k]; }
      else { op_t *po = &p->ops[prodop[chain[i + 1]]]; lst[n++] = prev; for (int k = 0; k < po->nin; k++) if (po->inreg[k] != node) lst[n++] = po->inreg[k]; }
      if (i == 0) {
        int o = new_op(p, 1, n, lst, nclq[pos] - 1, clq[pos] + 1);
        if (o < 0) { snprintf(g_err, sizeof g_err, "op too wide"); goto fail3; }
        down[pos] = p->ops[o].outreg; ENSURE_REG();
      } else if (cav[node] < 0) {
        int o = new_op(p, 1, n, lst, nclq[P], clq[P]);
        if (o < 0) { snprintf(g_err, sizeof g_err, "op too wide"); goto fail3; }
        ENSURE_REG();
        if (capc < p->nreg + 1) { int oc = capc; capc = 2 * p->nreg + 64; cav = xrealloc(cav, sizeof(int) * capc); for (int z = oc; z < capc; z++) cav[z] = -1; }
        cav[node] = p->ops[o].outreg;
      }
    }
  }
  /* readouts */
  p->qvar = xmalloc(sizeof(int) * (nall ? nall : 1)); p->qreg = xmalloc(sizeof(int) * (nall ? nall : 1));
  for (int i = 0; i < nall; i++) {
    int q = allq[i], pos = posof[loc[q]], n = 0;
    for (int k = 0; k < top[pos].n; k++) lst[n++] = top[pos].a[k];
    if (down[pos] >= 0) lst[n++] = down[pos];
    int o = new_op(p, 1, n, lst, 1, &q);
    if (o < 0) { snprintf(g_err, sizeof g_err, "op too wide"); goto fail3; }
    p->qvar[i] = q; p->qreg[i] = p->ops[o].outreg;
  }
  free(need); free(down); free(cav); free(chpar); free(prodop); free(upreg);
  for (int i = 0; i < h; i++) { free(top[i].a); free(inl[i].a); }
  free(top); free(inl);
  goto done;
fail3:
  free(chpar); free(prodop);
  goto fail2;
  }
done:
  if (g_max_work > 0 && p->st.work_units > g_max_work) {
    g_errkind = JSG_ERR_WORK;
    snprintf(g_err, sizeof g_err, "%ld work units > %ld", p->st.work_units, g_max_work);
    for (int i = 0; i < h; i++) { free(nbr[i]); free(clq[i]); }
    free(nbr); free(nnbr); free(clq); free(nclq); free(order); free(posof); free(parent);
    free(loc); free(hv); free(lcard); free(allq);
    goto fail2;
  }
  p->arena = xcalloc(p->arena_n, sizeof(double));
  p->regdirty = xcalloc(p->nreg, sizeof(int));
  p->cons_off = xcalloc(p->nreg + 1, sizeof(int));
  for (int i = 0; i < p->nops; i++) for (int k = 0; k < p->ops[i].nin; k++) p->cons_off[p->ops[i].inreg[k] + 1]++;
  for (int r = 0; r < p->nreg; r++) p->cons_off[r + 1] += p->cons_off[r];
  p->cons = xmalloc(sizeof(int) * (p->cons_off[p->nreg] + 1));
  { int *fill = xcalloc(p->nreg + 1, sizeof(int));
    for (int i = 0; i < p->nops; i++) for (int k = 0; k < p->ops[i].nin; k++) { int r = p->ops[i].inreg[k]; p->cons[p->cons_off[r] + fill[r]++] = i; }
    free(fill); }
  p->obsred_off = xcalloc(p->nobs + 1, sizeof(int));
  for (int r = 0; r < p->nred; r++) for (int i = 0; i < p->red[r].no; i++) p->obsred_off[p->red[r].oidx[i] + 1]++;
  for (int i = 0; i < p->nobs; i++) p->obsred_off[i + 1] += p->obsred_off[i];
  p->obsred = xmalloc(sizeof(int) * (p->obsred_off[p->nobs] + 1));
  { int *fill = xcalloc(p->nobs + 1, sizeof(int));
    for (int r = 0; r < p->nred; r++) for (int i = 0; i < p->red[r].no; i++) { int o = p->red[r].oidx[i]; p->obsred[p->obsred_off[o] + fill[o]++] = r; }
    free(fill); }
  p->dlist = xmalloc(sizeof(int) * (p->nred + 1)); p->ndl = 0;
  p->constred = xmalloc(sizeof(int) * (p->nred + 1)); p->nconst = 0;
  for (int r = 0; r < p->nred; r++) if (p->red[r].reg < 0) p->constred[p->nconst++] = r;
  p->heap = xmalloc(sizeof(int) * (p->nops + 1)); p->nheap = 0; p->opmark = xcalloc(p->nops + 1, 1);
  p->st.nops = p->nops; p->st.nreduce = p->nred; p->st.arena_doubles = p->arena_n;
  for (int i = 0; i < h; i++) { free(nbr[i]); free(clq[i]); }
  free(nbr); free(nnbr); free(clq); free(nclq); free(order); free(posof); free(parent);
  free(loc); free(hv); free(lcard); free(allq); free(obsidx);
  return p;
fail2:
  free(obsidx);
  jsg_plan_free(p);
  return NULL;
fail:
  free(obsidx);
  jsg_plan_free(p);
  return NULL;
}

/* ---------------- run ---------------- */
static void run_reduce(jsg_plan *p, reduce_t *r) {
  long base = 0;
  for (int i = 0; i < r->no; i++) base += (long)p->obsval[r->oidx[i]] * r->ostr[i];
  if (r->reg < 0) { r->cval = r->src[base]; return; }
  p->reg[r->reg].base = base;
}

/* jt_run primitive for one op: odometer over the op's assignments, product of
 * the inputs, sum into the output; then normalise.  When the linear-scale sum
 * underflows, the op is recomputed in log scale (log-sum-exp). */
static int run_op(jsg_plan *p, op_t *o) {
  int n = o->n, nin = o->nin;
  const double *in[nin ? nin : 1]; long idx[nin ? nin : 1];
  for (int k = 0; k < nin; k++) { const region_t *g = &p->reg[o->inreg[k]]; in[k] = g->src ? g->src + g->base : p->arena + g->off; idx[k] = 0; }
  double *out = p->arena + p->reg[o->outreg].off; long osz = p->reg[o->outreg].size;
  memset(out, 0, sizeof(double) * osz);
  int digit[MAXCV]; long oidx = 0;
  for (int j = 0; j < n; j++) digit[j] = 0;
  const long *ist = o->ist;
  for (;;) {
    double prod = 1.0;
    for (int k = 0; k < nin; k++) { prod *= in[k][idx[k]]; if (prod == 0.0) break; }
    out[oidx] += prod;
#ifdef JSG_COUNT
    jsg_count_iters++; if (prod == 0.0) jsg_count_zero++; if (o->iters >= 1024) jsg_count_bigiters++;
#endif
    int j = n - 1;
    for (; j >= 0; j--) {
      if (++digit[j] < o->card[j]) { oidx += o->ost[j]; for (int k = 0; k < nin; k++) idx[k] += ist[k * n + j]; break; }
      digit[j] = 0; oidx -= (long)(o->card[j] - 1) * o->ost[j];
      for (int k = 0; k < nin; k++) idx[k] -= (long)(o->card[j] - 1) * ist[k * n + j];
    }
    if (j < 0) break;
  }
  double s = 0.0; for (long i = 0; i < osz; i++) s += out[i];
  if (s > 1e-280 && !isinf(s)) {
    double inv = 1.0 / s;
    for (long i = 0; i < osz; i++) out[i] *= inv;
    o->norm = s; o->uselog = 0;
    return 0;
  }
  /* log scale: out[i] = log sum exp over assignments of sum_k log in_k */
  for (long i = 0; i < osz; i++) out[i] = -INFINITY;
  for (int j = 0; j < n; j++) digit[j] = 0;
  for (int k = 0; k < nin; k++) idx[k] = 0;
  oidx = 0;
  for (;;) {
    double lp = 0.0;
    for (int k = 0; k < nin; k++) { double v = in[k][idx[k]]; if (v == 0.0) { lp = -INFINITY; break; } lp += log(v); }
    if (lp > -INFINITY) {
      double a = out[oidx];
      if (a == -INFINITY) out[oidx] = lp;
      else if (a >= lp) out[oidx] = a + log1p(exp(lp - a));
      else out[oidx] = lp + log1p(exp(a - lp));
    }
    int j = n - 1;
    for (; j >= 0; j--) {
      if (++digit[j] < o->card[j]) { oidx += o->ost[j]; for (int k = 0; k < nin; k++) idx[k] += ist[k * n + j]; break; }
      digit[j] = 0; oidx -= (long)(o->card[j] - 1) * o->ost[j];
      for (int k = 0; k < nin; k++) idx[k] -= (long)(o->card[j] - 1) * ist[k * n + j];
    }
    if (j < 0) break;
  }
  double mx = -INFINITY; for (long i = 0; i < osz; i++) if (out[i] > mx) mx = out[i];
  o->uselog = 1;
  if (mx == -INFINITY) { o->lognorm = -INFINITY; memset(out, 0, sizeof(double) * osz); return 1; }
  s = 0.0; for (long i = 0; i < osz; i++) { out[i] = exp(out[i] - mx); s += out[i]; }
  for (long i = 0; i < osz; i++) out[i] /= s;
  o->lognorm = mx + log(s);
  return 0;
}

static double total_logz(const jsg_plan *p) {
  double lz = 0.0, mant = 1.0; long ex = 0;
  for (int j = 0; j < p->nconst; j++) lz += log(p->red[p->constred[j]].cval);
  for (int i = 0; i < p->nops; i++) {
    const op_t *o = &p->ops[i];
    if (o->kind != 0) continue;
    if (o->uselog) { lz += o->lognorm; continue; }
    int e; mant = frexp(mant * o->norm, &e); ex += e;
  }
  return lz + log(mant) + (double)ex * 0.69314718055994530942;
}

static void mark_red(jsg_plan *p, int r) { if (!p->red[r].dirty) { p->red[r].dirty = 1; p->dlist[p->ndl++] = r; } }
static void heap_push(jsg_plan *p, int op) {
  if (p->opmark[op]) return;
  p->opmark[op] = 1;
  int i = p->nheap++; p->heap[i] = op;
  while (i > 0) { int q = (i - 1) / 2; if (p->heap[q] <= p->heap[i]) break; int t = p->heap[q]; p->heap[q] = p->heap[i]; p->heap[i] = t; i = q; }
}
static int heap_pop(jsg_plan *p) {
  int top = p->heap[0]; p->heap[0] = p->heap[--p->nheap];
  int i = 0;
  for (;;) { int l = 2 * i + 1, r = l + 1, m = i;
    if (l < p->nheap && p->heap[l] < p->heap[m]) m = l;
    if (r < p->nheap && p->heap[r] < p->heap[m]) m = r;
    if (m == i) break;
    int t = p->heap[m]; p->heap[m] = p->heap[i]; p->heap[i] = t; i = m; }
  p->opmark[top] = 0;
  return top;
}

/* re-run dirty reductions and the ops that read them; returns op index+1 on
 * impossible evidence, else 0 */
static void exec_red(jsg_plan *p, reduce_t *e) {
  run_reduce(p, e); e->dirty = 0;
  if (e->reg < 0) { int z = !(e->cval > 0.0); if (z != e->zero) { p->nzero += z ? 1 : -1; e->zero = z; } }
}
static void exec_op(jsg_plan *p, int i) {
  op_t *o = &p->ops[i]; int f = run_op(p, o);
  if (f != o->failed) { p->nfailed += f ? 1 : -1; o->failed = f; }
}

static int run_dirty_internal(jsg_plan *p, int all, int *ndirty) {
  int nd = 0;
  if (all) {
    for (int r = 0; r < p->nred; r++) exec_red(p, &p->red[r]);
    p->ndl = 0;
    for (int i = 0; i < p->nops; i++) { nd++; exec_op(p, i); }
  } else {
    /* dirty reductions -> consumers; ops pop in index order (program order is topological) */
    for (int j = 0; j < p->ndl; j++) {
      reduce_t *e = &p->red[p->dlist[j]];
      exec_red(p, e);
      if (e->reg >= 0) for (int c = p->cons_off[e->reg]; c < p->cons_off[e->reg + 1]; c++) heap_push(p, p->cons[c]);
    }
    p->ndl = 0;
    while (p->nheap) {
      int i = heap_pop(p);
      nd++; exec_op(p, i);
      for (int c = p->cons_off[p->ops[i].outreg]; c < p->cons_off[p->ops[i].outreg + 1]; c++) heap_push(p, p->cons[c]);
    }
  }
  if (ndirty) *ndirty = nd;
  if (p->nzero) return 1;
  if (p->nfailed) { for (int i = 0; i < p->nops; i++) if (p->ops[i].failed) return i + 1; }
  return 0;
}

static int readout(jsg_plan *p, int rc, double *marg, double *pairp, double *logz) {
  if (logz) *logz = rc ? -INFINITY : total_logz(p);
  if (rc) return rc;
  if (marg) { int k = 0; for (int i = 0; i < p->nq; i++) { region_t *g = &p->reg[p->qreg[i]]; memcpy(marg + k, p->arena + g->off, sizeof(double) * g->size); k += g->size; } }
  for (int i = 0; i < p->npairs; i++) {
    int a = p->pairs[4*i], va = p->pairs[4*i+1], b = p->pairs[4*i+2], vb = p->pairs[4*i+3];
    double pa = p->arena[p->reg[p->qreg[p->qindex[a]]].off + va];
    double res = 0.0;
    if (pa > 0.0) {
      reduce_t *c = &p->red[p->clampred[i]];
      for (int j = 0; j < p->card[a]; j++) c->src[j] = (j == va) ? 1.0 : 0.0;
      mark_red(p, p->clampred[i]);
      if (run_dirty_internal(p, 0, NULL) == 0) res = pa * p->arena[p->reg[p->qreg[p->qindex[b]]].off + vb];
      for (int j = 0; j < p->card[a]; j++) c->src[j] = 1.0;
      mark_red(p, p->clampred[i]);
      run_dirty_internal(p, 0, NULL);
    }
    if (pairp) pairp[i] = res;
  }
  return 0;
}

int jsg_run(jsg_plan *p, const int *obsvals, double *marg, double *pairp, double *logz) {
  for (int i = 0; i < p->nobs; i++) {
    if (obsvals[i] < 0 || obsvals[i] >= p->card[p->obsvar[i]]) { snprintf(g_err, sizeof g_err, "bad observed value"); return -1; }
    p->obsval[i] = obsvals[i];
  }
  int rc = run_dirty_internal(p, 1, NULL);
  p->ran = 1;
  return readout(p, rc, marg, pairp, logz);
}

int jsg_set_obs(jsg_plan *p, int obs_index, int value) {
  if (obs_index < 0 || obs_index >= p->nobs) return -1;
  if (value < 0 || value >= p->card[p->obsvar[obs_index]]) return -1;
  if (p->obsval[obs_index] == value) return 0;
  p->obsval[obs_index] = value;
  for (int j = p->obsred_off[obs_index]; j < p->obsred_off[obs_index + 1]; j++) mark_red(p, p->obsred[j]);
  return 0;
}

int jsg_set_factor(jsg_plan *p, int factor_id, const double *table) {
  if (factor_id < 0 || factor_id >= p->nf) return -1;
  reduce_t *e = &p->red[p->fid2red[factor_id]];
  for (long i = 0; i < e->srcsize; i++) if (!(table[i] >= 0.0) || isinf(table[i])) return -1;
  memcpy(e->src, table, sizeof(double) * e->srcsize); mark_red(p, p->fid2red[factor_id]);
  return 0;
}

int jsg_factor_slot(const jsg_plan *p, int factor_id, long *off, long *size) {
  if (!p || factor_id < 0 || factor_id >= p->nf || !p->fid2red) return -1;
  int r = p->fid2red[factor_id]; if (r < 0 || r >= p->nred) return -1;
  const reduce_t *e = &p->red[r];
  if (e->reg < 0) { if (off) *off = -1; if (size) *size = 0; return 2; }
  if (off) *off = p->reg[e->reg].off;
  if (size) *size = p->reg[e->reg].size;
  return p->reg[e->reg].off < 0 ? 3 : 1;   /* 3: a view, read in place from the plan-owned table */
}
int jsg_obs_slot(const jsg_plan *p, int obs_index) {
  if (!p || obs_index < 0 || obs_index >= p->nobs) return -1;
  return p->obsred_off[obs_index + 1] - p->obsred_off[obs_index];
}

int jsg_run_dirty(jsg_plan *p, double *marg, double *pairp, double *logz, int *ndirty) {
  if (!p->ran) { int rc = run_dirty_internal(p, 1, ndirty); p->ran = 1; return readout(p, rc, marg, pairp, logz); }
  int rc = run_dirty_internal(p, 0, ndirty);
  return readout(p, rc, marg, pairp, logz);
}

void jsg_plan_stats(const jsg_plan *p, jsg_stats *st) { *st = p->st; }

void jsg_plan_free(jsg_plan *p) {
  if (!p) return;
  for (int r = 0; r < p->nred; r++) { reduce_t *e = &p->red[r]; free(e->src); free(e->ucard); free(e->ustr); free(e->oidx); free(e->ostr); }
  for (int i = 0; i < p->nops; i++) { op_t *o = &p->ops[i]; free(o->card); free(o->ost); free(o->inreg); free(o->ist); }
  for (int i = 0; i < p->nreg; i++) { free(p->reg[i].scope); free(p->reg[i].str); }
  free(p->red); free(p->ops); free(p->reg); free(p->regdirty); free(p->arena);
  free(p->card); free(p->obsvar); free(p->obsval); free(p->fid2red); free(p->qvar); free(p->qreg);
  free(p->pairs); free(p->clampred); free(p->qindex);
  free(p->cons_off); free(p->cons); free(p->obsred_off); free(p->obsred); free(p->dlist); free(p->constred); free(p->heap); free(p->opmark); free(p);
}
