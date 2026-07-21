"""compare.py — numerical equivalence engine for the Mie MATLAB->Python port.

Loads the golden reference outputs produced by ``run_reference.m`` (MATLAB or
Octave), re-runs the Python port on the *same* inputs, computes per-output
absolute/relative error against ``harness/tolerances.yaml``, and emits a
self-contained ``report.html`` plus ``reports/verification_report.md``.

Pass rule per element:  PASS if (abs_err <= max_abs_err) OR (rel_err <= max_rel_err).
Every PASS is qualified so the reader knows which branch carried it:
    PASS(both) | PASS(rel) | PASS(abs) | FAIL | INFO | DEVIATION.

Exit code is non-zero if any gating check fails (CI-friendly).

Usage:
    python -m harness.compare
    python -m harness.compare --fix-nonscattering   # run port with the F2 fix

See docs/VERIFICATION_NOTES.md for the verification strategy and risk table.
"""
from __future__ import annotations

import argparse
import base64
import datetime as _dt
import io
import os
import shutil
import sys
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import scipy
import scipy.io as sio
import yaml

# Make the sibling `mie_py` package importable when run as a script.
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from mie_py import get_mie_scatter, mie, mie_abcd  # noqa: E402


# ==========================================================================
# result data model
# ==========================================================================
@dataclass
class OutputStat:
    name: str
    status: str = "PASS"          # PASS | FAIL | INFO | DEVIATION
    pass_branch: str = ""         # both | rel | abs | mixed  (only when PASS)
    max_abs_err: float = 0.0
    max_rel_err: float = 0.0      # over magnitude-significant elements only
    rtol: float = 0.0
    atol: float = 0.0
    # worst case by relative error (significant elements)
    worst_rel_id: str = ""
    worst_rel_loc: str = ""
    worst_rel_ref: Any = 0.0
    worst_rel_py: Any = 0.0
    # worst case by absolute error (all gating elements)
    worst_abs_id: str = ""
    worst_abs_loc: str = ""
    worst_abs_ref: Any = 0.0
    worst_abs_py: Any = 0.0
    n_gating: int = 0
    n_info: int = 0
    n_deviation: int = 0
    n_fail: int = 0
    justification: str = ""
    series: list = field(default_factory=list)   # (id, rel_err, gating)

    def status_label(self) -> str:
        if self.status == "PASS" and self.pass_branch:
            return f"PASS({self.pass_branch})"
        return self.status


@dataclass
class FunctionResult:
    name: str
    n_fixtures: int = 0
    status: str = "PASS"
    max_rel_err: float = 0.0
    outputs: list = field(default_factory=list)
    shape_failures: list = field(default_factory=list)
    plot_b64: str = ""


# ==========================================================================
# error arithmetic (NaN/Inf-aware)
# ==========================================================================
def real_errors(ref: np.ndarray, cand: np.ndarray):
    """Element-wise absolute and relative error for real arrays.

    NaN==NaN and same-signed Inf==Inf are treated as zero error; a NaN/Inf on
    only one side is treated as infinite error (auto-fail).
    """
    ref = np.asarray(ref, dtype=float).ravel()
    cand = np.asarray(cand, dtype=float).ravel()
    with np.errstate(invalid="ignore", divide="ignore"):
        diff = cand - ref
        abs_err = np.abs(diff)
        denom = np.abs(ref)
        rel_err = np.where(denom > 0, abs_err / denom,
                           np.where(abs_err == 0, 0.0, np.inf))
        both_nan = np.isnan(ref) & np.isnan(cand)
        one_nan = np.isnan(ref) ^ np.isnan(cand)
        both_inf = (np.isinf(ref) & np.isinf(cand)
                    & (np.sign(ref) == np.sign(cand)))
        abs_err = np.where(both_nan | both_inf, 0.0, abs_err)
        rel_err = np.where(both_nan | both_inf, 0.0, rel_err)
        abs_err = np.where(one_nan, np.inf, abs_err)
        rel_err = np.where(one_nan, np.inf, rel_err)
    return abs_err, rel_err


