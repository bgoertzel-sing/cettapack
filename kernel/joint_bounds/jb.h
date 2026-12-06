/* kernel/joint_bounds: the no-completion tier (joint-subgraph design S4).
 * Standalone: no includes from kernel/joint or the rest of cettapack.
 *
 * Two primitives, both returning [lo, hi] per query:
 *
 *  jb_vertex  unknown branches. Worlds w = 0..W-1 carry a weight
 *             c_w * prod_k f_k(w), with f_k one of 1, t_k, 1 - t_k (code
 *             0, 1, 2) and t_k a free branch in [plo_k, phi_k], K <= 10.
 *             The query is P(q | e) = N(t) / D(t). N and D are multilinear,
 *             so along any one t_k the ratio is linear-fractional, hence
 *             monotone where D > 0: the extremes over the box are at
 *             vertices (vertices with D = 0 are skipped; see jb_vertex.c). The 2^K vertex values are computed in nonnegative
 *             arithmetic (no cancellation), and the result is padded outward
 *             by a rigorous rounding-error bound.
 *
 *  jb_lp      unknown dependence. Worlds w = 0..W-1 (W <= 64, i.e. <= 6
 *             premises); constraints P(event | cond) in [lo, hi] over the
 *             world distribution p; query P(q | e). Charnes-Cooper: y = p/P(e)
 *             gives the LP  min/max sum_{q&e} y  s.t.  sum_e y = 1,
 *             sum_{ev&cond} y - lo sum_cond y >= 0, hi sum_cond y -
 *             sum_{ev&cond} y >= 0, y >= 0. Dense simplex in doubles, phase
 *             I once per (constraints, evidence), min and max per query warm
 *             started. The optimal bases are returned so that a caller can
 *             re-check them in exact arithmetic (recheck.py).
 */
#ifndef JB_H
#define JB_H
#include <stdint.h>

enum {
  JB_OK = 0,
  JB_INFEASIBLE = 1,      /* the constraints admit no distribution with P(e) > 0 */
  JB_EVIDENCE_ZERO = 2,   /* jb_vertex: D = P(e) = 0 at every vertex, so everywhere */
  JB_BAD_INPUT = 3,
  JB_ITER_LIMIT = 4
};

#define JB_MAX_K 10
#define JB_MAX_WORLDS_LP 64
#define JB_MAX_CONS 31
#define JB_MAX_ROWS (1 + 2 * JB_MAX_CONS)

typedef struct {
  uint64_t event, cond;  /* world masks; cond = all worlds for a marginal */
  double lo, hi;         /* P(event | cond) in [lo, hi] */
} jb_constraint;

/* Row layout (the re-check rebuilds it from this): row 0 is the evidence row
 * sum_e y = 1. Then for each constraint in order: one equality row if
 * lo == hi; otherwise a lower row if lo > 0 and an upper row if hi < 1, each
 * with its own surplus column (y columns first, surplus columns after, in
 * row order). row_con[r] = constraint index (-1 for row 0), row_kind[r] =
 * 0 evidence, 1 equality, 2 lower, 3 upper. */
typedef struct {
  int nrows, ncols;
  int row_con[JB_MAX_ROWS], row_kind[JB_MAX_ROWS];
} jb_layout;

typedef struct {
  int status;
  double lo, hi;                                   /* float optima */
  int basis_lo[JB_MAX_ROWS], basis_hi[JB_MAX_ROWS]; /* basic column per row, -1 = redundant row */
  int pivots;
} jb_lp_result;

int jb_lp(int nworlds, int ncons, const jb_constraint *cons, uint64_t evidence,
          int nq, const uint64_t *query, jb_layout *layout, jb_lp_result *out);

/* Exact re-check in C. The same constraints with rational bounds
 * lo = lo_num / lo_den, hi = hi_num / hi_den; layout and basis from jb_lp;
 * sense +1 checks the lower end (basis_lo), -1 the upper end (basis_hi).
 * On JB_CERT_OK *value is the exact optimum rounded outward (down for the
 * lower end, up for the upper end; within 3 ulps). Otherwise the caller
 * must fall back to an exact solver (recheck.py). */
enum { JB_CERT_OK = 0, JB_CERT_REJECT = 1, JB_CERT_OVERFLOW = 2, JB_CERT_LAYOUT = 3 };
typedef struct {
  uint64_t event, cond;
  int64_t lo_num, lo_den, hi_num, hi_den;
} jb_rcons;
int jb_lp_certify(int nworlds, int ncons, const jb_rcons *cons, uint64_t evidence, uint64_t query,
                  const jb_layout *layout, const int *basis, int sense, double *value);

typedef struct {
  int status;
  double lo, hi;        /* padded outward; sound for the given inputs */
  double raw_lo, raw_hi;/* unpadded float vertex extremes */
  int arg_lo, arg_hi;   /* vertex index: bit k set = t_k at phi_k */
  double dmin;          /* min over vertices of D = P(e); 0: some vertex was skipped */
} jb_vertex_result;

/* plo/phi: branch intervals; qlo/qhi: their complements 1 - plo, 1 - phi, or
 * NULL to compute them here (pass them when the caller has them exactly).
 * code: W x K bytes, row-major. qmask: nq x W bytes; emask: W bytes. */
int jb_vertex(int K, const double *plo, const double *phi, const double *qlo, const double *qhi,
              int W, const double *c, const uint8_t *code, const uint8_t *emask,
              int nq, const uint8_t *qmask, jb_vertex_result *out);

#endif
