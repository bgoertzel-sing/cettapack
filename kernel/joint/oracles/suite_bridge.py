"""Optional bridge to the ChainerGame suite (ChainerGame-benchmarks, src/probes).

Set $CGB_SRC to the suite's src directory.  instance(family, size, seed) builds
one round the way the suite does (family.build, a sampled case, family.case),
converts the suite World into the model JSON (roots [1-g, g]; links
P(child | parent) = given, P(child | not parent) = without; And/Or
deterministic), and returns the suite's own exact posterior for the round's
queries.  World.posterior (with the family's exact method, e.g. variable
elimination on GridWorld) is what the suite's LearnedOracle calls on its
learned world, so this is the learned-model oracle's core, made callable for
later stages; the LearnedOracle's rate learning (Laplace counts over a game's
labelled history) needs a whole game and is S2 work.
This module imports only the suite, never the evaluator.
"""
import os, random, sys


def _suite():
    src = os.environ.get("CGB_SRC")
    if not src:
        raise RuntimeError("set CGB_SRC to ChainerGame-benchmarks/src")
    if src not in sys.path:
        sys.path.insert(0, src)
    import importlib
    return importlib


def world_to_model(world, evidence, targets):
    idx, card, factors = {}, [], []
    for v in world.variables:
        idx[v.var] = len(card); card.append(2)
    for v in world.variables:
        i = idx[v.var]
        if v.kind == "root":
            factors.append({"vars": [i], "table": [1.0 - v.given, v.given]})
        elif v.kind == "link":
            factors.append({"vars": [idx[v.parents[0]], i], "table": [1.0 - v.without, v.without, 1.0 - v.given, v.given]})
        else:
            ps = [idx[p] for p in v.parents]; k = len(ps); tab = []
            for w in range(2 ** k):
                bits = [(w >> (k - 1 - j)) & 1 for j in range(k)]
                val = int(all(bits)) if v.kind == "and" else int(any(bits))
                tab += [1.0 - val, float(val)]
            factors.append({"vars": ps + [i], "table": tab})
    return {"card": card, "factors": factors,
            "evidence": [[idx[k], int(bool(x))] for k, x in evidence.items()],
            "queries": [idx[t] for t in targets], "pairs": [],
            "names": ["%s(%s)" % v.var for v in world.variables]}


def instance(family, size, seed):
    importlib = _suite()
    mod = importlib.import_module("probes." + family)
    rng = random.Random(seed)
    world = mod.build(rng, mod.SIZES[size])
    values = mod.sample_case(world, rng) if hasattr(mod, "sample_case") else world.sample(rng)
    evidence, targets, _ = mod.case(world, values, rng)
    post = world.posterior(evidence, targets=targets)
    model = world_to_model(world, evidence, targets)
    model["name"] = "%s_%s_seed%d" % (family, size, seed)
    return model, [post[t] for t in targets]
