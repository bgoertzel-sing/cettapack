/* jb_vertex: unknown branches by vertex enumeration (see jb.h). */
#include "jb.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

#define U 1.1102230246251565e-16 /* unit roundoff 2^-53 */

int jb_vertex(int K, const double *plo, const double *phi, const double *qlo, const double *qhi,
              int W, const double *c, const uint8_t *code, const uint8_t *emask,
              int nq, const uint8_t *qmask, jb_vertex_result *out) {
  if (K < 0 || K > JB_MAX_K || W <= 0 || nq <= 0) return JB_BAD_INPUT;
  double f[JB_MAX_K][3][2]; /* f[k][code][end] */
  for (int k = 0; k < K; k++) {
    if (!(plo[k] >= 0 && plo[k] <= phi[k] && phi[k] <= 1)) return JB_BAD_INPUT;
    f[k][0][0] = f[k][0][1] = 1.0;
    f[k][1][0] = plo[k];
    f[k][1][1] = phi[k];
    f[k][2][0] = qlo ? qlo[k] : 1.0 - plo[k];
    f[k][2][1] = qhi ? qhi[k] : 1.0 - phi[k];
  }
  int V = 1 << K;
  double *buf = malloc(sizeof(double) * (size_t)V * (nq + 2));
  if (!buf) return JB_BAD_INPUT;
  double *D = buf + V, *N = buf + 2 * (size_t)V;
  memset(D, 0, sizeof(double) * (size_t)V * (nq + 1));
  int nE = 0;
  for (int w = 0; w < W; w++) {
    if (!emask[w] || c[w] == 0) continue;
    if (c[w] < 0) { free(buf); return JB_BAD_INPUT; }
    nE++;
    /* Kronecker product of the per-axis pairs, built by doubling */
    const uint8_t *cw = code + (size_t)w * K;
    buf[0] = c[w];
    int size = 1;
    for (int k = 0; k < K; k++) {
      int cd = cw[k];
      if (cd > 2) { free(buf); return JB_BAD_INPUT; }
      double a = f[k][cd][0], b = f[k][cd][1];
      for (int v = 0; v < size; v++) { buf[v + size] = buf[v] * b; buf[v] *= a; }
      size <<= 1;
    }
    for (int v = 0; v < V; v++) D[v] += buf[v];
    for (int q = 0; q < nq; q++)
      if (qmask[(size_t)q * W + w]) {
        double *Nq = N + (size_t)q * V;
        for (int v = 0; v < V; v++) Nq[v] += buf[v];
      }
  }
  double dmin = INFINITY;
  for (int v = 0; v < V; v++) if (D[v] < dmin) dmin = D[v];
  /* Rounding: each term is c_w times K factors, each input possibly off by one
   * rounding (2K+1 roundings in all); a sum of n nonnegative terms adds n-1.
   * N and D are each within (2K+nE+1)u relative; the ratio within twice that
   * plus one division. Pad by 4x that bound. */
  double rel = 4.0 * (2.0 * (2 * K + nE + 1) + 1) * U;
  /* Vertices with D = 0 are skipped: along any edge from a point with D > 0
   * to such a vertex, D and N (0 <= N <= D, both linear on the edge) vanish
   * there together, so the ratio is constant on the edge and the other end
   * does as well. Only if D = 0 at every vertex is the evidence impossible
   * (D is multilinear and nonnegative, so then D = 0 on the whole box). */
  int status = JB_EVIDENCE_ZERO;
  for (int v = 0; v < V; v++) if (D[v] > 0) { status = JB_OK; break; }
  for (int q = 0; q < nq; q++) {
    jb_vertex_result *r = &out[q];
    r->status = status;
    r->dmin = dmin;
    double lo = INFINITY, hi = -INFINITY;
    int alo = -1, ahi = -1;
    const double *Nq = N + (size_t)q * V;
    for (int v = 0; v < V; v++) {
      if (!(D[v] > 0)) continue;
      double x = Nq[v] / D[v];
      if (x < lo) { lo = x; alo = v; }
      if (x > hi) { hi = x; ahi = v; }
    }
    r->raw_lo = lo; r->raw_hi = hi; r->arg_lo = alo; r->arg_hi = ahi;
    if (alo < 0) { r->lo = 0; r->hi = 1; continue; }
    double l = nextafter(lo * (1 - rel), -INFINITY), h = nextafter(hi * (1 + rel), INFINITY);
    r->lo = l < 0 ? 0 : l;
    r->hi = h > 1 ? 1 : h;
  }
  free(buf);
  return status;
}
