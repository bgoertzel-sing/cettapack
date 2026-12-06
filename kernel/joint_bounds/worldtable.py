"""Network spec (see oracles/vertex_exact.py) -> the world table jb_vertex
takes: per world w (bit i = variable i) a constant c_w and a code per free
branch (0 absent, 1 t_k, 2 1 - t_k). This is where grounding (S2) joins S4:
S2 emits a world table, or factors from which one is built, for the selected
subgraph; free branches are its parameters with no stated value.
Raises ValueError if a branch would enter one world twice (degree 2 in t_k:
then the query is not multilinear and vertices need not suffice)."""
from fractions import Fraction as F


def build(spec):
    n, nodes = spec["n"], spec["nodes"]
    K = len(spec["branches"])
    W = 1 << n
    c, code = [], []
    for w in range(W):
        x = [(w >> i) & 1 for i in range(n)]
        p, cd = F(1), [0] * K
        for i, node in enumerate(nodes):
            cfg = 0
            for j, pa in enumerate(node["parents"]):
                cfg |= x[pa] << j
            e = node["cpt"][cfg]
            if e[0] == "f":
                t = F(e[1], e[2])
                p *= t if x[i] else 1 - t
            else:
                k = e[1]
                if cd[k]:
                    raise ValueError(f"branch {k} enters world {w} twice: not multilinear")
                cd[k] = 1 if x[i] else 2
        c.append(p)
        code.append(cd)
    ev = {int(k): v for k, v in spec["evidence"].items()}
    em = [int(all(((w >> i) & 1) == v for i, v in ev.items())) for w in range(W)]
    qm = [[int(all(((w >> int(i)) & 1) == v for i, v in q.items())) for w in range(W)] for q in spec["queries"]]
    lo = [F(*b[0]) for b in spec["branches"]]
    hi = [F(*b[1]) for b in spec["branches"]]
    return {"K": K, "c": c, "code": code, "emask": em, "qmasks": qm, "lo": lo, "hi": hi}


def run(spec, jb):
    """jb_vertex on the spec; floats from the exact table, complements exact."""
    t = build(spec)
    return jb.vertex(t["K"], [float(x) for x in t["lo"]], [float(x) for x in t["hi"]], [float(x) for x in t["c"]],
                     t["code"], t["emask"], t["qmasks"],
                     qlo=[float(1 - x) for x in t["lo"]], qhi=[float(1 - x) for x in t["hi"]])
