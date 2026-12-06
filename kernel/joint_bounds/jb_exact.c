/* jb_lp_certify: exact re-check of a jb_lp basis in C (see jb.h).
 * Rows are scaled to integers (a positive row scale changes neither x_B nor
 * the reduced costs); x_B = B^-1 b and the duals come from fraction-free
 * Gauss-Jordan (Bareiss) in __int128 with overflow checks. Any overflow,
 * inexact division or layout mismatch returns JB_CERT_OVERFLOW / _LAYOUT and
 * the caller falls back to an exact solver; a basis that is not primal and
 * dual feasible returns JB_CERT_REJECT. */
#include "jb.h"
#include <math.h>
#include <string.h>

typedef __int128 i128;
#define N_MAX JB_MAX_ROWS
#define C_MAX (JB_MAX_WORLDS_LP + 2 * JB_MAX_CONS)

static int mul(i128 a, i128 b, i128 *r) { return __builtin_mul_overflow(a, b, r); }
static int add(i128 a, i128 b, i128 *r) { return __builtin_add_overflow(a, b, r); }
static int sub(i128 a, i128 b, i128 *r) { return __builtin_sub_overflow(a, b, r); }

/* Fraction-free Gauss-Jordan on n x (n+1) matrix M (row stride N_MAX+1).
 * On success M[i][n] = det * x_i (after row swaps; x in original column
 * order) and *det = det (sign normalised to > 0). Returns 0, 1 singular, 2 overflow. */
static int bareiss(i128 M[][N_MAX + 1], int n, i128 *det) {
  i128 prev = 1;
  for (int k = 0; k < n; k++) {
    int p = k;
    while (p < n && M[p][k] == 0) p++;
    if (p == n) return 1;
    if (p != k) {
      for (int j = 0; j <= n; j++) { i128 t = M[p][j]; M[p][j] = M[k][j]; M[k][j] = t; }
    }
    for (int i = 0; i < n; i++) {
      if (i == k) continue;
      for (int j = 0; j <= n; j++) {
        if (j == k) continue;
        i128 a, b, c;
        if (mul(M[k][k], M[i][j], &a) || mul(M[i][k], M[k][j], &b) || sub(a, b, &c)) return 2;
        if (c % prev != 0) return 2; /* should not happen: treat as unverifiable */
        M[i][j] = c / prev;
      }
    }
    for (int i = 0; i < n; i++) if (i != k) M[i][k] = 0;
    /* rows pivoted earlier: their diagonal was prev and M[k][i] = 0, so the
     * update made it M[k][k]; every diagonal stays the current leading minor */
    prev = M[k][k];
  }
  *det = prev;
  /* diagonal entries all equal det; x_i = M[i][n] / M[i][i] */
  for (int i = 0; i < n; i++) if (M[i][i] != prev) return 2;
  if (prev < 0) for (int i = 0; i < n; i++) { M[i][n] = -M[i][n]; M[i][i] = -M[i][i]; }
  if (prev < 0) *det = -prev;
  return 0;
}

static double out_round(i128 num, i128 den, int dir) {
  double x = (double)num / (double)den; /* within 3u of num/den */
  for (int i = 0; i < 3; i++) x = nextafter(x, dir < 0 ? -INFINITY : INFINITY);
  return x;
}

