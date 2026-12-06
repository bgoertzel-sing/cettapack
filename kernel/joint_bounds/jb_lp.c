/* jb_lp: unknown dependence by a Charnes-Cooper LP and a dense simplex (see jb.h). */
#include "jb.h"
#include <math.h>
#include <string.h>

#define PIV_TOL 1e-11  /* smallest pivot / entering reduced cost */
#define FEAS_TOL 1e-9  /* phase I optimum above this: infeasible */
#define MAX_ITER 20000
#define STRIDE_MAX (JB_MAX_WORLDS_LP + 2 * JB_MAX_CONS + JB_MAX_ROWS + 1)

typedef struct {
  int m, rhs, stride;
  double T[(JB_MAX_ROWS + 1) * STRIDE_MAX];
  int basis[JB_MAX_ROWS];
  int pivots;
} tab;

#define AT(t, i, j) ((t)->T[(size_t)(i) * (t)->stride + (j)])

static void pivot(tab *t, int r, int j) {
  int m = t->m, n = t->rhs + 1;
  double *pr = &AT(t, r, 0), p = pr[j];
  for (int k = 0; k < n; k++) pr[k] /= p;
  pr[j] = 1.0;
  for (int i = 0; i <= m; i++) {
    if (i == r) continue;
    double *row = &AT(t, i, 0), f = row[j];
    if (f == 0) continue;
    for (int k = 0; k < n; k++) row[k] -= f * pr[k];
    row[j] = 0.0;
    if (i < m && row[t->rhs] < 0 && row[t->rhs] > -1e-13) row[t->rhs] = 0.0;
  }
  t->basis[r] = j;
  t->pivots++;
}

/* Minimise the objective row over columns [0, ncol). Dantzig pricing, Bland
 * after a run of degenerate pivots (termination). */
static int simplex(tab *t, int ncol) {
  int m = t->m, rhs = t->rhs, degenerate = 0;
  for (int it = 0; it < MAX_ITER; it++) {
    const double *d = &AT(t, m, 0);
    int bland = degenerate > 50, j = -1;
    double best = -PIV_TOL;
    for (int k = 0; k < ncol; k++)
      if (d[k] < best) { j = k; if (bland) break; best = d[k]; }
    if (j < 0) return JB_OK;
    int r = -1;
    double rat = INFINITY;
    for (int i = 0; i < m; i++) {
      if (t->basis[i] < 0) continue;
      double a = AT(t, i, j);
      if (a <= PIV_TOL) continue;
      double x = AT(t, i, rhs) / a;
      if (x < rat - 1e-12 || (x <= rat + 1e-12 && r >= 0 && t->basis[i] < t->basis[r])) { rat = x; r = i; }
    }
    if (r < 0) return JB_BAD_INPUT; /* unbounded: impossible here, the objective lies in [0, 1] */
    degenerate = AT(t, r, rhs) == 0 ? degenerate + 1 : 0;
    pivot(t, r, j);
  }
  return JB_ITER_LIMIT;
}

static void set_objective(tab *t, int ncol, const double *c) {
  int m = t->m, rhs = t->rhs;
  double *d = &AT(t, m, 0);
  memset(d, 0, sizeof(double) * (size_t)(rhs + 1));
  for (int k = 0; k < ncol; k++) d[k] = c[k];
  for (int i = 0; i < m; i++) {
    int b = t->basis[i];
    if (b < 0 || c[b] == 0) continue;
    const double *row = &AT(t, i, 0);
    for (int k = 0; k <= rhs; k++) d[k] -= c[b] * row[k];
  }
}

static double value(const tab *t, const double *c) {
  double z = 0;
  for (int i = 0; i < t->m; i++)
    if (t->basis[i] >= 0) z += c[t->basis[i]] * AT(t, i, t->rhs);
  return z;
}

