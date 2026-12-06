/* Per-query timing of jb_lp / jb_vertex (thread CPU time, median of 7
 * batches). Input: text cases from bench_dump.py. Output: one line per case
 * (index kind microseconds), then medians and maxima per kind. */
#define _GNU_SOURCE
#include "jb.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static double now(void) {
  struct timespec t;
  clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t);
  return t.tv_sec + 1e-9 * t.tv_nsec;
}
static int cmpd(const void *a, const void *b) {
  double x = *(const double *)a, y = *(const double *)b;
  return x < y ? -1 : x > y;
}
static double median(double *v, int n) { qsort(v, n, sizeof *v, cmpd); return n % 2 ? v[n / 2] : 0.5 * (v[n / 2 - 1] + v[n / 2]); }

#define MAXC 4096
static double tl[MAXC], tv[MAXC], tg[MAXC];
static int nl, nv, ng;

int main(int argc, char **argv) {
  FILE *f = fopen(argc > 1 ? argv[1] : "-", "r");
  if (!f) return 2;
  char kind;
  int idx = 0;
  volatile double sink = 0;
  while (fscanf(f, " %c", &kind) == 1) {
    double batch[7];
    if (kind == 'L') {
      int W, nc, nq;
      unsigned long long ev;
      jb_constraint cs[JB_MAX_CONS];
      jb_rcons rc[JB_MAX_CONS];
      uint64_t qs[8];
      if (fscanf(f, "%d %d %llx %d", &W, &nc, &ev, &nq) != 4) return 3;
      for (int q = 0; q < nq; q++) { unsigned long long x; if (fscanf(f, "%llx", &x) != 1) return 3; qs[q] = x; }
      for (int i = 0; i < nc; i++) {
        unsigned long long e, c;
        long long a, b, x, y;
        if (fscanf(f, "%llx %llx %lf %lf %lld %lld %lld %lld", &e, &c, &cs[i].lo, &cs[i].hi, &a, &b, &x, &y) != 8) return 3;
        cs[i].event = e; cs[i].cond = c;
        rc[i] = (jb_rcons){e, c, a, b, x, y};
      }
      jb_layout L;
      jb_lp_result R[8];
      int reps = 1;
      for (;;) { double t = now(); for (int r = 0; r < reps; r++) { jb_lp(W, nc, cs, ev, nq, qs, &L, R); sink += R[0].lo; } if (now() - t > 2e-4 || reps > 1 << 20) break; reps *= 2; }
      for (int b = 0; b < 7; b++) { double t = now(); for (int r = 0; r < reps; r++) { jb_lp(W, nc, cs, ev, nq, qs, &L, R); sink += R[0].lo; } batch[b] = (now() - t) / reps / nq; }
      double m = median(batch, 7) * 1e6;
      tl[nl++] = m;
      /* the guaranteed path: solve + exact C re-check of both ends */
      int ok = R[0].status == JB_OK;
      double v;
      int cert = 0;
      if (ok) {
        for (int b = 0; b < 7; b++) {
          double t = now();
          for (int r = 0; r < reps; r++) {
            jb_lp(W, nc, cs, ev, nq, qs, &L, R);
            for (int q = 0; q < nq; q++) {
              cert |= jb_lp_certify(W, nc, rc, ev, qs[q], &L, R[q].basis_lo, 1, &v);
              cert |= jb_lp_certify(W, nc, rc, ev, qs[q], &L, R[q].basis_hi, -1, &v);
              sink += v;
            }
          }
          batch[b] = (now() - t) / reps / nq;
        }
        tg[ng++] = median(batch, 7) * 1e6;
      }
      printf("%d L %.3f %s %.3f\n", idx++, m, ok ? (cert ? "cert-declined" : "certified") : "infeasible", ok ? tg[ng - 1] : 0.0);
    } else if (kind == 'V') {
      int K, W, nq;
      if (fscanf(f, "%d %d %d", &K, &W, &nq) != 3) return 3;
      double plo[JB_MAX_K], phi[JB_MAX_K], qlo[JB_MAX_K], qhi[JB_MAX_K];
      for (int k = 0; k < K; k++) if (fscanf(f, "%lf %lf %lf %lf", &plo[k], &phi[k], &qlo[k], &qhi[k]) != 4) return 3;
      double *c = malloc(sizeof(double) * W);
      uint8_t *code = malloc((size_t)W * K + 1), *em = malloc(W), *qm = malloc((size_t)W * nq);
      for (int w = 0; w < W; w++) if (fscanf(f, "%lf", &c[w]) != 1) return 3;
      char *s = malloc((size_t)W * (K > 1 ? K : 1) + 2);
      if (K) { if (fscanf(f, "%s", s) != 1) return 3; for (int i = 0; i < W * K; i++) code[i] = s[i] - '0'; }
      if (fscanf(f, "%s", s) != 1) return 3;
      for (int w = 0; w < W; w++) em[w] = s[w] - '0';
      for (int q = 0; q < nq; q++) { if (fscanf(f, "%s", s) != 1) return 3; for (int w = 0; w < W; w++) qm[q * W + w] = s[w] - '0'; }
      jb_vertex_result R[8];
      int reps = 1;
      for (;;) { double t = now(); for (int r = 0; r < reps; r++) { jb_vertex(K, plo, phi, qlo, qhi, W, c, code, em, nq, qm, R); sink += R[0].lo; } if (now() - t > 2e-4 || reps > 1 << 20) break; reps *= 2; }
      for (int b = 0; b < 7; b++) { double t = now(); for (int r = 0; r < reps; r++) { jb_vertex(K, plo, phi, qlo, qhi, W, c, code, em, nq, qm, R); sink += R[0].lo; } batch[b] = (now() - t) / reps / nq; }
      double m = median(batch, 7) * 1e6;
      tv[nv++] = m;
      printf("%d V %.3f\n", idx++, m);
      free(c); free(code); free(em); free(qm); free(s);
    } else return 4;
  }
  if (nl) { double mx = 0; for (int i = 0; i < nl; i++) if (tl[i] > mx) mx = tl[i]; printf("LP cases %d per-query median %.3f us max %.3f us\n", nl, median(tl, nl), mx); }
  if (ng) { double mx = 0; for (int i = 0; i < ng; i++) if (tg[i] > mx) mx = tg[i]; printf("LP+CERT cases %d per-query median %.3f us max %.3f us\n", ng, median(tg, ng), mx); }
  if (nv) { double mx = 0; for (int i = 0; i < nv; i++) if (tv[i] > mx) mx = tv[i]; printf("VERTEX cases %d per-query median %.3f us max %.3f us\n", nv, median(tv, nv), mx); }
  return sink == 12345.678;
}