def summarize(abs_err, rel_err, ref, atol, rtol, gate):
    """Reduce per-element errors to a summary dict.

    Keys: max_abs, max_rel, rel_pass_all, abs_pass_all, n_fail,
          worst_rel_idx, worst_abs_idx.

    ``max_rel`` (the headline) is over **magnitude-significant** elements only
    (|ref| >= max(atol, 1e-6*peak)); values at the numerical noise floor pass on
    the absolute tolerance and their relative error is meaningless. Pass/fail
    and the rel_pass_all/abs_pass_all branch flags use ALL gating elements.
    """
    gi = np.where(gate)[0]
    if gi.size == 0:
        return dict(max_abs=0.0, max_rel=0.0, rel_pass_all=True,
                    abs_pass_all=True, n_fail=0, worst_rel_idx=None,
                    worst_abs_idx=None)
    ga = abs_err[gi]
    gr = rel_err[gi]
    pmask = (ga <= atol) | (gr <= rtol)
    fail_idx = gi[~pmask]
    n_fail = int(fail_idx.size)

    fin_abs = ga[np.isfinite(ga)]
    max_abs = float(np.max(fin_abs)) if fin_abs.size else float("inf")
    rel_pass_all = bool(np.all(gr <= rtol))   # nan/inf -> False
    abs_pass_all = bool(np.all(ga <= atol))

    aref = np.abs(ref)
    fin_ref = aref[gi][np.isfinite(aref[gi])]
    peak = float(np.max(fin_ref)) if fin_ref.size else 0.0
    sig_floor = max(atol, 1e-6 * peak)
    sig = gi[aref[gi] >= sig_floor]
    sig_rel = rel_err[sig][np.isfinite(rel_err[sig])] if sig.size else np.array([])
    max_rel = float(np.max(sig_rel)) if sig_rel.size else 0.0

    # worst by relative (fails first, else significant elements)
    if n_fail:
        rr = np.where(np.isfinite(rel_err[fail_idx]), rel_err[fail_idx], np.inf)
        worst_rel_idx = int(fail_idx[int(np.argmax(rr))])
    elif sig.size:
        rr = np.where(np.isfinite(rel_err[sig]), rel_err[sig], -1.0)
        worst_rel_idx = int(sig[int(np.argmax(rr))])
    else:
        worst_rel_idx = int(gi[int(np.argmax(ga))])
    # worst by absolute (over all gating)
    worst_abs_idx = int(gi[int(np.argmax(ga))])

    return dict(max_abs=max_abs, max_rel=max_rel, rel_pass_all=rel_pass_all,
                abs_pass_all=abs_pass_all, n_fail=n_fail,
                worst_rel_idx=worst_rel_idx, worst_abs_idx=worst_abs_idx)


def _pass_branch(rel_pass_all: bool, abs_pass_all: bool) -> str:
    if rel_pass_all and abs_pass_all:
        return "both"
    if rel_pass_all:
        return "rel"
    if abs_pass_all:
        return "abs"
    return "mixed"


# ==========================================================================
# helpers to normalize loadmat output
# ==========================================================================
def _to_str_list(arr) -> list:
    a = np.atleast_1d(np.asarray(arr, dtype=object))
    out = []
    for v in a.ravel():
        if isinstance(v, np.ndarray):
            v = v.item() if v.size == 1 else "".join(map(str, v.ravel()))
        out.append(str(v).strip())
    return out


def _obj_list(arr, n: int) -> list:
    a = np.asarray(arr, dtype=object).ravel()
    if a.size == n:
        return list(a)
    if n == 1:
        return [np.asarray(arr)]
    return list(a)


