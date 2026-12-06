"""Dump every belief the adapter returns over the suite's own game loop, for
byte-for-byte comparison of two kernel versions (S3 acceptance 3).

    CGB_SRC=<suite>/src python3 beliefs_dump.py KERNEL_DIR OUT_DIR

KERNEL_DIR is a kernel/joint directory (its jsg_backend, pln and build/
libjsg.so are used).  For each of the 56 suite runs of run_suite.sh one file
OUT_DIR/<family>_<size>_s<seed>[_nested].txt is written: one line per round
and key, "<case> <key> <repr(belief)>" (repr is exact for a float), or the
decline.  Two dumps are compared with cmp/diff.
"""
import os, sys


def runs():
    for n in (1, 2):
        for s in ("pair", "s", "m", "l"):
            yield "explaining-away", s, n, False
            yield "explaining-away", s, n, True
        for s in ("w2", "w3", "w4", "w5", "w6", "w7", "w8", "w10"):
            yield "treewidth", s, n, False
        for f in ("interventions", "shared-evidence", "late-evidence", "lures"):
            for s in ("s", "m", "l"):
                yield f, s, n, False


def main(kdir, out, only=None):
    kdir = os.path.abspath(kdir)
    os.environ["JSG_LIB"] = os.path.join(kdir, "build", "libjsg.so")
    sys.path.insert(0, kdir)
    sys.path.insert(0, os.environ["CGB_SRC"])
    from probes import statements
    from probes.game import GameConfig, run_game
    from jsg_backend import JointKernel
    os.makedirs(out, exist_ok=True)
    for fam, size, seed, nested in runs():
        name = "%s_%s_s%d%s" % (fam, size, seed, "_nested" if nested else "")
        if only and name not in only:
            continue
        lines = []

        class Dump(JointKernel):
            def beliefs(self, observation, keys, budget):
                o = JointKernel.beliefs(self, observation, keys, budget)
                for key in keys:
                    k = "%s %s %s" % tuple(key)
                    lines.append("%s %s %s" % (observation.period, k, repr(o[key]) if key in o else "DECLINED"))
                return o
        b = Dump()
        b.statements = statements.nested if nested else statements
        run_game(GameConfig(fam, size, seed, 200, 20, None, 16.0), b)
        b.close()
        with open(os.path.join(out, name + ".txt"), "w") as f:
            f.write("\n".join(lines) + "\n")
        print(name, len(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], set(sys.argv[3:]) or None)
