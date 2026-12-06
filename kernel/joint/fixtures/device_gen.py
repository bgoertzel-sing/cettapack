"""Synthetic device-family generator (S2 carry-over from the S0+S1 review).

The family: a hidden cause H (P(H=1) = 1/5) and a shared quality R (P(R=good)
= 4/5); M devices, each with a hidden state X_i given H (P(X=1|H=0) = 1/10,
P(X=1|H=1) = 7/10), and two readings Y_i, Z_i of X_i whose accuracy is 9/10
when R is good and 3/5 when it is poor.  Readings follow a fixed batch of ten
(y, z) pairs, repeated.  Queries H, R, X_1 and the pair (X_1=1, X_2=1).
The parameters and the expected values are the ones the S0+S1 order stated and
the reviewed joint-subgraph design printed (section 3.1); nothing here comes
from any other source.  s1_check.py builds these models in memory when
$JSG_DEVICE_DIR is not set.

    python3 -m fixtures.device_gen DIR    # writes device_M{M}.json and expected.json
"""
import json, os, sys

MS = (1, 3, 10, 11, 100, 1000)
BATCH = [(1, 1), (1, 1)] + [(0, 0)] * 6 + [(1, 0), (0, 1)]
# design section 3.1, printed output
EXPECTED = {
    1: {"H": 0.544304, "R": 0.784810126582, "X1": 0.835443037975},
    3: {"H": 0.713115, "R": 0.867878155954, "X1": 0.897408207343, "pair": 0.856183063976},
    10: {"H": 0.0181947, "R": 0.930167877306, "X1": 0.854687820059, "pair": 0.761141470845},
    11: {"H": 0.0911048, "R": 0.874987677808, "X1": 0.826459380237, "pair": 0.734851872854},
    100: {"H": 3.54845e-13, "R": 0.999998935177, "X1": 0.899999254624, "pair": 0.809999180086},
    1000: {"H": 3.12402e-120, "R": 1.0, "X1": 0.9, "pair": 0.81},
}


def _reading_table():
    """Factor over [X, R, reading], last variable fastest."""
    t = []
    for x in (0, 1):
        for r in (0, 1):
            right, wrong = ("9/10", "1/10") if r else ("3/5", "2/5")
            t += [right, wrong] if x == 0 else [wrong, right]
    return t


def device(M):
    card = [2, 2] + [2] * (3 * M)
    factors = [{"vars": [0], "table": ["4/5", "1/5"]}, {"vars": [1], "table": ["1/5", "4/5"]}]
    ev = []
    for i in range(M):
        X, Y, Z = 2 + 3 * i, 3 + 3 * i, 4 + 3 * i
        factors.append({"vars": [0, X], "table": ["9/10", "1/10", "3/10", "7/10"]})
        factors.append({"vars": [X, 1, Y], "table": _reading_table()})
        factors.append({"vars": [X, 1, Z], "table": _reading_table()})
        y, z = BATCH[i % 10]
        ev += [[Y, y], [Z, z]]
    pairs = [[2, 1, 5, 1]] if M >= 2 else []
    return {"name": "device_M%d" % M, "card": card, "factors": factors, "evidence": ev,
            "queries": [0, 1, 2], "pairs": pairs}


def expected():
    return {str(k): v for k, v in EXPECTED.items()}


if __name__ == "__main__":
    d = sys.argv[1]
    os.makedirs(d, exist_ok=True)
    for M in MS:
        json.dump(device(M), open(os.path.join(d, "device_M%d.json" % M), "w"))
    json.dump(expected(), open(os.path.join(d, "expected.json"), "w"), indent=1)
    print("wrote", d)
