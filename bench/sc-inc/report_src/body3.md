## 4. Savings (Do 3, acceptance 3)

{T2}

What the table says:
1. **The capture run is the cost, and the per-form memo removes it.** A full rebuild re-runs the chainer over
   the whole edited file: 0.9-12 s on the small files, 55 s on w3, about 30 min (1832 s) on w4. With the memo, an
   edit costs one short chainer run of the new form alone (0.1-0.3 s measured; none for deletes and query adds)
   plus the parts that are rebuilt anyway: export, proofs, gen and mk_replay.
2. On w4 what is left is python: export 6.3 s + proofs/gen/mk_replay 8 s. (b2) segment reuse could at most save
   the export part. gen and mk_replay are text passes over 40k forms and could be made incremental the same way,
   but that is outside this order.
3. Measured vs estimated: export, compile-only base and partial cap are measured here per edit. Full capture,
   proofs, gen and mk_replay come from the 1a cold ledger of the unedited file. An edit changes one of 3957/39920
   forms on w3/w4, so the ledger value is a fair estimate. Where both exist it is low: the measured full capture
   of an edited w3 file (proto.py, section 5) is {W3FULLM}, against 55 s in the ledger, so the estimate if
   anything understates the cost of a full rebuild. Timings are single runs at load1 7-10. {W4NOTE}
4. The saving is real only if an edited file may route before its own chainer run. Today the 1a whole-file gate
   needs that run, and the same run already prints every cap line. With the gate, the memo saves nothing on the
   first run after an edit. Section 6 makes this the deciding question.

## 5. Prototype (Do 4)

{PROTO}

## 6. Recommendation and build plan (Do 5)

Keep full rebuild (option 0) for now. It is good enough while the 1a whole-file gate is required for every new
key: that gate needs one chainer run of the edited file, and the same run already produces every cap line, so
incremental structure saves only export/gen (seconds, about 1-15% of a miss). If cos/Ben decide an edited file may
route before its own chainer run, build (b1), the flat per-form cap memo. Not recommended: (a) MORK prefix tree.
It is sound but saves nothing here: cap lines don't depend on the prefix, chainer state can't be cloned through
MORK (the chainer uses ordinary spaces; MorkSpace rejects the generic verbs), and every w3/w4 query sits at the
end. MORK is fine as an optional ACT store for the memo (mork:open-act + path lookup). Also not recommended:
(b2) per-query re-export. It had 0 stale in the measurement, but full re-export costs at most about 5-15 s (w4)
and partial export would need a new exporter mode.

If full rebuild stays, nothing needs building. The committed scripts (depmap, relevance, capdiff, iso, fx,
memochk) are re-runnable checks for the day the chainer or the exporter changes.

Build plan for (b1), only after the routing decision:
1. Memo store + guard C1 (~2 bd): sha-keyed dir, atomic rename; key = chainer image id, preamble id, KB, form
   text; no set-specializing-predicate, else a full capture. Exit: proto.py byte-equal replay vs the 1a cold
   path on all committed edit lists (4 small + w3); memochk.py on w4 N=40 byte-equal (today 40/40); fx_spec refused by the guard and still
   mismatching in fx.py (canary alive); iso shuffle 0 mismatches on the 13
   acceptance files per chainer id.
2. Key split in t_cc (~2 bd): file key = memo keys + template sha; a memo entry is valid under its chainer id.
   Exit: canary_key-style 10/10 (a changed image, preamble or form makes it miss and runs a full capture).
3. Routing of edited files (~3 bd, needs the decision): memo + kernel on the first run, with a background chainer
   gate that demotes the key on any difference. Exit: background gate PASS on every committed edit; an injected
   wrong memo line gives FAIL, demotion, and the chainer path next run.
4. Optional MORK ACT store (~1-2 bd). Exit: identical replay bytes; lookup time vs the dir store on w4 (39920
   entries).

## 7. What is uncertain

- Cap context independence is measured (all edits, iso on 5 workloads incl. w3 3957 forms, fixtures), not proven.
  compile.metta state paths: spec templates (guarded), lift dedup, rule evidence names, ctxid. Hence the
  chainer id in the key plus the shuffle canary.
- --noq comparisons, because a failing (test ...) aborts PeTTa before printing. noq cap lines == full 1a capture
  cap lines on the bases. A query between compileadds that leaves chainer state behind is not measured.
- export_kb3 gives test/collapse queries the whole file's KB, while the chainer sees only the prefix: they can
  differ when compileadds follow a test.
- Chainer budget: a `query N` budget or the pruning can make the chainer's printed answer for an edited
  file differ from the kernel's fixpoint. This is why routing before the gate is a real risk.
- Load: some runs started at load1 8-10, before the load gate was added; timings are single runs.
