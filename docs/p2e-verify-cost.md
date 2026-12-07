# P2E: background cold verification, a cost gate that does not flip, counter alignment

Task t-2026-12-07-cettapack-sc-p2e-verify-cost. Branch hive/t-2026-12-07-cettapack-sc-p2e-verify-cost, started from
hive/t-2026-12-06-cettapack-sc-p2d-cold-side-effects (72953b4; P2D's PR had not merged). Evidence: evidence/p2e-2026-12-07/.

## 1. Cold path: struct by default, the plain run as background verification (cos decision 2026-12-07)

Router: bench/sc1/accept/accept_p2e.sh (accept_p2d.sh's cold path and warm rounds, plus the parts below).
P2E_COLD_VERIFY selects the mode; the default is bg.

| mode | the plain run | the answer is printed | a HIT can serve the replay |
|---|---|---|---|
| bg (default) | starts at the key miss under nice 19, in the background | after the structural checks; never waits for the plain run | only after the background run finished EQ |
| next (opt-in) | none on the miss: the program's next request runs on the chainer and that run is the verification | after the structural checks | only after the next request's run finished EQ |
| par (P2D) | concurrent at normal priority | after the plain run and the byte comparison | after the cold gate |

What enforces "no HIT before EQ": the C cache (t_cc) answers HIT for a replay only if the entry holds the replay's sha
(replay.sha, written by t_cc put); without it, the lookup answers NOREPLAY and the router runs the chainer. In bg and next
mode, put runs only in the verification step, after the printed output equalled the plain output byte for byte with the
same exit status (p2e_verify.py). Before that, a lookup of the same program version answers NOREPLAY. The harness also
records a verify state per program (PENDING, EQ, MISMATCH, REFUSED) and refuses a HIT whose state is not EQ (logged as
VIOLATION; none occurred). A lookup made right after the answer (PENDINGPROBE) checks the race on every file.

On a mismatch (vcommit): the replay files are moved aside (o/NAME.dropped.*), the cache entry is renamed
(KEY.dropped-TIME), so the key is gone and a later lookup is a MISS, a KEEP marker holds this program version on the chainer
until its next version (the marker is older than an edited program), and VERIFY_MISMATCH is written to the log and to
stderr. If a structural check fails, bg waits for its background run and prints that output (next runs the plain program
itself); the file is kept on the chainer, as in P2D.

Forced mismatch (test hook P2E_FORCE_MISMATCH=NAMES, p2e_force_mismatch.py): after the capture run, one digit of the
first printed program line is changed. Every structural check still passes (exit status, mk_replay's tag parsing, tag
heads), the wrong output is printed (this is the risk the struct default accepts for the first run), and the
verification must catch it.

## 2. Cost gate (p2e_cost.py)

A sample is a pair run back to back: the chainer time P and the routed time R = replay + key check; ratio x = P / R.
After the verification finished EQ, the router takes probation pairs (order alternating) until it can decide; each probe
also gates the replay's output against the plain output. In a live router these are the program's first warm requests,
served alternately by the chainer and the verified replay; the harness runs them before the timed rounds so that the
rounds measure the decided state.

- m = median of the ratios, se = 1.2533 s / sqrt(n), s = max(1.4826 MAD, sample stdev, 0.01 m).
- probation: route when m - 2 se >= 1 + H; keep when m + 2 se < 1 + H; otherwise take another pair (3 to 9 pairs); still
  undecided after 9: keep.
- routed: every timed round adds a sample; the file leaves (KEEP) when the median of all its samples falls below 1.00x
  (the no-regression rule).
- kept: stays on the chainer until the program's next version.

H = 0.05 is the measured noise of one paired sample: the median robust CV of the paired ratios over every file of two full
repeats was 0.047 (evidence noise.txt). Entering needs the confidence bound above 1 + H; leaving needs only the median under
break-even. That gap is the hysteresis; the exit and no-regression bar is the break-even point 1.00.

Rule v1 had no band (enter on m - 2 se >= 1.00). In two full repeats it routed explicit_exists and
forward_backward_compose, whose true ratios are 1.02 to 1.04, in one repeat and kept them in the other: more samples alone do not
separate a 2 to 4% gain from 5% noise with 9 pairs. v1's runs are kept as evidence (e2e_v1_*), and p2e_stability.py
replays P2D's single-sample rule and a 3-sample median without a band on the same probes.

## 3. Counter alignment (p2e_served.py)

P2C's counter tied a router query without a snapshot key (closed-query fallbacks, open queries, constant proof terms) to the
exporter's id by position. When the router has a query the exporter does not count (explicit_exists has one inside
(not (== (collapse ...) ())), its statement (HasGenerated alice) has no exporter id), every later id shifted and was
counted as misaligned. p2e_served.py ties such a query by (KB, statement) in program order: the first exporter query after
the last tied one with the same KB and the same statement (variables renamed). Queries with a kb@qN key keep P2C's rule,
including its statement check. A router query with no exporter id is printed as UNMATCHED. All other counting rules are
P2C's. served_run.sh runs both counters on the same run, so the effect of the alignment alone is visible.

## 4. Slowest step

After P2E the cold path is one foreground chainer run (the capture, about 93% of the cold wall time) plus, in bg mode, one
background chainer run (the verification). Measured in evidence/p2e-2026-12-07 (cold.md).

- Implemented (opt-in, P2E_COLD_VERIFY=next): verification by the program's next request. While a version is
  unverified, its next request runs on the chainer anyway; that run's output is compared with the printed cold output,
  and EQ writes the replay sha. A miss then costs one chainer run of CPU in total, and a program that never runs again
  costs no verification at all. The price: the second request is served by the chainer even when the background run
  would have finished in time (in bg mode it usually finishes with the answer). Not the default: cos chose bg.
- The capture run itself is the floor of a cold run as long as a capture must run. Its replacement (proposal, more than
  2 hours, and it needs the fast-edit check, which another task owns): for an edit that the fast-edit check covers,
  rebuild the replay from the previous version's capture plus the edit, without a chainer run.
