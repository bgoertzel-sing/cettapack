/* cettapack_export.h: in-process PLN kernel export (cettapack sc-p1, patch 0014). */
#ifndef CETTAPACK_EXPORT_H
#define CETTAPACK_EXPORT_H
#include <stddef.h>
/* Export program text to (dag, map, stderr-lines) text; buffers are malloc'd. Returns DAG node count. */
int cettapack_export_text(const char *text, char **dag, size_t *dn, char **map, size_t *mn, char **err, size_t *en);
/* Signature + cache: key_out (>=64), dag_out/map_out (>=4200) get the cache entry paths.
   Returns 0 = cache hit, 1 = miss (exported in-process and stored), <0 = error. tvlib/deny may be NULL. */
int cpx_compile(const char *program, const char *cache, const char *tvlib, const char *deny, char *key_out,
                char *dag_out, char *map_out, double *ms_sig, double *ms_export);
#endif
