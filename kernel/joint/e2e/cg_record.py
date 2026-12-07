"""jsg-integrate e2e: a ChainerGame run as a PeTTaChainer program, and its answers scored by the suite.

Pass 1 (record): the suite's own game loop drives ``Recorder`` (--backend-class cg_record:Recorder); it
writes the statements the joint adapter reads, in the order it reads them, as one PeTTaChainer program:
    !(compileadd cgkb <statement>)                every rule, history fact, observation and resolution fact
    !(query BUDGET cgkb (: $prf <key> $tv))       every key of a round, after the round's observation
    ;@resolve <case>                              the harness's resolve(case): the case is labelled from here on
    ;@round N                                     round boundary (comment)
Comments are invisible to the chainer, so the program a chainer runs is just the statements and queries.
The router reads the ;@resolve lines (the case boundary the joint tier needs, see REPORT).
Pass 2 (score): ``Replay`` (--backend-class cg_record:Replay) answers each round from an answers file
(JSON lines {"round": n, "beliefs": {"P s c": p}}), so the suite scores learned_error and coverage itself.

    CG_PROG=<out.metta> python3 -m probes.cli run ... --backend-class cg_record:Recorder --backend-path <this dir>
    CG_ANSWERS=<answers.jsonl> python3 -m probes.cli run ... --backend-class cg_record:Replay --backend-path <this dir>
"""
import json
import os

KB = "cgkb"


class Recorder:
    name = "cg-record"

    def __init__(self):
        self.statements = None
        self.out = open(os.environ["CG_PROG"], "w")
        self.out.write("!(import! &self ../petta_chainer)\n")
        self.qmap = open(os.environ["CG_PROG"] + ".qmap", "w")   # one line per query: round, key
        self.round = 0
        self.nkeys = 0
        self.observed = set()

    def _st(self):
        if self.statements is None:
            from probes import statements
            self.statements = statements
        return self.statements

    def _add(self, lines):
        for ln in lines:
            self.out.write("!(compileadd %s %s)\n" % (KB, ln))

    def begin(self, network, rates, history):
        st = self._st()
        self._add(st.rules(network))
        for period, observation in history:
            self.resolve(period, observation)

    def beliefs(self, observation, keys, budget):
        st = self._st()
        self.round += 1
        self.out.write(";@round %d\n" % self.round)
        self._add(st.observation_facts(observation))
        self.observed.add(observation.period)
        for key in keys:
            self.out.write("!(query %d %s (: $prf (%s %s %s) $tv))\n" % (budget, KB, key[0], key[1], key[2]))
            self.qmap.write("%d\t%s %s %s\n" % (self.round, key[0], key[1], key[2]))
        self.nkeys += len(keys)
        return {}

    def resolve(self, period, observation):
        st = self._st()
        name = getattr(period, "name", period)
        # a round's observation facts were added with its queries; a history case's are added here
        if name not in self.observed:
            self._add(st.observation_facts(observation))
        self._add(st.resolution_facts(period, observation))
        self.out.write(";@resolve %s\n" % name)

    def summary(self):
        self.out.flush()
        return {"recorded_rounds": self.round, "recorded_keys": self.nkeys}

    def close(self):
        self.out.close()
        self.qmap.close()


class Replay:
    name = "cg-replay"

    def __init__(self):
        self.statements = None
        self.rounds = [json.loads(x) for x in open(os.environ["CG_ANSWERS"]) if x.strip()]
        self.i = 0
        self.missing = 0

    def begin(self, network, rates, history):
        pass

    def beliefs(self, observation, keys, budget):
        r = self.rounds[self.i]["beliefs"] if self.i < len(self.rounds) else {}
        self.i += 1
        out = {}
        for key in keys:
            p = r.get("%s %s %s" % tuple(key))
            if p is None:
                self.missing += 1
            elif isinstance(p, list):             # bounded route: [p, lo, hi] -> the suite's Bounded
                from supplynet.game import Bounded
                out[key] = Bounded(*p)
            else:
                out[key] = p
        return out

    def resolve(self, period, observation):
        pass

    def summary(self):
        return {"replayed_rounds": self.i, "answers_rounds": len(self.rounds), "unanswered_keys": self.missing}