int jb_lp_certify(int W, int ncons, const jb_rcons *cons, uint64_t evidence, uint64_t query,
                  const jb_layout *L, const int *basis, int sense, double *value) {
  int m = L->nrows, ns = L->ncols;
  if (m > N_MAX || ns > C_MAX || W > JB_MAX_WORLDS_LP) return JB_CERT_LAYOUT;
  /* layout must fit the exact data */
  int need[JB_MAX_CONS], have[JB_MAX_CONS];
  for (int i = 0; i < ncons; i++) {
    const jb_rcons *k = &cons[i];
    if (k->lo_den <= 0 || k->hi_den <= 0) return JB_CERT_LAYOUT;
    i128 a = (i128)k->lo_num * k->hi_den, b = (i128)k->hi_num * k->lo_den;
    need[i] = a == b ? 2 : (k->lo_num > 0 ? 4 : 0) | (k->hi_num < k->hi_den ? 8 : 0);
    have[i] = 0;
  }
  static __thread i128 A[N_MAX][C_MAX], bvec[N_MAX];
  uint64_t all = W == 64 ? ~0ULL : ((1ULL << W) - 1);
  int s = W;
  for (int r = 0; r < m; r++) {
    memset(A[r], 0, sizeof(i128) * ns);
    int kind = L->row_kind[r];
    if (kind == 0) {
      for (int w = 0; w < W; w++) A[r][w] = (evidence >> w) & 1;
      bvec[r] = 1;
      continue;
    }
    int ci = L->row_con[r];
    if (ci < 0 || ci >= ncons) return JB_CERT_LAYOUT;
    have[ci] |= 1 << kind;
    const jb_rcons *k = &cons[ci];
    uint64_t C = k->cond & all, E = k->event & C;
    for (int w = 0; w < W; w++) {
      i128 e = (E >> w) & 1, c = (C >> w) & 1;
      A[r][w] = kind == 3 ? (i128)k->hi_num * c - (i128)k->hi_den * e : (i128)k->lo_den * e - (i128)k->lo_num * c;
    }
    if (kind != 1) { if (s >= ns) return JB_CERT_LAYOUT; A[r][s++] = kind == 3 ? -(i128)k->hi_den : -(i128)k->lo_den; }
    bvec[r] = 0;
  }
  if (s != ns) return JB_CERT_LAYOUT;
  for (int i = 0; i < ncons; i++) if (need[i] != have[i]) return JB_CERT_LAYOUT;
  /* basis */
  int kept[N_MAX], cols[N_MAX], k = 0;
  char used[C_MAX];
  memset(used, 0, sizeof used);
  for (int r = 0; r < m; r++) {
    if (basis[r] < 0) continue;
    if (basis[r] >= ns || used[basis[r]]) return JB_CERT_REJECT;
    used[basis[r]] = 1;
    kept[k] = r; cols[k++] = basis[r];
  }
  uint64_t qe = query & evidence;
  i128 c[C_MAX];
  for (int j = 0; j < ns; j++) c[j] = j < W ? sense * (i128)((qe >> j) & 1) : 0;
  static __thread i128 M[N_MAX][N_MAX + 1];
  i128 det, det2;
  for (int i = 0; i < k; i++) { for (int j = 0; j < k; j++) M[i][j] = A[kept[i]][cols[j]]; M[i][k] = bvec[kept[i]]; }
  int rc = bareiss(M, k, &det);
  if (rc == 1) return JB_CERT_REJECT;
  if (rc) return JB_CERT_OVERFLOW;
  i128 x[N_MAX]; /* det * x_B, column order = cols order */
  for (int i = 0; i < k; i++) { x[i] = M[i][k]; if (x[i] < 0) return JB_CERT_REJECT; }
  /* redundant rows: sum_j A[r][cols j] x_j == b_r det */
  for (int r = 0; r < m; r++) {
    if (basis[r] >= 0) continue;
    i128 acc = 0, t, rhs;
    for (int j = 0; j < k; j++) { if (mul(A[r][cols[j]], x[j], &t) || add(acc, t, &acc)) return JB_CERT_OVERFLOW; }
    if (mul(bvec[r], det, &rhs)) return JB_CERT_OVERFLOW;
    if (acc != rhs) return JB_CERT_REJECT;
  }
  /* duals: B^T u = c_B */
  for (int i = 0; i < k; i++) { for (int j = 0; j < k; j++) M[i][j] = A[kept[j]][cols[i]]; M[i][k] = c[cols[i]]; }
  rc = bareiss(M, k, &det2);
  if (rc) return rc == 1 ? JB_CERT_REJECT : JB_CERT_OVERFLOW;
  for (int j = 0; j < ns; j++) { /* det2 * reduced cost >= 0 */
    i128 acc, t;
    if (mul(c[j], det2, &acc)) return JB_CERT_OVERFLOW;
    for (int i = 0; i < k; i++) {
      if (A[kept[i]][j] == 0) continue;
      if (mul(M[i][k], A[kept[i]][j], &t) || sub(acc, t, &acc)) return JB_CERT_OVERFLOW;
    }
    if (acc < 0) return JB_CERT_REJECT;
  }
  i128 num = 0, t;
  for (int i = 0; i < k; i++) { if (mul(c[cols[i]], x[i], &t) || add(num, t, &num)) return JB_CERT_OVERFLOW; }
  /* value of min (sense c).y = num/det; the query end is sense * that */
  if (sense > 0) *value = out_round(num, det, -1);
  else *value = out_round(-num, det, +1);
  if (*value < 0) *value = 0;
  if (*value > 1) *value = 1;
  return JB_CERT_OK;
}