# ==========================================================================
# per-scalar-output comparison
# ==========================================================================
def _scalar_output_stat(name, ids, ref_col, py_col, tol_spec,
                        scattering, fix_nonscattering) -> OutputStat:
    ref_col = np.asarray(ref_col, dtype=float)
    py_col = np.asarray(py_col, dtype=float)
    abs_err, rel_err = real_errors(ref_col, py_col)
    atol = float(tol_spec.get("max_abs_err", 0.0))
    rtol = float(tol_spec.get("max_rel_err", 0.0))
    is_info = tol_spec.get("non_scattering") == "info"
    n = len(ref_col)

    if is_info:
        gate = scattering
        nongate = ~scattering
    else:
        gate = np.ones(n, dtype=bool)
        nongate = np.zeros(n, dtype=bool)

    st = OutputStat(name=name, rtol=rtol, atol=atol,
                    justification=tol_spec.get("justification", ""))
    st.n_gating = int(np.sum(gate))
    n_nongate = int(np.sum(nongate))
    if fix_nonscattering:
        st.n_deviation = n_nongate
    else:
        st.n_info = n_nongate

    s = summarize(abs_err, rel_err, ref_col, atol, rtol, gate)
    st.max_abs_err = s["max_abs"]
    st.max_rel_err = s["max_rel"]
    st.n_fail = s["n_fail"]
    if s["worst_rel_idx"] is not None:
        wr = s["worst_rel_idx"]
        st.worst_rel_id = ids[wr]
        st.worst_rel_ref = float(ref_col[wr])
        st.worst_rel_py = float(py_col[wr])
        wa = s["worst_abs_idx"]
        st.worst_abs_id = ids[wa]
        st.worst_abs_ref = float(ref_col[wa])
        st.worst_abs_py = float(py_col[wa])
    st.series = [(ids[i], float(rel_err[i]) if np.isfinite(rel_err[i]) else np.nan,
                  bool(gate[i])) for i in range(n)]

    if st.n_fail > 0:
        st.status = "FAIL"
    elif st.n_gating == 0:
        st.status = "DEVIATION" if (st.n_deviation and fix_nonscattering) else "INFO"
    else:
        st.status = "PASS"
        st.pass_branch = _pass_branch(s["rel_pass_all"], s["abs_pass_all"])
    return st


# ==========================================================================
# mie
# ==========================================================================
MIE_OUTPUTS = ["real_m", "imag_m", "x", "qext", "qsca", "qabs", "qb",
               "asy", "qratio"]


def compare_mie(ref_dir, tol, floor, fix_nonscattering):
    d = sio.loadmat(os.path.join(ref_dir, "ref_mie.mat"), squeeze_me=True)
    ids = _to_str_list(d["ids"])
    m = np.atleast_1d(d["m"]).astype(complex)
    x = np.atleast_1d(d["x"]).astype(float)
    ref_res = np.atleast_2d(d["results"]).astype(float)
    n = len(ids)

    py_res = np.empty((n, 9), dtype=float)
    for k in range(n):
        try:
            py_res[k, :] = mie(complex(m[k]), float(x[k]),
                               fix_nonscattering=fix_nonscattering)
        except Exception:
            py_res[k, :] = np.nan

    scattering = ref_res[:, 4] >= floor
    fr = FunctionResult(name="mie", n_fixtures=n)
    specs = tol["functions"]["mie"]["outputs"]
    for j, nm in enumerate(MIE_OUTPUTS):
        fr.outputs.append(_scalar_output_stat(
            nm, ids, ref_res[:, j], py_res[:, j], specs[nm],
            scattering, fix_nonscattering))
    _finalize(fr)
    # x==0 branch exact-equality check (TASK 3)
    fr.x0_check = _check_x0_exact(ids, ref_res, py_res)
    # raw data for aggregate figures (TASK 1): efficiency columns 3..8
    cols = slice(3, 9)
    fr.raw = {"ref": ref_res[:, cols].ravel(), "py": py_res[:, cols].ravel(),
              "x": x, "rem": np.real(m), "ref_res": ref_res, "py_res": py_res}
    return fr


def _check_x0_exact(ids, ref_res, py_res):
    """Assert the x==0 branch returns the exact special row bit-for-bit."""
    for i, fid in enumerate(ids):
        if "x0" in fid or ref_res[i, 2] == 0.0:  # slot 2 = x, ==0
            exact = bool(np.array_equal(ref_res[i, :], py_res[i, :]))
            return dict(fixture=fid, present=True, exact=exact,
                        ref=ref_res[i, :].tolist(), py=py_res[i, :].tolist())
    return dict(fixture=None, present=False, exact=False, ref=[], py=[])


