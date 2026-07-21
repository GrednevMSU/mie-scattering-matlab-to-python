"""benchmark.py — honest single-machine timing of mie(), MATLAB vs Python.

Methodology (documented, no cherry-picking):
  * Representative size parameters x = 1, 10, 50, 100, 150 -> Bessel series
    length nmax ~ 4, 16, 67, 121, 173 (small -> large).
  * Python: timeit, best-of-N with a warmup call (reports the minimum, the
    standard practice for microbenchmarks — least contaminated by OS jitter).
  * MATLAB: timeit() (auto warmup + robust median), from bench/bench_matlab.m.
  * Same machine, same fixed input m = 1.4 + 0.01i.
  * Results VARY with hardware, BLAS, and load; absolute numbers are indicative.

Outputs: prints a table, writes docs/BENCHMARK.md and bench/figures/benchmark.png.
Run MATLAB timings first (optional):  matlab -batch "bench_matlab" / octave ...
"""
from __future__ import annotations

import json
import os
import platform
import sys
import timeit

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from mie_py import mie  # noqa: E402

XS = [1, 10, 50, 100, 150]
M = 1.4 + 0.01j
BEST_OF = 7
INNER = 2000


def _matlab_round(x):
    return int(np.floor(2 + x + 4 * x ** (1 / 3) + 0.5))


def time_python():
    rows = []
    for x in XS:
        stmt = lambda: mie(M, float(x))  # noqa: E731
        stmt()  # warmup
        # best-of-N of the per-call time (seconds -> microseconds)
        best = min(timeit.repeat(stmt, number=INNER, repeat=BEST_OF)) / INNER
        rows.append({"x": x, "nmax": _matlab_round(x), "time_us": best * 1e6})
    return rows


def load_matlab():
    p = os.path.join(_HERE, "matlab_timing.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    return None


def cpu_name():
    if platform.system() == "Darwin":
        try:
            import subprocess
            return subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
        except Exception:
            pass
    return platform.processor() or platform.machine()


def make_chart(py_rows, mat):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return None
    x = np.arange(len(XS))
    py = [r["time_us"] for r in py_rows]
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    w = 0.38
    ax.bar(x - (w / 2 if mat else 0), py, w if mat else 0.6,
           label="Python (numpy/scipy)", color="#4c78a8")
    if mat:
        ax.bar(x + w / 2, mat["time_us"], w,
               label=f"{mat['engine']} {mat['version']}", color="#e45756")
    ax.set_xticks(x)
    ax.set_xticklabels([f"x={r['x']}\nnmax={r['nmax']}" for r in py_rows])
    ax.set_ylabel("time per mie() call  [µs]")
    ax.set_title("mie() single-call time vs Bessel series length")
    ax.legend()
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    figdir = os.path.join(_HERE, "figures")
    os.makedirs(figdir, exist_ok=True)
    fig.savefig(os.path.join(figdir, "benchmark.png"), dpi=130)
    plt.close(fig)
    # relative to docs/BENCHMARK.md, where this link is embedded
    return os.path.join("..", "bench", "figures", "benchmark.png")


def write_md(py_rows, mat, chart_rel):
    import scipy
    lines = []
    lines.append("# Benchmark — `mie()` timing (MATLAB vs Python)\n")
    lines.append("Single-machine, single-call timing of the core `mie()` routine "
                 "across representative Bessel series lengths. **Honest numbers: "
                 "read the methodology and caveats.**\n")
    lines.append("## Environment\n")
    lines.append(f"- Machine: {cpu_name()} ({platform.platform()})")
    lines.append(f"- Python: {platform.python_version()}, "
                 f"numpy {np.__version__}, scipy {scipy.__version__}")
    if mat:
        lines.append(f"- Reference engine: {mat['engine']} {mat['version']} "
                     f"({mat.get('computer','')})")
    else:
        lines.append("- Reference engine: MATLAB timings not run "
                     "(`bench/matlab_timing.json` absent) — Python-only table.")
    lines.append("")
    lines.append("## Methodology\n")
    lines.append(f"- Python: `timeit`, best of {BEST_OF} runs of {INNER} calls "
                 "each, with a warmup; the minimum per-call time is reported "
                 "(standard for microbenchmarks).")
    lines.append("- MATLAB: `timeit()` (built-in warmup + robust estimate).")
    lines.append(f"- Fixed input `m = {M}`, size parameters "
                 f"x = {', '.join(map(str, XS))}.")
    lines.append("- Results **vary** with CPU, BLAS/LAPACK build, and system "
                 "load. Treat absolute values as indicative, ratios as more "
                 "stable.\n")
    lines.append("## Results\n")
    if mat:
        lines.append("| x | nmax | Python [µs] | "
                     f"{mat['engine']} [µs] | ratio (py / matlab) |")
        lines.append("|---|---|---|---|---|")
        for r, mt in zip(py_rows, mat["time_us"]):
            ratio = r["time_us"] / mt if mt else float("nan")
            lines.append(f"| {r['x']} | {r['nmax']} | {r['time_us']:.1f} | "
                         f"{mt:.1f} | {ratio:.2f}× |")
    else:
        lines.append("| x | nmax | Python [µs] |")
        lines.append("|---|---|---|")
        for r in py_rows:
            lines.append(f"| {r['x']} | {r['nmax']} | {r['time_us']:.1f} |")
    lines.append("")
    if chart_rel:
        lines.append(f"![benchmark]({chart_rel})\n")
    lines.append("## Interpretation\n")
    if mat:
        ratios = [r["time_us"] / mt for r, mt in zip(py_rows, mat["time_us"]) if mt]
        gm = float(np.exp(np.mean(np.log(ratios)))) if ratios else float("nan")
        faster = "faster" if gm < 1 else "slower"
        lines.append(f"- Across these sizes the Python port is on average "
                     f"**{gm:.2f}× the MATLAB time** (i.e. {abs(gm-1)*100:.0f}% "
                     f"{faster}). This is a per-call latency comparison of a "
                     f"scalar routine; neither implementation is vectorized "
                     f"across many particles here.")
    lines.append("- The Python port is already vectorized over Bessel orders "
                 "(numpy array ops), matching the original MATLAB structure; no "
                 "hand-tuned acceleration was added. For batch workloads, "
                 "vectorizing `mie()` over many `x` at once would help both "
                 "sides and is left as documented future work.")
    lines.append("- The point of this project is **numerical equivalence**, not "
                 "speed; timing is provided for transparency.")
    with open(os.path.join(_ROOT, "docs", "BENCHMARK.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main():
    print("timing Python mie() ...")
    py_rows = time_python()
    mat = load_matlab()
    chart_rel = make_chart(py_rows, mat)
    write_md(py_rows, mat, chart_rel)
    print(f"{'x':>4} {'nmax':>5} {'py[us]':>9}" +
          ("  {:>9}  ratio".format(mat["engine"]) if mat else ""))
    for i, r in enumerate(py_rows):
        line = f"{r['x']:>4} {r['nmax']:>5} {r['time_us']:>9.1f}"
        if mat:
            mt = mat["time_us"][i]
            line += f"  {mt:>9.1f}  {r['time_us']/mt:.2f}x"
        print(line)
    print("wrote docs/BENCHMARK.md" + (f" + {chart_rel}" if chart_rel else ""))


if __name__ == "__main__":
    main()