int jb_lp(int W, int ncons, const jb_constraint *cons, uint64_t evidence,
          int nq, const uint64_t *query, jb_layout *L, jb_lp_result *out) {
  static __thread tab t;
  if (W < 1 || W > JB_MAX_WORLDS_LP || ncons < 0 || ncons > JB_MAX_CONS || nq < 1) return JB_BAD_INPUT;
  uint64_t all = W == 64 ? ~0ULL : ((1ULL << W) - 1);
  /* layout */
  int m = 1, nslack = 0;
  L->row_con[0] = -1; L->row_kind[0] = 0;
  for (int i = 0; i < ncons; i++) {
    double lo = cons[i].lo, hi = cons[i].hi;
    if (!(lo >= 0 && lo <= hi && hi <= 1)) return JB_BAD_INPUT;
    if (lo == hi) { L->row_con[m] = i; L->row_kind[m++] = 1; continue; }
    if (lo > 0) { L->row_con[m] = i; L->row_kind[m++] = 2; nslack++; }
    if (hi < 1) { L->row_con[m] = i; L->row_kind[m++] = 3; nslack++; }
  }
  int ns = W + nslack;
  L->nrows = m; L->ncols = ns;
  t.m = m; t.rhs = ns + m; t.stride = ns + m + 1; t.pivots = 0;
  memset(t.T, 0, sizeof(double) * (size_t)(m + 1) * t.stride);
  int s = W;
  for (int r = 0; r < m; r++) {
    double *row = &AT(&t, r, 0);
    if (L->row_kind[r] == 0) {
      for (int w = 0; w < W; w++) row[w] = (evidence >> w) & 1;
      row[t.rhs] = 1.0;
    } else {
      const jb_constraint *k = &cons[L->row_con[r]];
      uint64_t C = k->cond & all, E = k->event & C;
      int kind = L->row_kind[r];
      double lo = k->lo, hi = k->hi;
      for (int w = 0; w < W; w++) {
        double e = (E >> w) & 1, cw = (C >> w) & 1;
        row[w] = kind == 3 ? hi * cw - e : e - lo * cw;
      }
      if (kind != 1) row[s++] = -1.0;
    }
    row[ns + r] = 1.0; /* artificial */
    t.basis[r] = ns + r;
  }
  /* phase I */
  double *d = &AT(&t, m, 0);
  for (int r = 0; r < m; r++) {
    const double *row = &AT(&t, r, 0);
    for (int k = 0; k < ns; k++) d[k] -= row[k];
    d[t.rhs] -= row[t.rhs];
  }
  int st = simplex(&t, ns + m);
  int status = st;
  if (st == JB_OK && -AT(&t, m, t.rhs) > FEAS_TOL) status = JB_INFEASIBLE;
  if (status == JB_OK) {
    for (int r = 0; r < m; r++) {
      if (t.basis[r] < ns) continue;
      int j = -1;
      double best = 1e-9;
      for (int k = 0; k < ns; k++) if (fabs(AT(&t, r, k)) > best) { best = fabs(AT(&t, r, k)); j = k; }
      if (j >= 0) pivot(&t, r, j);
      else { t.basis[r] = -1; memset(&AT(&t, r, 0), 0, sizeof(double) * (size_t)t.stride); }
    }
  }
  double c[STRIDE_MAX];
  for (int q = 0; q < nq; q++) {
    jb_lp_result *o = &out[q];
    o->status = status; o->lo = 0; o->hi = 1; o->pivots = 0;
    if (status != JB_OK) continue;
    int p0 = t.pivots;
    uint64_t qe = query[q] & evidence;
    for (int k = 0; k < ns; k++) c[k] = k < W ? (double)((qe >> k) & 1) : 0.0;
    set_objective(&t, ns, c);
    int s1 = simplex(&t, ns);
    o->lo = value(&t, c);
    memcpy(o->basis_lo, t.basis, sizeof(int) * (size_t)m);
    for (int k = 0; k < ns; k++) c[k] = -c[k];
    set_objective(&t, ns, c);
    int s2 = simplex(&t, ns);
    o->hi = -value(&t, c);
    memcpy(o->basis_hi, t.basis, sizeof(int) * (size_t)m);
    o->pivots = t.pivots - p0;
    if (s1 != JB_OK) o->status = s1; else if (s2 != JB_OK) o->status = s2;
    if (o->lo < 0) o->lo = 0;
    if (o->hi > 1) o->hi = 1;
  }
  return status;
}