# ==========================================================================
# getMieScatter
# ==========================================================================
def compare_getmiescatter(ref_dir, tol, floor, fix_nonscattering):
    d = sio.loadmat(os.path.join(ref_dir, "ref_getMieScatter.mat"),
                    squeeze_me=True)
    ids = _to_str_list(d["ids"])
    lam = np.atleast_1d(d["lambda"]).astype(float)
    dia = np.atleast_1d(d["dia"]).astype(float)
    fv = np.atleast_1d(d["fv"]).astype(float)
    npar = np.atleast_1d(d["npar"]).astype(complex)
    nmed = np.atleast_1d(d["nmed"]).astype(complex)
    nmed = np.real_if_close(nmed).astype(float)
    ref_res = np.atleast_2d(d["results"]).astype(float)
    n = len(ids)

    py_res = np.empty((n, 3), dtype=float)
    qsca = np.empty(n, dtype=float)
    for k in range(n):
        try:
            py_res[k, :] = get_mie_scatter(float(lam[k]), float(dia[k]),
                                           float(fv[k]), complex(npar[k]),
                                           float(nmed[k]),
                                           fix_nonscattering=fix_nonscattering)
            mm = complex(npar[k]) / float(nmed[k])
            xx = np.pi * float(dia[k]) / (float(lam[k]) / float(nmed[k]))
            qsca[k] = mie(mm, float(xx))[4]
        except Exception:
            py_res[k, :] = np.nan
            qsca[k] = np.nan
    scattering = qsca >= floor

    fr = FunctionResult(name="getMieScatter", n_fixtures=n)
    specs = tol["functions"]["getMieScatter"]["outputs"]
    for j, nm in enumerate(["mus", "g", "musp"]):
        fr.outputs.append(_scalar_output_stat(
            nm, ids, ref_res[:, j], py_res[:, j], specs[nm],
            scattering, fix_nonscattering))
    _finalize(fr)
    fr.raw = {"ref": ref_res.ravel(), "py": py_res.ravel()}
    return fr


