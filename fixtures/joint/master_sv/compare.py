#!/usr/bin/env python3
"""Compare master's recorded (S, V) with the rational reference.

Reads out/master/*.json and out/reference.json, writes out/comparison.json and
prints a table. Master's hook records give a(S, V, Kind) from event_node_answer/2
and the moments m(E[N],E[Z],E[N^2],E[NZ],E[Z^2]) it received; master scales the
world coefficients (event_node.pl:41), so only scale-free ratios are compared.
"""
import glob, json, os, re, sys
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reference

HERE = os.path.dirname(os.path.abspath(__file__))
TOL = 1e-9
# Differences explained from master's source (README.md): the refined rule's branch law master read.
# They pass only if the reference, given master's logged branch laws, reproduces master's S and V.
EXPLAINED = {
    'g10_rule_and_pop.metta': 'refined-rule instances not folded: nothing read the RuleTruth goal '
                              '(event_graph.pl:225-230; LANGUAGE_SPEC.md:715-717; event_node_contract.md:92-95)',
    'g21_rule_and_pop_warm.metta': 'branch 0 has no instance; master derives P(B|not A) from base rates '
                                   '(LANGUAGE_SPEC.md:701-702), the reference uses labelled instances only',
}


def rat(t):
    t = t.strip()
    if "r" in t:
        n, d = t.split("r")
        return F(int(n), int(d))
    return F(t)


def master_record(rec):
    out = dict(graph_evaluations=0)
    for r in rec["hook_records"]:
        if r.startswith("answer("):
            out["graph_evaluations"] += 1
            m = re.search(r"m\(([^()]*)\),a\(([^,]+),([^,]+),(\w+)\)\)$", r)
            out["moments"] = [rat(x) for x in m.group(1).split(",")]
            out["S"], out["V"], out["kind"] = float(m.group(2)), float(m.group(3)), m.group(4)
        elif r.startswith("graph("):
            m = re.search(r"\['STV',([^,]+),([^\]]+)\]\)$", r)
            out["node_stv"] = [float(m.group(1)), float(m.group(2))]
    out["public_tv"] = [a["tv"] for a in rec["public_answers"]]
    comps = [r for r in rec["hook_records"] if r.startswith("component(")]
    out["rule_laws"] = {}
    for r in comps:  # the laws master integrated for refined-rule owners (last evaluation wins)
        for b, a, bb in re.findall(r"rule\(\['RuleTruth',.*?\],([01])\)-beta\(([^,]+),([^)]+)\)", r):
            out["rule_laws"][int(b)] = ("beta", F(float(a)), F(float(bb)))
    return out


def main():
    ref = {r["graph"]: r for r in json.load(open(os.path.join(HERE, "out", "reference.json")))}
    rows, ok_all = [], True
    for path in sorted(glob.glob(os.path.join(HERE, "out", "master", "*.json"))):
        rec = json.load(open(path))
        m = master_record(rec)
        r = ref[rec["graph"]]
        row = dict(graph=rec["graph"], query=rec["query"], steps=rec["steps"], k=rec["evidence_confidence_k"],
                   master_commit=rec["master_commit"], master_S=m.get("S"), master_V=m.get("V"),
                   master_kind=m.get("kind"), master_node_stv=m.get("node_stv"), master_public_tv=m["public_tv"],
                   master_graph_evaluations=m["graph_evaluations"],
                   ref_S=r["S"], ref_V=r["V"], ref_kind=r["kind"], ref_confidence=r["confidence"],
                   shared_owners={k: v for k, v in r["owner_uses"].items() if v > 1})
        if m["rule_laws"]:
            g = reference.load(os.path.join(HERE, "graphs", rec["graph"]))
            names = [x["name"] for x in g["rules"] if any(reference.is_var(t) for t in reference.atoms_of(x["concl"])[0][1:])]
            ov = {("rule", names[0], b): l for b, l in m["rule_laws"].items()}
            x = reference.evaluate(os.path.join(HERE, "graphs", rec["graph"]), ov)
            row["master_rule_laws"] = {str(b): [str(v) for v in l] for b, l in m["rule_laws"].items()}
            row["ref_rule_laws"] = {k: v for k, v in r["owners"].items() if k.startswith("('rule'")}
            row["ref_with_master_rule_laws"] = dict(S=x["S"], V=x["V"], confidence=x["confidence"],
                                                     dS=abs(x["S"] - m.get("S", 0)), dV=abs(x["V"] - m.get("V", 0)))
        if "S" in m:
            EN, EZ, EN2, ENZ, EZ2 = m["moments"]
            row["master_moments_scaled"] = dict(EN=str(EN), EZ=str(EZ), EN2=str(EN2), ENZ=str(ENZ), EZ2=str(EZ2))
            row["master_normalized"] = dict(S=str(EN / EZ), EN2_EZ2=str(EN2 / EZ / EZ), ENZ_EZ2=str(ENZ / EZ / EZ), EZ2_EZ2=str(EZ2 / EZ / EZ))
            row["master_component_params"] = [re.sub(r"^component\((.*)\)$", r"\1", c)[:4000] for c in rec["hook_records"] if c.startswith("component(")][-3:]
            mn = dict(S=EN / EZ, EN2_EZ2=EN2 / EZ / EZ, ENZ_EZ2=ENZ / EZ / EZ, EZ2_EZ2=EZ2 / EZ / EZ)
            rn = {k: F(v) for k, v in r["normalized"].items()}
            row["moment_rel_err"] = {k: float(abs(mn[k] - rn[k]) / abs(rn[k])) if rn[k] else float(abs(mn[k])) for k in mn}
            row["dS"] = abs(m["S"] - r["S"])
            row["dV"] = abs(m["V"] - r["V"])
            row["dconf"] = abs(m["node_stv"][1] - r["confidence"])
            pub = m["public_tv"]
            row["match"] = (row["dS"] <= TOL and row["dV"] <= TOL and row["dconf"] <= TOL and m["kind"] == r["kind"]
                            and len(pub) == 1 and abs(pub[0][1] - m["S"]) <= TOL)
        else:
            row["match"] = False
        if not row["match"] and rec["graph"] in EXPLAINED:
            w = row.get("ref_with_master_rule_laws", {})
            row["explained"] = EXPLAINED[rec["graph"]]
            row["explained_check_passes"] = bool(w) and w["dS"] <= TOL and w["dV"] <= TOL
        row["ok"] = row["match"] or row.get("explained_check_passes", False)
        ok_all &= row["ok"]
        rows.append(row)
    json.dump(dict(tolerance=TOL, all_match_or_explained=ok_all, graphs=rows), open(os.path.join(HERE, "out", "comparison.json"), "w"), indent=1)
    nan = float("nan")
    print("%-24s %6s %18s %18s %8s %18s %8s %8s %s" % ("graph", "shared", "master S", "ref S", "dS", "master V", "dV", "dconf", "kind ok"))
    for r in rows:
        print("%-24s %6d %18.15f %18.15f %8.1e %18.15f %8.1e %8.1e %s %s" % (r["graph"][:-6], max(r["shared_owners"].values(), default=0),
              r["master_S"] or 0, r["ref_S"], r.get("dS", nan), r["master_V"] or 0, r.get("dV", nan), r.get("dconf", nan), r["master_kind"], r["match"] or ('explained' if r.get('explained_check_passes') else False)))
    print("every graph matches within", TOL, "or is explained (reference with master's logged laws matches):", ok_all, "(%d/%d; %d with a shared owner)" % (sum(r["match"] for r in rows), len(rows),
          sum(1 for r in rows if r["shared_owners"])))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
