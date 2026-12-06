"""jsg-integrate e2e: a routed run's printed answers -> the Replay answers file (one JSON line per round).

    python3 answers.py <routed.out> <recorded.metta.qmap> <answers.jsonl>

Each printed (answer <key> <route> <p>) gives the key's belief; (answer <key> chainer <why> <results>)
(a declined key the chainer answered) gives the chainer's strength if it found one, else no belief.
Prints the route counts as JSON.
"""
import json
import re
import sys
from collections import Counter

out, qmap, dst = sys.argv[1:4]
ANS = re.compile(r"\(answer \((\S+) (\S+) (\S+)\) (jsg|bounded) ([-0-9.e]+)(?: ([-0-9.e]+) ([-0-9.e]+))?\)")
CH = re.compile(r"\(answer \((\S+) (\S+) (\S+)\) chainer (\S+) (.*?)\)\)?$")
STV = re.compile(r"\(STV ([-0-9.e]+) ([-0-9.e]+)\)")
bel, routes = {}, Counter()
for ln in open(out):
    for m in ANS.finditer(ln):
        v = float(m.group(5))
        if m.group(6) is not None:                # bounded: keep the sound interval, the suite scores it
            v = [v, float(m.group(6)), float(m.group(7))]
        bel["%s %s %s" % m.group(1, 2, 3)] = v; routes[m.group(4)] += 1
    if " chainer " in ln:
        for part in ln.split("(answer ")[1:]:
            m = re.match(r"\((\S+) (\S+) (\S+)\) chainer", part)
            if not m:
                continue
            s = STV.search(part)
            routes["chainer_answered" if s else "chainer_none"] += 1
            if s:
                bel["%s %s %s" % m.group(1, 2, 3)] = float(s.group(1))
rounds = {}
for ln in open(qmap):
    r, key = ln.rstrip("\n").split("\t")
    rounds.setdefault(int(r), {})
    if key in bel:
        rounds[int(r)][key] = bel[key]
with open(dst, "w") as f:
    for r in range(1, max(rounds) + 1):
        f.write(json.dumps({"round": r, "beliefs": rounds.get(r, {})}) + "\n")
print(json.dumps(dict(routes, keys=sum(1 for _ in open(qmap)), answered=len(bel))))