# ==========================================================================
# mie_abcd (complex 4 x nmax matrices)
# ==========================================================================
def compare_mie_abcd(ref_dir, tol, fix_nonscattering):
    d = sio.loadmat(os.path.join(ref_dir, "ref_mie_abcd.mat"), squeeze_me=True)
    ids = _to_str_list(d["ids"])
    m = np.atleast_1d(d["m"]).astype(complex)
    x = np.atleast_1d(d["x"]).astype(float)
    n = len(ids)
    coeffs = _obj_list(d["coeffs"], n)
    row_names = ["an", "bn", "cn", "dn"]

    specs = tol["functions"]["mie_abcd"]["outputs"]
    parts = {}
    for key in ("coeff_re", "coeff_im", "coeff_abs"):
        parts[key] = OutputStat(name=key,
                                rtol=float(specs[key]["max_rel_err"]),
                                atol=float(specs[key]["max_abs_err"]),
                                justification=specs[key]["justification"])
        parts[key].n_gating = n
        parts[key]._relall = True   # accumulate rel_pass_all / abs_pass_all
        parts[key]._absall = True
        parts[key]._wabs = -1.0     # running worst-abs magnitude
        parts[key]._wrel = -1.0     # running worst-rel magnitude

    fr = FunctionResult(name="mie_abcd", n_fixtures=n)
    raw_ref, raw_py = [], []   # subsampled coeff values for the scatter figure
    for k in range(n):
        ref_c = np.asarray(coeffs[k])
        try:
            py_c = mie_abcd(complex(m[k]), float(x[k]))
        except Exception as exc:
            fr.shape_failures.append((ids[k], f"python raised: {exc}"))
            for st in parts.values():
                st.n_fail += 1
            continue
        if ref_c.shape != py_c.shape:
            fr.shape_failures.append(
                (ids[k], f"shape/nmax mismatch: reference {ref_c.shape} vs "
                 f"python {py_c.shape} (risk R1 rounding of nmax)"))
            for st in parts.values():
                st.n_fail += 1
            continue

        for key, ref_part, py_part in (
                ("coeff_re", np.real(ref_c), np.real(py_c)),
                ("coeff_im", np.imag(ref_c), np.imag(py_c)),
                ("coeff_abs", np.abs(ref_c), np.abs(py_c))):
            st = parts[key]
            rf = np.asarray(ref_part, dtype=float).ravel()
            pf = np.asarray(py_part, dtype=float).ravel()
            abs_err, rel_err = real_errors(ref_part, py_part)
            gate = np.ones(rf.size, dtype=bool)
            s = summarize(abs_err, rel_err, rf, st.atol, st.rtol, gate)
            st.n_fail += s["n_fail"]
            st._relall = st._relall and s["rel_pass_all"]
            st._absall = st._absall and s["abs_pass_all"]
            st.max_abs_err = max(st.max_abs_err, s["max_abs"])
            if s["max_rel"] > st._wrel:
                st._wrel = s["max_rel"]
                st.max_rel_err = s["max_rel"]
                wr = s["worst_rel_idx"]
                row, col = np.unravel_index(wr, ref_part.shape)
                st.worst_rel_id = ids[k]
                st.worst_rel_loc = f"{row_names[row]}, n={col + 1}"
                st.worst_rel_ref = float(rf[wr])
                st.worst_rel_py = float(pf[wr])
            if s["max_abs"] > st._wabs:
                st._wabs = s["max_abs"]
                wa = s["worst_abs_idx"]
                row, col = np.unravel_index(wa, ref_part.shape)
                st.worst_abs_id = ids[k]
                st.worst_abs_loc = f"{row_names[row]}, n={col + 1}"
                st.worst_abs_ref = float(rf[wa])
                st.worst_abs_py = float(pf[wa])
            st.series.append((ids[k], s["max_rel"] if s["max_rel"] > 0 else np.nan,
                              True))
        # subsample this fixture's coefficients (re & im) for the scatter figure
        step = max(1, ref_c.size // 8)
        raw_ref.append(np.real(ref_c).ravel()[::step])
        raw_ref.append(np.imag(ref_c).ravel()[::step])
        raw_py.append(np.real(py_c).ravel()[::step])
        raw_py.append(np.imag(py_c).ravel()[::step])

    for st in parts.values():
        if st.n_fail > 0:
            st.status = "FAIL"
        else:
            st.status = "PASS"
            st.pass_branch = _pass_branch(st._relall, st._absall)
        fr.outputs.append(st)
    _finalize(fr)
    fr.raw = {"ref": (np.concatenate(raw_ref) if raw_ref else np.array([])),
              "py": (np.concatenate(raw_py) if raw_py else np.array([]))}
    return fr


def _finalize(fr: FunctionResult) -> None:
    gating_rel = [o.max_rel_err for o in fr.outputs
                  if o.status not in ("INFO", "DEVIATION")
                  and np.isfinite(o.max_rel_err)]
    fr.max_rel_err = max(gating_rel) if gating_rel else 0.0
    any_fail = any(o.status == "FAIL" for o in fr.outputs) or bool(fr.shape_failures)
    fr.status = "FAIL" if any_fail else "PASS"


# ==========================================================================
# scenario coverage matrix (TASK 2)
# ==========================================================================
def compute_coverage(ref_dir, floor):
    dm = sio.loadmat(os.path.join(ref_dir, "ref_mie.mat"), squeeze_me=True)
    mx = np.atleast_1d(dm["x"]).astype(float)
    mm = np.atleast_1d(dm["m"]).astype(complex)
    dg = sio.loadmat(os.path.join(ref_dir, "ref_getMieScatter.mat"),
                     squeeze_me=True)
    gnmed = np.real(np.atleast_1d(dg["nmed"]).astype(complex))
    gnpar = np.atleast_1d(dg["npar"]).astype(complex)
    gimag = np.abs(np.imag(gnpar))

    scenarios = [
        ("demoMie air (nmed=1, water sphere)",
         int(np.sum(np.abs(gnmed - 1.0) < 1e-6)),
         "atmospheric case: sphere in air"),
        ("demoMie-2009 tissue (nmed=1.33, dia up to 10 um)",
         int(np.sum(np.abs(gnmed - 1.33) < 1e-6)),
         "sphere in water medium"),
        ("Docstring polystyrene-in-water (npar 1.57)",
         int(np.sum((np.abs(np.real(gnpar) - 1.57) < 0.02) & (np.abs(gnmed - 1.33) < 1e-6))),
         "getMieScatter documented example"),
        ("Absorbing particles Im(npar) > 0",
         int(np.sum(gimag > 0)) + int(np.sum(np.abs(np.imag(mm)) > 0)),
         "complex-argument Bessel (risk R2)"),
        ("Size parameter 0.05 <= x <= 50",
         int(np.sum((mx >= 0.05) & (mx <= 50))),
         "original envelope"),
        ("Size parameter 50 < x <= 150 (extended)",
         int(np.sum((mx > 50) & (mx <= 150))),
         "extended envelope, large spheres"),
        ("Degenerate m=1 (non-scattering)",
         int(np.sum(np.abs(mm - 1.0) < 1e-12)),
         "qsca underflow, NaN anisotropy (R8)"),
        ("x == 0 singularity branch",
         int(np.sum(mx == 0.0)),
         "special-case return row (R9)"),
    ]
    return [dict(name=nm, count=c, covered=(c > 0), note=note)
            for (nm, c, note) in scenarios]


def compute_branch_map(mie_fr):
    x0 = getattr(mie_fr, "x0_check", {})
    return [
        dict(branch="x == 0", condition="size parameter exactly zero",
             behavior="returns [re(m) im(m) 0 0 0 0 0 0 1.5] (hard-coded 1.5)",
             status=("VERIFIED (exact)" if x0.get("exact") else
                     ("FAIL" if x0.get("present") else "NOT COVERED")),
             fixtures=str(x0.get("fixture") or "-")),
        dict(branch="x > 0", condition="normal physical size parameter",
             behavior="full Mie computation via mie_abcd",
             status="VERIFIED", fixtures="all other fixtures"),
        dict(branch="x < 0", condition="negative (unphysical) size parameter",
             behavior="neither branch runs -> MATLAB errors "
                      "(no return value); port raises ValueError",
             status="OUT OF DOMAIN (not verified; matches original by erroring)",
             fixtures="none (excluded: x = pi*dia*nmed/lambda > 0 always)"),
    ]


# ==========================================================================
# residual plot
# ==========================================================================
def make_residual_plot(fr: FunctionResult) -> str:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return ""
    outs = [o for o in fr.outputs if o.series and o.status not in ("INFO", "DEVIATION")]
    if not outs:
        outs = [o for o in fr.outputs if o.series]
    if not outs:
        return ""
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    for o in outs:
        ys = [r for (_id, r, g) in o.series if g and np.isfinite(r) and r > 0]
        if ys:
            ax.semilogy(range(len(ys)), ys, ".", markersize=4, label=o.name)
    rtols = [o.rtol for o in outs if o.rtol > 0]
    if rtols:
        ax.axhline(min(rtols), color="crimson", ls="--", lw=1,
                   label=f"tol {min(rtols):.0e}")
    ax.set_xlabel("fixture index")
    ax.set_ylabel("relative error")
    ax.set_title(f"{fr.name}: per-fixture relative error")
    ax.legend(fontsize=7, ncol=3, loc="upper right")
    ax.grid(True, which="both", alpha=0.25)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


# ==========================================================================
# scope extraction
# ==========================================================================
def extract_scope(notes_path, tol):
    ranges_md = ""
    try:
        with open(notes_path, encoding="utf-8") as fh:
            text = fh.read()
        i = text.find("### 5.4")
        if i >= 0:
            j = text.find("### 5.5", i)
            block = text[i:j if j > 0 else i + 2000]
            rows = [ln for ln in block.splitlines() if ln.strip().startswith("|")]
            ranges_md = "\n".join(rows)
    except OSError:
        pass
    divergences = []
    for fname, fspec in tol.get("functions", {}).items():
        for oname, ospec in fspec.get("outputs", {}).items():
            if ospec.get("non_scattering") == "info":
                divergences.append(
                    f"{fname}.{oname}: non-gating when scattering vanishes "
                    f"(ref qsca < {tol.get('non_scattering_qsca_floor')}); "
                    f"{ospec.get('justification','')}")
    return {"ranges_md": ranges_md, "divergences": divergences}


# ==========================================================================
# orchestration
# ==========================================================================
def run(ref_dir, tol_path, notes_path, fix_nonscattering=False):
    with open(tol_path, encoding="utf-8") as fh:
        tol = yaml.safe_load(fh)
    floor = float(tol.get("non_scattering_qsca_floor", 1e-20))

    mie_abcd_fr = compare_mie_abcd(ref_dir, tol, fix_nonscattering)
    mie_fr = compare_mie(ref_dir, tol, floor, fix_nonscattering)
    gms_fr = compare_getmiescatter(ref_dir, tol, floor, fix_nonscattering)
    functions = [mie_abcd_fr, mie_fr, gms_fr]
    for fr in functions:
        fr.plot_b64 = make_residual_plot(fr)

    # pass/fail counted per output-status (verdict-relevant); info/deviation
    # counted per non-gating fixture instance (informational).
    n_pass = sum(o.status == "PASS" for fr in functions for o in fr.outputs)
    n_fail = sum(o.status in ("FAIL",) for fr in functions for o in fr.outputs)
    n_info = sum(o.n_info for fr in functions for o in fr.outputs)
    n_dev = sum(o.n_deviation for fr in functions for o in fr.outputs)
    overall = "PASSED" if all(fr.status == "PASS" for fr in functions) else "FAILED"

    env = {}
    env_path = os.path.join(ref_dir, "env.json")
    if os.path.exists(env_path):
        try:
            import json
            with open(env_path, encoding="utf-8") as fh:
                env = json.load(fh)
        except Exception:
            env = {}
    manifest = {}
    man_path = os.path.join(_ROOT, "fixtures", "manifest.json")
    if os.path.exists(man_path):
        try:
            import json
            with open(man_path, encoding="utf-8") as fh:
                manifest = json.load(fh)
        except Exception:
            manifest = {}

    total_fixtures = sum(fr.n_fixtures for fr in functions)

    # aggregate convergence figures (TASK 1)
    from harness import plots
    rtols = sorted({float(os_["max_rel_err"])
                    for f in tol.get("functions", {}).values()
                    for os_ in f.get("outputs", {}).values()
                    if float(os_.get("max_rel_err", 0)) > 0})
    figs_dir = os.path.join(_ROOT, "reports", "figures")
    date = _dt.datetime.now().strftime("%Y-%m-%d")
    figures = plots.build_all(functions, rtols, _read_version(), date, figs_dir)

    return {
        "overall": overall,
        "version": _read_version(),
        "generated": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "fix_nonscattering": fix_nonscattering,
        "engine_env": env,
        "manifest": {"seed": manifest.get("seed"),
                     "sha256": manifest.get("sha256", {}),
                     "ranges": manifest.get("ranges", {})},
        "python_env": {"python": sys.version.split()[0],
                       "numpy": np.__version__, "scipy": scipy.__version__},
        "counts": {"pass": n_pass, "fail": n_fail, "info": n_info,
                   "deviation": n_dev,
                   "total": n_pass + n_fail + n_info + n_dev,
                   "fixtures": total_fixtures},
        "functions": functions,
        "figures": figures,
        "coverage": compute_coverage(ref_dir, floor),
        "branch_map": compute_branch_map(mie_fr),
        "scope": extract_scope(notes_path, tol),
    }


def _read_version() -> str:
    """Report version, read from the VERSION file (default 1.0.0)."""
    try:
        with open(os.path.join(_ROOT, "VERSION"), encoding="utf-8") as fh:
            return fh.read().strip() or "1.0.0"
    except OSError:
        return "1.0.0"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Mie MATLAB->Python verification")
    ap.add_argument("--ref-dir", default=os.path.join(_ROOT, "reference_outputs"))
    ap.add_argument("--tol", default=os.path.join(_HERE, "tolerances.yaml"))
    ap.add_argument("--notes", default=os.path.join(_ROOT, "docs", "VERIFICATION_NOTES.md"))
    ap.add_argument("--html", default=os.path.join(_ROOT, "report.html"))
    ap.add_argument("--md", default=os.path.join(_ROOT, "reports", "verification_report.md"))
    ap.add_argument("--fix-nonscattering", action="store_true",
                    help="run the port with the F2 fix (finite anisotropy at "
                         "m=1); affected rows are reported as DEVIATION")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.ref_dir):
        sys.stderr.write(
            f"ERROR: reference dir '{args.ref_dir}' not found. "
            "Run run_reference.m (MATLAB/Octave) first.\n")
        return 2

    data = run(args.ref_dir, args.tol, args.notes, args.fix_nonscattering)

    from harness import report
    report.write_html(data, args.html)
    report.write_md(data, args.md)

    # Keep the reports/v2/ archive mirror in sync with the live top-level
    # report so it can never drift into a stale/incorrect copy (v1 stays
    # frozen on purpose as the pre-review-fixes historical snapshot).
    if os.path.abspath(args.html) == os.path.join(_ROOT, "report.html"):
        v2_dir = os.path.join(_ROOT, "reports", "v2")
        os.makedirs(v2_dir, exist_ok=True)
        shutil.copyfile(args.html, os.path.join(v2_dir, "report.html"))
        shutil.copyfile(args.md, os.path.join(v2_dir, "verification_report.md"))

    c = data["counts"]
    print(f"[{data['overall']}]  pass={c['pass']} fail={c['fail']} "
          f"info={c['info']} deviation={c['deviation']}  ->  {args.html}")
    return 0 if data["overall"] == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
