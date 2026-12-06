#!/usr/bin/env python3
"""Run PeTTaChainer master itself on one graph file and print one JSON object.

Usage: run_master.py GRAPH.metta [--steps N]
Needs MASTER (a PeTTaChainer checkout at 33cca343 whose environment imports
pettachainer, petta and janus_swi). Master's code is not modified; jsg_hooks.pl
only wraps three predicates to log what master computed.
"""
import argparse, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))


def parse_graph(path):
    query, refine, base_rates, statements, pre = None, False, [], [], []
    for line in open(path):
        line = line.strip()
        if not line:
            continue
        if line.startswith(';@query '):
            query = line[len(';@query '):]
        elif line.startswith(';@prequery '):
            pre.append(line[len(';@prequery '):])
        elif line == ';@refine true':
            refine = True
        elif line.startswith(';'):
            continue
        elif line.startswith('!(set-base-rate'):
            base_rates.append(line)
        else:
            statements.append(line)
    return query, refine, base_rates, statements, pre


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('graph')
    ap.add_argument('--steps', type=int, default=1000)
    a = ap.parse_args()
    master = os.environ['MASTER']
    sys.path.insert(0, master)
    head = subprocess.run(['git', '-C', master, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', master, 'status', '--porcelain', '--untracked-files=no'],
                           capture_output=True, text=True).stdout.strip()
    from pettachainer import PeTTaChainer
    import janus_swi as janus
    query, refine, base_rates, statements, pre = parse_graph(a.graph)
    h = PeTTaChainer()
    janus.query_once(f"consult('{os.path.join(HERE, 'jsg_hooks.pl')}')")
    janus.query_once('jsg_hooks:jsg_install')
    k = h._evidence_confidence_k
    if refine:
        h.set_rule_refinement(True)
    for br in base_rates:
        h.handler.process_metta_string(br.replace('&kb', h.kb))
    h.add_atoms_no_check(statements)
    pre_answers = []
    for p in pre:  # warm-up queries (e.g. read a refined rule's RuleTruth goal so its instances fold)
        pre_answers.append([repr(r)[:1000] for r in h.query_many_refs([f'(: $p {p} $tv)'], steps=a.steps)[0]])
    janus.query_once('retractall(jsg_hooks:jsg_rec(_))')
    t0 = time.time()
    rows = h.query_many_refs([f'(: $p {query} $tv)'], steps=a.steps)
    dt = time.time() - t0
    recs = janus.query_once('jsg_hooks:jsg_dump(L)')['L']
    answers = [{'tv': list(r.tv) if not isinstance(r.tv, str) else r.tv, 'repr': repr(r)[:2000]} for r in rows[0]]
    vfl = janus.query_once("current_prolog_flag(version, V)")['V']
    out = dict(graph=os.path.basename(a.graph), query=query, refine=refine, steps=a.steps,
               evidence_confidence_k=k, master_commit=head, master_dirty=bool(dirty), swipl_version=vfl,
               prequeries=pre, prequery_answers=pre_answers, public_answers=answers, hook_records=[str(x) for x in recs], seconds=round(dt, 3))
    print('JSGJSON ' + json.dumps(out))


if __name__ == '__main__':
    main()
