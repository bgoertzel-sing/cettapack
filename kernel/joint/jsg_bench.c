/* jsg_bench: compile a model (text format, see jsg.py to_text) and time it.
 *   jsg_bench MODEL.txt [runs=7] [edit_obs_index=-1] [fan=0] [degcap=0]
 * Prints one JSON line: plan stats, compile ms, per-evaluation us (median of
 * runs; each run times enough evaluations to last >= 20 ms), and for an edit
 * (flip of observation edit_obs_index) the dirty-op count, its time, and the
 * max difference against a fresh full evaluation. */
#define _POSIX_C_SOURCE 199309L
#include "jsg.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }
/* thread CPU time: excludes time the thread is descheduled on a shared, loaded host */
static double cpu(void) { struct timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }
static int cmpd(const void *a, const void *b) { double x = *(const double *)a, y = *(const double *)b; return x < y ? -1 : x > y; }

int main(int argc, char **argv) {
  if (argc < 2) { fprintf(stderr, "usage: jsg_bench MODEL.txt [runs] [edit_obs] [fan] [degcap]\n"); return 2; }
  int runs = argc > 2 ? atoi(argv[2]) : 7, edit = argc > 3 ? atoi(argv[3]) : -1;
  int fan = argc > 4 ? atoi(argv[4]) : 0, degcap = argc > 5 ? atoi(argv[5]) : 0;
  FILE *f = fopen(argv[1], "r"); if (!f) { perror(argv[1]); return 2; }
  char kw[32]; int n; jsg_model *m = NULL;
  int nobs = 0, *ov = NULL, *ox = NULL, nq = 0, *qv = NULL, np = 0, *pr = NULL;
  while (fscanf(f, "%31s %d", kw, &n) == 2) {
    if (!strcmp(kw, "card")) { int *c = malloc(sizeof(int) * n); for (int i = 0; i < n; i++) if (fscanf(f, "%d", &c[i]) != 1) return 3; m = jsg_model_new(n, c); free(c); }
    else if (!strcmp(kw, "factor")) {
      int vars[64]; long size = 1; for (int i = 0; i < n; i++) { if (fscanf(f, "%d", &vars[i]) != 1) return 3; }
      /* table size from the model's cards: binary or not, read until newline */
      double *t = malloc(sizeof(double) * (1 << 20)); long k = 0; int ch;
      while ((ch = fgetc(f)) != '\n' && ch != EOF) { ungetc(ch, f); if (fscanf(f, "%lf", &t[k]) == 1) k++; else { fgetc(f); } }
      (void)size;
      if (jsg_model_add_factor(m, n, vars, t) < 0) { fprintf(stderr, "bad factor\n"); return 3; }
      free(t);
    } else if (!strcmp(kw, "evidence")) { nobs = n; ov = malloc(sizeof(int) * (n + 1)); ox = malloc(sizeof(int) * (n + 1)); for (int i = 0; i < n; i++) if (fscanf(f, "%d %d", &ov[i], &ox[i]) != 2) return 3; }
    else if (!strcmp(kw, "queries")) { nq = n; qv = malloc(sizeof(int) * (n + 1)); for (int i = 0; i < n; i++) if (fscanf(f, "%d", &qv[i]) != 1) return 3; }
    else if (!strcmp(kw, "pairs")) { np = n; pr = malloc(sizeof(int) * (4 * n + 1)); for (int i = 0; i < 4 * n; i++) if (fscanf(f, "%d", &pr[i]) != 1) return 3; }
  }
  fclose(f);
  double t0 = now();
  jsg_plan *p = jsg_compile(m, nobs, ov, nq, qv, np, pr, fan, degcap);
  double tc = now() - t0;
  if (!p) { fprintf(stderr, "compile: %s\n", jsg_last_error()); return 4; }
  jsg_stats st; jsg_plan_stats(p, &st);
  double *marg = malloc(sizeof(double) * (2 * nq + 64) * 8), *pp = malloc(sizeof(double) * (np + 1)), lz;
  int rc = jsg_run(p, ox, marg, pp, &lz);
  if (rc) { printf("{\"impossible\": %d}\n", rc); return 5; }
  /* calibrate */
  long iters = 1; double el;
  for (;;) { t0 = now(); for (long i = 0; i < iters; i++) jsg_run(p, ox, marg, pp, &lz); el = now() - t0; if (el > 0.02) break; iters *= 2; }
  double *us = malloc(sizeof(double) * runs), *cu = malloc(sizeof(double) * runs);
  for (int r = 0; r < runs; r++) { t0 = now(); double c0 = cpu(); for (long i = 0; i < iters; i++) jsg_run(p, ox, marg, pp, &lz); cu[r] = (cpu() - c0) / iters * 1e6; us[r] = (now() - t0) / iters * 1e6; }
  qsort(us, runs, sizeof(double), cmpd); qsort(cu, runs, sizeof(double), cmpd);
  printf("{\"model\": \"%s\", \"hidden\": %d, \"nops\": %d, \"nreduce\": %d, \"max_clique_vars\": %d, \"max_clique_states\": %ld, \"work_units\": %ld, \"arena_doubles\": %ld, \"compile_ms\": %.3f, \"runs\": %d, \"iters_per_run\": %ld, \"eval_cpu_us_median\": %.3f, \"eval_cpu_us_min\": %.3f, \"eval_cpu_us_max\": %.3f, \"eval_wall_us_median\": %.3f, \"eval_wall_us_min\": %.3f, \"ns_per_unit_cpu\": %.3f",
         argv[1], st.nhidden, st.nops, st.nreduce, st.max_clique_vars, st.max_clique_states, st.work_units, st.arena_doubles, tc * 1e3, runs, iters,
         cu[runs / 2], cu[0], cu[runs - 1], us[runs / 2], us[0], cu[runs / 2] * 1e3 / (double)st.work_units);
  if (edit >= 0 && edit < nobs) {
    int nd = 0; double *m2 = malloc(sizeof(double) * (2 * nq + 64) * 8), *p2 = malloc(sizeof(double) * (np + 1)), lz2;
    /* the edit is timed on the same shape without pair readouts (each pair
     * readout adds two clamp re-runs of the dirty path; reported separately) */
    jsg_plan *pe = jsg_compile(m, nobs, ov, nq, qv, 0, NULL, fan, degcap);
    jsg_plan *pfull = p; p = pe;
    jsg_run(p, ox, marg, pp, &lz);
    /* time the edit: flip and back, many times (each run_dirty re-runs the dirty ops) */
    long ei = 0; double et;
    t0 = cpu();
    /* timed loop without the log P(E) readout (an O(ops) sum; reported in the final check) */
    do { jsg_set_obs(p, edit, 1 - ox[edit]); jsg_run_dirty(p, m2, p2, NULL, &nd); jsg_set_obs(p, edit, ox[edit]); jsg_run_dirty(p, m2, p2, NULL, &nd); ei += 2; } while ((et = cpu() - t0) < 0.02);
    jsg_set_obs(p, edit, 1 - ox[edit]); jsg_run_dirty(p, m2, p2, &lz2, &nd);
    /* fresh full run with the edited evidence */
    ox[edit] = 1 - ox[edit];
    jsg_plan *q = jsg_compile(m, nobs, ov, nq, qv, 0, NULL, fan, degcap);
    jsg_run(q, ox, marg, pp, &lz);
    int mn = 0; for (int i = 0; i < nq; i++) mn += 2; /* binary queries assumed for the diff */
    double d = fabs(lz - lz2);
    for (int i = 0; i < mn; i++) d = fmax(d, fabs(marg[i] - m2[i]));
    /* with pairs: full-shape edit, dirty count and time */
    int ndp = 0; double c1 = cpu(); long pi = 0;
    do { jsg_set_obs(pfull, edit, ox[edit]); jsg_run_dirty(pfull, m2, p2, NULL, &ndp); jsg_set_obs(pfull, edit, 1 - ox[edit]); jsg_run_dirty(pfull, m2, p2, NULL, &ndp); pi += 2; } while (cpu() - c1 < 0.02);
    double etp = (cpu() - c1) / pi * 1e6;
    jsg_run(q, ox, marg, pp, &lz);
    jsg_stats se; jsg_plan_stats(pe, &se);
    printf(", \"edit_obs\": %d, \"edit_plan_ops\": %d, \"edit_dirty_ops\": %d, \"edit_cpu_us\": %.3f, \"edit_vs_fresh_maxdiff\": %.3e, \"edit_with_pairs_dirty_ops\": %d, \"edit_with_pairs_cpu_us\": %.3f", edit, se.nops, nd, et / ei * 1e6, d, ndp, etp);
    jsg_plan_free(q); jsg_plan_free(pe); p = pfull;
    free(m2); free(p2);
  }
#ifdef JSG_COUNT
  { extern long jsg_count_iters, jsg_count_zero, jsg_count_bigiters;
    jsg_count_iters = jsg_count_zero = jsg_count_bigiters = 0; jsg_run(p, ox, marg, pp, &lz);
    printf(", \"steps\": %ld, \"zero_product_steps\": %ld, \"steps_in_ops_ge_1024\": %ld", jsg_count_iters, jsg_count_zero, jsg_count_bigiters); }
#endif
  printf("}\n");
  jsg_plan_free(p); jsg_model_free(m);
  free(ov); free(ox); free(qv); free(pr); free(marg); free(pp); free(us); free(cu);
  return 0;
}
