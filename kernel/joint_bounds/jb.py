"""ctypes binding for build/libjb.so (kernel/joint_bounds)."""
import ctypes as C
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_lib = C.CDLL(os.environ.get("JB_LIB", os.path.join(_HERE, "build", "libjb.so")))

MAX_ROWS = 63
STATUS = {0: "ok", 1: "infeasible", 2: "evidence-zero", 3: "bad-input", 4: "iteration-limit"}


class Constraint(C.Structure):
    _fields_ = [("event", C.c_uint64), ("cond", C.c_uint64), ("lo", C.c_double), ("hi", C.c_double)]


class Layout(C.Structure):
    _fields_ = [("nrows", C.c_int), ("ncols", C.c_int),
                ("row_con", C.c_int * MAX_ROWS), ("row_kind", C.c_int * MAX_ROWS)]


class LPResult(C.Structure):
    _fields_ = [("status", C.c_int), ("lo", C.c_double), ("hi", C.c_double),
                ("basis_lo", C.c_int * MAX_ROWS), ("basis_hi", C.c_int * MAX_ROWS), ("pivots", C.c_int)]


class VertexResult(C.Structure):
    _fields_ = [("status", C.c_int), ("lo", C.c_double), ("hi", C.c_double),
                ("raw_lo", C.c_double), ("raw_hi", C.c_double),
                ("arg_lo", C.c_int), ("arg_hi", C.c_int), ("dmin", C.c_double)]


_lib.jb_lp.restype = C.c_int
_lib.jb_lp.argtypes = [C.c_int, C.c_int, C.POINTER(Constraint), C.c_uint64, C.c_int,
                       C.POINTER(C.c_uint64), C.POINTER(Layout), C.POINTER(LPResult)]
class RCons(C.Structure):
    _fields_ = [("event", C.c_uint64), ("cond", C.c_uint64), ("lo_num", C.c_int64), ("lo_den", C.c_int64),
                ("hi_num", C.c_int64), ("hi_den", C.c_int64)]


_lib.jb_lp_certify.restype = C.c_int
_lib.jb_lp_certify.argtypes = [C.c_int, C.c_int, C.POINTER(RCons), C.c_uint64, C.c_uint64, C.POINTER(Layout),
                               C.POINTER(C.c_int), C.c_int, C.POINTER(C.c_double)]
CERT = {0: "ok", 1: "reject", 2: "overflow", 3: "layout"}


def certify(worlds, constraints, evidence, query, layout, result):
    """C exact re-check of both ends. constraints: [(event, cond, lo, hi)] with
    Fractions. Returns ((lo, hi) outward-rounded floats or None per end, codes)."""
    n = len(constraints)
    big = 1 << 62
    for _, _, lo, hi in constraints:
        if max(abs(lo.numerator), lo.denominator, abs(hi.numerator), hi.denominator) >= big:
            return (None, None), (3, 3)
    cs = (RCons * max(1, n))(*[RCons(e, c, lo.numerator, lo.denominator, hi.numerator, hi.denominator)
                               for e, c, lo, hi in constraints])
    lay = Layout(layout["nrows"], layout["ncols"])
    for i, (a, b) in enumerate(zip(layout["row_con"], layout["row_kind"])):
        lay.row_con[i], lay.row_kind[i] = a, b
    vals, codes = [], []
    for sense, key in ((1, "basis_lo"), (-1, "basis_hi")):
        bas = (C.c_int * MAX_ROWS)(*result[key])
        v = C.c_double()
        rc = _lib.jb_lp_certify(worlds, n, cs, evidence, query, C.byref(lay), bas, sense, C.byref(v))
        vals.append(v.value if rc == 0 else None)
        codes.append(rc)
    return tuple(vals), tuple(codes)


_lib.jb_vertex.restype = C.c_int
_lib.jb_vertex.argtypes = [C.c_int] + [C.POINTER(C.c_double)] * 4 + [
    C.c_int, C.POINTER(C.c_double), C.POINTER(C.c_uint8), C.POINTER(C.c_uint8),
    C.c_int, C.POINTER(C.c_uint8), C.POINTER(VertexResult)]


def lp(worlds, constraints, evidence, queries):
    """constraints: [(event_mask, cond_mask, lo, hi)] with float lo/hi.
    Returns (status, layout dict, [result dicts])."""
    n = len(constraints)
    cs = (Constraint * max(1, n))(*[Constraint(e, c, float(lo), float(hi)) for e, c, lo, hi in constraints])
    qs = (C.c_uint64 * len(queries))(*queries)
    lay = Layout()
    out = (LPResult * len(queries))()
    st = _lib.jb_lp(worlds, n, cs, evidence, len(queries), qs, C.byref(lay), out)
    layout = {"nrows": lay.nrows, "ncols": lay.ncols,
              "row_con": list(lay.row_con[:lay.nrows]), "row_kind": list(lay.row_kind[:lay.nrows])}
    res = [{"status": r.status, "lo": r.lo, "hi": r.hi, "pivots": r.pivots,
            "basis_lo": list(r.basis_lo[:lay.nrows]), "basis_hi": list(r.basis_hi[:lay.nrows])} for r in out]
    return st, layout, res


def vertex(K, plo, phi, c, code, emask, qmasks, qlo=None, qhi=None):
    """plo/phi (and optional complements qlo/qhi): K floats; c: W floats;
    code: W strings/lists of K digits 0/1/2; emask: W 0/1; qmasks: lists of W 0/1."""
    W = len(c)
    D = C.c_double
    arr = lambda xs: (D * max(1, len(xs)))(*xs)  # noqa: E731
    flat = bytes(int(d) for row in code for d in row) or b"\0"
    cod = (C.c_uint8 * len(flat)).from_buffer_copy(flat)
    em = (C.c_uint8 * W)(*emask)
    qm = (C.c_uint8 * (W * len(qmasks)))(*[b for q in qmasks for b in q])
    out = (VertexResult * len(qmasks))()
    st = _lib.jb_vertex(K, arr(plo), arr(phi), arr(qlo) if qlo else None, arr(qhi) if qhi else None,
                        W, arr(c), cod, em, len(qmasks), qm, out)
    return st, [{"status": r.status, "lo": r.lo, "hi": r.hi, "raw_lo": r.raw_lo, "raw_hi": r.raw_hi,
                 "arg_lo": r.arg_lo, "arg_hi": r.arg_hi, "dmin": r.dmin} for r in out]
