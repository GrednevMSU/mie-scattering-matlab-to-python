"""plots.py — aggregate convergence figures for the Mie verification (TASK 1).

Three self-explanatory figures, each rendered to a base64 PNG (for embedding in
report.html) and written to reports/figures/ as a standalone file suitable for
sharing on its own:

  1. reference_vs_python   MATLAB reference vs Python output, every value, y=x
  2. error_histogram       distribution of relative errors with tolerance lines
  3. error_heatmap         max relative error over the (x, Re(m)) plane for mie

All figures carry a title, axis labels with units, and a footer stamped with the
report version and date so they remain self-describing when shared standalone.
"""
from __future__ import annotations

import base64
import io
import os

import numpy as np

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    _HAVE_MPL = True
except Exception:                                    # pragma: no cover
    _HAVE_MPL = False


def _footer(fig, version, date):
    fig.text(0.99, 0.01,
             f"Mie MATLAB→Python verification {version} · {date}",
             ha="right", va="bottom", fontsize=7, color="#888")


def _finish(fig, name, figures_dir):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight")
    if figures_dir:
        os.makedirs(figures_dir, exist_ok=True)
        fig.savefig(os.path.join(figures_dir, f"{name}.png"), dpi=130,
                    bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _rel_err(ref, py):
    ref = np.asarray(ref, float)
    py = np.asarray(py, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        denom = np.abs(ref)
        rel = np.where(denom > 0, np.abs(py - ref) / denom, np.nan)
    return rel


# --------------------------------------------------------------------------
def scatter_ref_vs_py(ref, py, version, date, figures_dir=None):
    ref = np.asarray(ref, float)
    py = np.asarray(py, float)
    good = np.isfinite(ref) & np.isfinite(py)
    ref, py = ref[good], py[good]
    n = ref.size
    rel = _rel_err(ref, py)
    max_rel = float(np.nanmax(rel)) if n else 0.0

    # subsample for a legible cloud
    if n > 12000:
        idx = np.random.default_rng(0).choice(n, 12000, replace=False)
        rs, ps = ref[idx], py[idx]
    else:
        rs, ps = ref, py

    fig, ax = plt.subplots(figsize=(7.6, 6.4))
    ax.scatter(rs, ps, s=4, alpha=0.35, color="#1f77b4", linewidths=0)
    lim = max(np.max(np.abs(rs)), np.max(np.abs(ps))) if rs.size else 1.0
    line = np.array([-lim, lim])
    ax.plot(line, line, color="crimson", lw=1, label="y = x (perfect agreement)")
    ax.set_xscale("symlog", linthresh=1e-6)
    ax.set_yscale("symlog", linthresh=1e-6)
    # Sparse decade-only ticks (every 3rd decade) — dense symlog ticks
    # otherwise collide into unreadable text on the shared +/- log axis.
    loc = matplotlib.ticker.SymmetricalLogLocator(linthresh=1e-6, base=10, subs=[1.0])
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(loc)
        axis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xticks(ax.get_xticks()[::3])
    ax.tick_params(axis="x", labelrotation=45, labelsize=8)
    ax.tick_params(axis="y", labelsize=8)
    for lbl in ax.get_xticklabels():
        lbl.set_ha("right")
    ax.set_xlabel("MATLAB reference value")
    ax.set_ylabel("Python port value")
    ax.set_title("MATLAB reference vs Python port\n"
                 "(all Mie outputs & coefficients, every fixture)")
    ax.legend(loc="upper left", fontsize=8)
    ax.grid(True, which="major", alpha=0.25)
    ax.text(0.02, 0.02,
            f"N = {n:,} values\nmax relative deviation = {max_rel:.2e}",
            transform=ax.transAxes, fontsize=8, va="bottom",
            bbox=dict(boxstyle="round", fc="white", ec="#ccc", alpha=0.85))
    _footer(fig, version, date)
    return _finish(fig, "reference_vs_python", figures_dir)


# --------------------------------------------------------------------------
def error_histogram(rel_errs, tolerances, version, date, figures_dir=None):
    rel = np.asarray(rel_errs, float)
    rel = rel[np.isfinite(rel) & (rel > 0)]
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    if rel.size:
        logs = np.log10(rel)
        ax.hist(logs, bins=60, color="#4c9f70", edgecolor="white", linewidth=0.3)
    for t in sorted(set(tolerances)):
        if t > 0:
            ax.axvline(np.log10(t), color="crimson", ls="--", lw=1)
            ax.text(np.log10(t), ax.get_ylim()[1] * 0.92, f" tol {t:.0e}",
                    rotation=90, va="top", ha="right", fontsize=7,
                    color="crimson")
    ax.set_xlabel("relative error  (log$_{10}$)")
    ax.set_ylabel("number of values")
    ax.set_title("Distribution of MATLAB↔Python relative errors\n"
                 "(all gated numeric outputs)")
    ax.grid(True, axis="y", alpha=0.25)
    if rel.size:
        ax.text(0.02, 0.95,
                f"N = {rel.size:,}\nmedian = {np.median(rel):.1e}\n"
                f"max = {np.max(rel):.1e}",
                transform=ax.transAxes, fontsize=8, va="top",
                bbox=dict(boxstyle="round", fc="white", ec="#ccc", alpha=0.85))
    _footer(fig, version, date)
    return _finish(fig, "error_histogram", figures_dir)


# --------------------------------------------------------------------------
def error_heatmap(x, rem, rel, version, date, figures_dir=None):
    x = np.asarray(x, float)
    rem = np.asarray(rem, float)
    rel = np.asarray(rel, float)
    good = np.isfinite(x) & np.isfinite(rem) & np.isfinite(rel) & (x > 0)
    x, rem, rel = x[good], rem[good], rel[good]
    rel = np.where(rel <= 0, 1e-18, rel)

    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    if x.size:
        hb = ax.hexbin(x, rem, C=np.log10(rel), gridsize=24, xscale="log",
                       reduce_C_function=np.max, cmap="viridis", mincnt=1)
        cb = fig.colorbar(hb, ax=ax)
        cb.set_label("max relative error  (log$_{10}$)")
    ax.set_xlabel("size parameter  x = k·a  (dimensionless)")
    ax.set_ylabel("Re(m) = Re(npar / nmed)")
    ax.set_title("Error structure across the verified envelope\n"
                 "(mie: worst relative error per (x, Re m) cell)")
    _footer(fig, version, date)
    return _finish(fig, "error_heatmap", figures_dir)


# --------------------------------------------------------------------------
def build_all(functions, tolerances, version, date, figures_dir=None):
    """Assemble the three aggregate figures from the FunctionResult raw data."""
    if not _HAVE_MPL:
        return {}
    ref_all, py_all = [], []
    rel_all = []
    for fr in functions:
        raw = getattr(fr, "raw", None)
        if not raw:
            continue
        ref_all.append(np.asarray(raw["ref"], float))
        py_all.append(np.asarray(raw["py"], float))
        rel_all.append(_rel_err(raw["ref"], raw["py"]))
    ref_all = np.concatenate(ref_all) if ref_all else np.array([])
    py_all = np.concatenate(py_all) if py_all else np.array([])
    rel_all = np.concatenate(rel_all) if rel_all else np.array([])

    # heatmap data from the mie function raw
    hx = hr = hrel = np.array([])
    for fr in functions:
        if fr.name == "mie" and getattr(fr, "raw", None):
            r = fr.raw
            ref_res, py_res = r["ref_res"], r["py_res"]
            cols = slice(3, 9)
            rr = _rel_err(ref_res[:, cols], py_res[:, cols]).reshape(ref_res.shape[0], -1)
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                allnan = np.all(np.isnan(rr), axis=1)
                hrel = np.where(allnan, np.nan, np.nanmax(np.where(np.isnan(rr), -np.inf, rr), axis=1))
            hx, hr = r["x"], r["rem"]

    return {
        "scatter": scatter_ref_vs_py(ref_all, py_all, version, date, figures_dir),
        "histogram": error_histogram(rel_all, tolerances, version, date, figures_dir),
        "heatmap": error_heatmap(hx, hr, hrel, version, date, figures_dir),
    }
