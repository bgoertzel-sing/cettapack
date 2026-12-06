/* kernel/joint: generic junction-tree evaluator for the joint-subgraph tier (S1).
 *
 * A model is a set of discrete variables and nonnegative factor tables.
 * jsg_compile() plans one *shape* (model structure + which variables are
 * observed + which are asked) into a flat program over an arena of doubles:
 * evidence reduction entries, then product-then-sum ops (collect pass with
 * per-message normalisation and log P(E), cavity/distribute ops toward the
 * queried buckets only, and readouts).  jsg_run() evaluates the program for
 * one set of observed values.  Value edits (one observation or one factor
 * table) re-run only the ops that depend on them (jsg_run_dirty).
 *
 * Tables are row-major over the factor's variable list, last variable fastest.
 * Pair queries P(a=va, b=vb | E) are read out by conditioning:
 * P(a=va|E) * P(b=vb|E,a=va), using a clamp slot on a and the dirty-op path.
 */
#ifndef JSG_H
#define JSG_H
#ifdef __cplusplus
extern "C" {
#endif

typedef struct jsg_model jsg_model;
typedef struct jsg_plan jsg_plan;

jsg_model *jsg_model_new(int nvars, const int *card);
/* returns factor id >= 0, or -1 on error */
int  jsg_model_add_factor(jsg_model *m, int nv, const int *vars, const double *table);
void jsg_model_free(jsg_model *m);

/* pairs: npairs quadruples (a, va, b, vb).  fan: product-tree fan-in cap
 * (<=0 -> 12).  degcap: min-fill is scored only for variables of degree
 * <= degcap (<=0 -> 48); others are eliminated by min degree when no capped
 * candidate is left.  Returns NULL on error (message via jsg_last_error). */
jsg_plan *jsg_compile(const jsg_model *m, int nobs, const int *obsvars,
                      int nq, const int *qvars, int npairs, const int *pairs,
                      int fan, int degcap);
void jsg_plan_free(jsg_plan *p);
const char *jsg_last_error(void);
/* S6 plan-time budget (process-wide; 0 = unlimited): refuse a plan whose
 * work (sum over ops of |C| * (in(C) + 1)) exceeds max_work, or any clique
 * table with more than max_table states, before its arena is allocated. */
#define JSG_ERR_TABLE 1
#define JSG_ERR_WORK  2
void jsg_set_budget(long max_work, long max_table);
/* nf factors at once: nv[f] vars each, scopes and tables concatenated.
 * Returns 0, or -(f+1) for the first bad factor. */
int  jsg_model_add_factors(jsg_model *m, int nf, const int *nv, const int *vars, const double *tabs);
int  jsg_last_error_kind(void);   /* 0, or JSG_ERR_* for the last failed compile */

/* Full evaluation.  obsvals[i] is the value of obsvars[i].
 * marg: sum over queries of card(q) doubles; pairp: npairs doubles; logz: log P(E)
 * (any output may be NULL).  Returns 0, or k>0 when evidence is impossible
 * (zero mass at op k-1). */
int jsg_run(jsg_plan *p, const int *obsvals, double *marg, double *pairp, double *logz);

/* Incremental edits on a plan that has been run once. */
int jsg_set_obs(jsg_plan *p, int obs_index, int value);
int jsg_set_factor(jsg_plan *p, int factor_id, const double *table);
/* S5 slot map, O(1): does an edit touch this plan, and where?
 * jsg_factor_slot: 1 and the arena range [*off, *off + *size) of the factor's
 * reduced region when it feeds the plan's ops; 2 when evidence reduced it to a
 * constant (it moves only P(E) and impossibility); 3 when its region is a
 * view read in place from the plan-owned table (*off = -1, *size = region
 * size); -1 for a bad id.
 * jsg_obs_slot: the number of reduce entries an edit of observation i marks
 * dirty (0: the observation touches nothing), -1 for a bad index. */
int jsg_factor_slot(const jsg_plan *p, int factor_id, long *off, long *size);
int jsg_obs_slot(const jsg_plan *p, int obs_index);
/* re-run only dirty ops; *ndirty gets the number of ops re-run */
int jsg_run_dirty(jsg_plan *p, double *marg, double *pairp, double *logz, int *ndirty);

/* Plan statistics */
typedef struct {
  int nops;            /* product-then-sum ops (collect + cavity + distribute + readout) */
  int nreduce;         /* evidence reduction entries */
  int ncliques;        /* buckets with unobserved variables */
  int max_clique_vars;
  long max_clique_states;
  long work_units;     /* sum over ops of |C| * (in(C) + 1) */
  long arena_doubles;
  int nhidden;         /* unobserved variables */
} jsg_stats;
void jsg_plan_stats(const jsg_plan *p, jsg_stats *st);

#ifdef __cplusplus
}
#endif
#endif
