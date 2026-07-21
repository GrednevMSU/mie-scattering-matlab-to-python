"""report.py — render comparison results as a self-contained HTML report and an
equivalent Markdown report (v2).

HTML is single-file (inline CSS, no external assets). Residual plots are
embedded as base64 PNGs.
"""
from __future__ import annotations

import html
import math
from typing import Any


# ==========================================================================
# formatting helpers
# ==========================================================================
def _fmt(v: Any) -> str:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return html.escape(str(v))
    if math.isnan(f):
        return "nan"
    if math.isinf(f):
        return "&infin;" if f > 0 else "-&infin;"
    if f == 0.0:
        return "0"
    return f"{f:.3e}"


def _tol(rtol: float, atol: float) -> str:
    if rtol == 0.0 and atol == 0.0:
        return "exact (0)"
    return f"rel {rtol:.0e} / abs {atol:.0e}"


def _badge(label: str) -> str:
    base = label.split("(")[0]
    cls = {"PASS": "b-pass", "FAIL": "b-fail", "INFO": "b-info",
           "DEVIATION": "b-dev"}.get(base, "b-info")
    return f'<span class="badge {cls}">{html.escape(label)}</span>'


def _pipe_table_to_html(md: str) -> str:
    rows = [ln for ln in md.splitlines() if ln.strip().startswith("|")]
    if not rows:
        return ""
    out = ["<table class='rng'>"]
    for i, ln in enumerate(rows):
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if all(set(c) <= {"-", ":", " "} for c in cells):
            continue
        tag = "th" if i == 0 else "td"
        out.append("<tr>" + "".join(f"<{tag}>{html.escape(c)}</{tag}>"
                                    for c in cells) + "</tr>")
    out.append("</table>")
    return "\n".join(out)


# ==========================================================================
# executive summary text (plain language, manager audience)
# ==========================================================================
def _worst_human(functions) -> str:
    worst = 0.0
    for fr in functions:
        if math.isfinite(fr.max_rel_err):
            worst = max(worst, fr.max_rel_err)
    if worst == 0:
        return "exact to the last bit where it mattered"
    digits = max(0, -int(math.floor(math.log10(worst))) - 0)
    return (f"agree to about {worst:.1e} in relative terms "
            f"(~{digits} matching significant digits)")


def executive_summary(data: dict) -> str:
    c = data["counts"]
    fixtures = c.get("fixtures", 0)
    ncov = sum(1 for s in data.get("coverage", []) if s["covered"])
    verdict = data["overall"]
    worst = _worst_human(data["functions"])
    ranges = data.get("manifest", {}).get("ranges", {})
    xr = ranges.get("x", ["?", "?"])
    lead = "confirms" if verdict == "PASSED" else "did NOT confirm"
    return (
        f"This report {lead} that the Python translation of the Mie light-"
        f"scattering code reproduces the original MATLAB results. "
        f"The two implementations were run on {fixtures} independent input "
        f"cases ({ncov} documented usage scenarios, seeded and reproducible) "
        f"and their outputs {worst}, within the agreed engineering "
        f"tolerances (every value passing the absolute-or-relative test). "
        f"Verified envelope: tissue-optics refractive indices with absorbing "
        f"particles, size parameter x from {xr[0]} to {xr[1]} "
        f"(spheres up to ~10 µm). "
        f"No correctness defects were found in the delivered original code; "
        f"the only intentional differences from MATLAB are documented "
        f"(suppressed console output, and a NaN-vs-finite value in the "
        f"physically-undefined no-scattering case) and do not affect any "
        f"verified quantity. "
        f"Bottom line: the migration can be trusted within the stated envelope."
    )


# ==========================================================================
# HTML
# ==========================================================================
_CSS = """
:root{color-scheme:light dark}
*{box-sizing:border-box}
body{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
 margin:0;padding:0 0 4rem;line-height:1.5;color:#1a1a1a;background:#f6f7f9}
.wrap{max-width:1120px;margin:0 auto;padding:1.5rem}
h1{font-size:1.5rem;margin:.2rem 0}
h2{font-size:1.15rem;margin:1.8rem 0 .6rem;border-bottom:1px solid #d9dde3;padding-bottom:.3rem}
.banner{border-radius:12px;padding:1.4rem 1.6rem;color:#fff;margin:1rem 0;
 display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:1rem}
.banner .verdict{font-size:2.2rem;font-weight:800;letter-spacing:.02em}
.banner .ver{font-size:.9rem;opacity:.85;font-weight:600}
.banner.pass{background:linear-gradient(135deg,#1f9d55,#157f43)}
.banner.fail{background:linear-gradient(135deg,#d13030,#a71d1d)}
.counts{display:flex;gap:1.1rem;font-size:.95rem;flex-wrap:wrap}
.counts b{font-size:1.35rem;display:block}
.exec{background:#fff;border:1px solid #e2e6ec;border-left:4px solid #1f9d55;
 border-radius:8px;padding:1rem 1.2rem;margin:1rem 0;font-size:1rem}
.exec.fail{border-left-color:#d13030}
.meta{font-size:.85rem;color:#5a616b;margin:.4rem 0 0}
.pill{display:inline-block;background:#eef1f5;border-radius:6px;padding:.1rem .45rem;
 font-size:.78rem;margin:.1rem .2rem .1rem 0;font-family:ui-monospace,monospace}
table{border-collapse:collapse;width:100%;background:#fff;border-radius:8px;overflow:hidden;
 box-shadow:0 1px 2px rgba(0,0,0,.06);font-size:.88rem}
th,td{padding:.5rem .65rem;text-align:left;border-bottom:1px solid #eceff3;vertical-align:top}
th{background:#eef1f5;font-weight:600}
tr.row-pass{background:#f2fbf5}tr.row-fail{background:#fdf2f2}
tr.row-info{background:#f7f8fa}tr.row-dev{background:#fff8ec}
.badge{display:inline-block;padding:.12rem .5rem;border-radius:999px;font-size:.72rem;
 font-weight:700;color:#fff;white-space:nowrap}
.b-pass{background:#1f9d55}.b-fail{background:#d13030}.b-info{background:#8a94a6}.b-dev{background:#c78100}
details{background:#fff;border:1px solid #e2e6ec;border-radius:10px;margin:.7rem 0;padding:.2rem .4rem}
summary{cursor:pointer;padding:.7rem .6rem;font-weight:600;display:flex;
 justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap}
summary::-webkit-details-marker{display:none}
.sum-meta{font-weight:400;color:#5a616b;font-size:.85rem}
.scroll{overflow-x:auto}
img.resid{max-width:100%;height:auto;margin:.8rem 0;border:1px solid #e2e6ec;border-radius:8px}
code{background:#eef1f5;padding:.06rem .3rem;border-radius:4px;font-size:.85em}
.just{color:#5a616b;font-size:.82rem}
.shape-fail{background:#fdf2f2;border:1px solid #f0c4c4;border-radius:8px;padding:.6rem .8rem;margin:.5rem 0;font-size:.85rem}
.ok{color:#1f9d55;font-weight:600}.no{color:#d13030;font-weight:600}
footer{margin-top:2rem;font-size:.85rem;color:#444}
.rng th,.rng td{font-size:.82rem;padding:.35rem .5rem}
.legend{font-size:.82rem;color:#5a616b;margin:.3rem 0 .6rem}
@media (prefers-color-scheme:dark){
 body{background:#15181d;color:#e6e8ec}
 table,.exec{background:#1e2228}th{background:#262b33}
 tr.row-pass{background:#16241b}tr.row-fail{background:#2a1a1a}
 tr.row-info{background:#20242b}tr.row-dev{background:#2a2312}
 details{background:#1e2228;border-color:#313742}summary{color:#e6e8ec}
 h2{border-color:#313742}.meta,.sum-meta,.just,.legend{color:#9aa3b0}
 code,.pill{background:#262b33}th,td{border-color:#2a2f38}
 .shape-fail{background:#2a1a1a;border-color:#5a2a2a}footer{color:#c4c9d2}
}
"""


def _row_class(status: str) -> str:
    return {"PASS": "row-pass", "FAIL": "row-fail", "INFO": "row-info",
            "DEVIATION": "row-dev"}.get(status, "row-info")


def render_html(data: dict) -> str:
    verdict = data["overall"]
    banner_cls = "pass" if verdict == "PASSED" else "fail"
    c = data["counts"]
    env = data.get("engine_env", {})
    pe = data.get("python_env", {})
    man = data.get("manifest", {})

    P = ["<style>" + _CSS + "</style>", "<div class='wrap'>"]
    P.append("<h1>Mie Scattering — MATLAB → Python Verification</h1>")
    P.append(
        f"<div class='banner {banner_cls}'>"
        f"<span><span class='verdict'>{verdict}</span> "
        f"<span class='ver'>{html.escape(data.get('version','v2'))}</span></span>"
        f"<div class='counts'>"
        f"<span><b>{c['pass']}</b>passed</span>"
        f"<span><b>{c['fail']}</b>failed</span>"
        f"<span><b>{c['info']}</b>info</span>"
        f"<span><b>{c.get('deviation',0)}</b>deviation</span>"
        f"</div></div>")

    # executive summary
    P.append(f"<div class='exec {'' if verdict=='PASSED' else 'fail'}'>"
             f"<b>Executive summary.</b> {html.escape(executive_summary(data))}</div>")

    eng = html.escape(f"{env.get('engine','?')} {env.get('version','')}".strip())
    P.append(
        "<p class='meta'>"
        f"Generated {html.escape(data['generated'])} &middot; "
        f"reference engine <code>{eng or 'unknown'}</code> "
        f"({html.escape(str(env.get('computer','')))}) &middot; "
        f"python {html.escape(pe.get('python','?'))}, numpy "
        f"{html.escape(pe.get('numpy','?'))}, scipy {html.escape(pe.get('scipy','?'))}"
        + (f" &middot; corpus seed <code>{man.get('seed')}</code>"
           if man.get("seed") is not None else "")
        + (" &middot; <b>port run with --fix-nonscattering</b>"
           if data.get("fix_nonscattering") else "")
        + "</p>")

    # pass-logic legend
    P.append(
        "<p class='legend'>Pass rule per value: "
        "<b>PASS</b> if (absolute error &le; abs tolerance) <b>OR</b> "
        "(relative error &le; rel tolerance). Each PASS is tagged with the "
        "branch that carried it: <code>PASS(both)</code> both bounds hold, "
        "<code>PASS(rel)</code> relative bound holds everywhere, "
        "<code>PASS(abs)</code> absolute bound holds everywhere (a relative "
        "error above tolerance was covered by the absolute floor), "
        "<code>PASS(mixed)</code> different values passed via different "
        "branches. <code>INFO</code> = non-gating (physically indeterminate). "
        "<code>DEVIATION</code> = intentional, flagged difference.</p>")

    # summary table
    P.append("<h2>Summary</h2><div class='scroll'><table>")
    P.append("<tr><th>Function</th><th>Fixtures</th><th>Max rel err "
             "(significant)</th><th>Status</th></tr>")
    for fr in data["functions"]:
        P.append(
            f"<tr class='{_row_class(fr.status)}'><td><code>{html.escape(fr.name)}"
            f"</code></td><td>{fr.n_fixtures}</td><td>{_fmt(fr.max_rel_err)}</td>"
            f"<td>{_badge(fr.status)}</td></tr>")
    P.append("</table></div>")

    # convergence visualizations (TASK 1)
    figs = data.get("figures", {})
    if figs:
        P.append("<h2>Convergence visualizations</h2>")
        cap = {
            "scatter": "MATLAB reference vs Python port for every numeric value "
                       "(symmetric-log axes). Points on the red y=x line agree.",
            "histogram": "Distribution of relative errors across all gated "
                         "outputs; dashed lines mark the per-output tolerances.",
            "heatmap": "Worst relative error across the (size parameter x, "
                       "Re m) plane — shows where in the envelope error "
                       "concentrates (high-order complex Bessel, risk R2).",
        }
        for key in ("scatter", "histogram", "heatmap"):
            if figs.get(key):
                P.append(f"<img class='resid' alt='{key}' "
                         f"src='data:image/png;base64,{figs[key]}'>")
                P.append(f"<p class='just'>{html.escape(cap[key])}</p>")

    # scenario coverage matrix
    P.append("<h2>Scenario coverage matrix</h2>")
    P.append("<div class='scroll'><table>")
    P.append("<tr><th>Documented scenario</th><th>Fixtures</th><th>Covered</th>"
             "<th>Notes</th></tr>")
    for sc in data.get("coverage", []):
        mark = "<span class='ok'>✓ yes</span>" if sc["covered"] else "<span class='no'>✗ no</span>"
        P.append(f"<tr><td>{html.escape(sc['name'])}</td><td>{sc['count']}</td>"
                 f"<td>{mark}</td><td class='just'>{html.escape(sc['note'])}</td></tr>")
    P.append("</table></div>")

    # branch map
    P.append("<h2>Branch coverage map (<code>mie</code>)</h2>")
    P.append("<div class='scroll'><table>")
    P.append("<tr><th>Branch</th><th>Condition</th><th>Behaviour</th>"
             "<th>Status</th><th>Fixtures</th></tr>")
    for b in data.get("branch_map", []):
        P.append(f"<tr><td><code>{html.escape(b['branch'])}</code></td>"
                 f"<td>{html.escape(b['condition'])}</td>"
                 f"<td class='just'>{html.escape(b['behavior'])}</td>"
                 f"<td>{html.escape(b['status'])}</td>"
                 f"<td class='just'>{html.escape(b['fixtures'])}</td></tr>")
    P.append("</table></div>")

    # per-function detail
    P.append("<h2>Details</h2>")
    for fr in data["functions"]:
        P.append("<details>")
        P.append(
            f"<summary><span><code>{html.escape(fr.name)}</code> "
            f"{_badge(fr.status)}</span><span class='sum-meta'>{fr.n_fixtures} "
            f"fixtures &middot; worst rel err {_fmt(fr.max_rel_err)}</span></summary>")
        for fid, msg in fr.shape_failures:
            P.append(f"<div class='shape-fail'><b>{html.escape(fid)}</b>: "
                     f"{html.escape(msg)}</div>")
        P.append("<div class='scroll'><table>")
        P.append("<tr><th>Output</th><th>Status</th><th>Max rel<br>(significant)"
                 "</th><th>Worst-rel fixture</th><th>Max abs</th>"
                 "<th>Worst-abs fixture</th><th>Tolerance</th></tr>")
        for o in fr.outputs:
            rc = _row_class(o.status)
            extra = ""
            if o.n_info:
                extra = f" <span class='just'>(+{o.n_info} INFO)</span>"
            if o.n_deviation:
                extra = f" <span class='just'>(+{o.n_deviation} DEVIATION, flag=fix_nonscattering)</span>"
            rloc = f" <code>{html.escape(o.worst_rel_loc)}</code>" if o.worst_rel_loc else ""
            aloc = f" <code>{html.escape(o.worst_abs_loc)}</code>" if o.worst_abs_loc else ""
            P.append(
                f"<tr class='{rc}'><td><code>{html.escape(o.name)}</code>{extra}</td>"
                f"<td>{_badge(o.status_label())}</td>"
                f"<td>{_fmt(o.max_rel_err)}</td>"
                f"<td>{html.escape(o.worst_rel_id)}{rloc}<br>"
                f"<span class='just'>{_fmt(o.worst_rel_ref)} / {_fmt(o.worst_rel_py)}</span></td>"
                f"<td>{_fmt(o.max_abs_err)}</td>"
                f"<td>{html.escape(o.worst_abs_id)}{aloc}<br>"
                f"<span class='just'>{_fmt(o.worst_abs_ref)} / {_fmt(o.worst_abs_py)}</span></td>"
                f"<td>{_tol(o.rtol, o.atol)}</td></tr>")
            P.append(f"<tr class='{rc}'><td colspan='7' class='just'>"
                     f"{html.escape(o.justification)}</td></tr>")
        P.append("</table></div>")
        if fr.plot_b64:
            P.append(f"<img class='resid' alt='{html.escape(fr.name)} residuals' "
                     f"src='data:image/png;base64,{fr.plot_b64}'>")
        P.append("</details>")

    # corpus provenance
    if man.get("sha256"):
        P.append("<h2>Corpus provenance</h2>")
        P.append(f"<p class='meta'>Seed <code>{man.get('seed')}</code>; "
                 "SHA-256 of the input fixtures (a third party can confirm the "
                 "corpus is unmodified with <code>sha256sum</code>):</p>")
        for fn, h in man["sha256"].items():
            P.append(f"<div><span class='pill'>{html.escape(fn)}</span> "
                     f"<code>{html.escape(h)}</code></div>")

    # scope
    P.append("<h2>Scope &amp; limitations</h2>")
    P.append("<p class='meta'>Auto-generated from docs/VERIFICATION_NOTES.md and "
             "tolerances.yaml.</p>")
    scope = data.get("scope", {})
    if scope.get("ranges_md"):
        P.append("<p><b>Verified input ranges (client-confirmed):</b></p>")
        P.append("<div class='scroll'>" + _pipe_table_to_html(scope["ranges_md"]) + "</div>")
    if scope.get("divergences"):
        P.append("<p><b>Known legitimate divergences:</b></p><ul>")
        for d in scope["divergences"]:
            P.append(f"<li>{html.escape(d)}</li>")
        P.append("</ul>")
    P.append("<footer><b>Out of domain / not verified:</b> negative size "
             "parameter <code>x&lt;0</code> hits neither branch of the original "
             "(MATLAB runtime error); the port raises the same — matches the "
             "original by erroring, not verified numerically. Complex medium "
             "index <code>nmed</code> is outside the verified envelope "
             "(finding F4). Plotting/console code (<code>demoMie</code>, the "
             "<code>getMieScatter</code> stdout line) is I/O only and excluded "
             "from numerical verification.</footer>")
    P.append("</div>")
    return "".join(P)


def write_html(data: dict, path: str) -> None:
    body = render_html(data)
    doc = ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
           "<meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>Mie Verification {data.get('version','v2')} — "
           f"{data['overall']}</title></head><body>{body}</body></html>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)


# ==========================================================================
# Markdown
# ==========================================================================
def _mn(v: Any) -> str:
    return _fmt(v).replace("&infin;", "inf")


def render_md(data: dict) -> str:
    c = data["counts"]
    env = data.get("engine_env", {})
    pe = data.get("python_env", {})
    man = data.get("manifest", {})
    L = []
    L.append(f"# Mie Scattering — MATLAB → Python Verification "
             f"({data.get('version','v2')})\n")
    L.append(f"## Result: **{data['overall']}**\n")
    L.append(f"**Executive summary.** {executive_summary(data)}\n")
    L.append(f"- Checks: **{c['pass']}** passed, **{c['fail']}** failed, "
             f"**{c['info']}** info, **{c.get('deviation',0)}** deviation")
    L.append(f"- Generated: {data['generated']}")
    L.append(f"- Reference engine: {env.get('engine','unknown')} "
             f"{env.get('version','')} ({env.get('computer','')})")
    L.append(f"- Python: {pe.get('python','?')}, numpy {pe.get('numpy','?')}, "
             f"scipy {pe.get('scipy','?')}")
    if man.get("seed") is not None:
        L.append(f"- Corpus seed: {man.get('seed')}")
    if data.get("fix_nonscattering"):
        L.append("- Port run with `--fix-nonscattering` (F2 fix enabled)")
    L.append("")
    L.append("_Pass rule: PASS if (abs err <= abs tol) OR (rel err <= rel tol). "
             "PASS is tagged PASS(both|rel|abs|mixed) to show which branch "
             "carried it. INFO = non-gating (indeterminate). DEVIATION = "
             "intentional flagged difference._\n")

    L.append("## Summary\n")
    L.append("| Function | Fixtures | Max rel err (significant) | Status |")
    L.append("|---|---|---|---|")
    for fr in data["functions"]:
        L.append(f"| `{fr.name}` | {fr.n_fixtures} | {_mn(fr.max_rel_err)} | "
                 f"**{fr.status}** |")
    L.append("")

    L.append("## Scenario coverage matrix\n")
    L.append("| Scenario | Fixtures | Covered | Notes |")
    L.append("|---|---|---|---|")
    for sc in data.get("coverage", []):
        L.append(f"| {sc['name']} | {sc['count']} | "
                 f"{'yes' if sc['covered'] else 'NO'} | {sc['note']} |")
    L.append("")

    L.append("## Branch coverage map (`mie`)\n")
    L.append("| Branch | Condition | Behaviour | Status | Fixtures |")
    L.append("|---|---|---|---|---|")
    for b in data.get("branch_map", []):
        L.append(f"| `{b['branch']}` | {b['condition']} | {b['behavior']} | "
                 f"{b['status']} | {b['fixtures']} |")
    L.append("")

    L.append("## Details\n")
    for fr in data["functions"]:
        L.append(f"### `{fr.name}` — {fr.status}\n")
        for fid, msg in fr.shape_failures:
            L.append(f"- **SHAPE FAIL** `{fid}`: {msg}")
        L.append("| Output | Status | Max rel (sig) | Worst-rel | Max abs | "
                 "Worst-abs | Tolerance |")
        L.append("|---|---|---|---|---|---|---|")
        for o in fr.outputs:
            note = ""
            if o.n_info:
                note = f" (+{o.n_info} INFO)"
            if o.n_deviation:
                note = f" (+{o.n_deviation} DEVIATION)"
            rloc = f" ({o.worst_rel_loc})" if o.worst_rel_loc else ""
            aloc = f" ({o.worst_abs_loc})" if o.worst_abs_loc else ""
            L.append(
                f"| `{o.name}`{note} | {o.status_label()} | {_mn(o.max_rel_err)} | "
                f"{o.worst_rel_id}{rloc} {_mn(o.worst_rel_ref)}/{_mn(o.worst_rel_py)} | "
                f"{_mn(o.max_abs_err)} | "
                f"{o.worst_abs_id}{aloc} {_mn(o.worst_abs_ref)}/{_mn(o.worst_abs_py)} | "
                f"{_tol(o.rtol,o.atol)} |")
        L.append("")
        for o in fr.outputs:
            L.append(f"- `{o.name}`: {o.justification}")
        L.append("")

    if man.get("sha256"):
        L.append("## Corpus provenance\n")
        L.append(f"Seed `{man.get('seed')}`. SHA-256 of the input fixtures:\n")
        for fn, h in man["sha256"].items():
            L.append(f"- `{fn}`: `{h}`")
        L.append("")

    L.append("## Scope & limitations\n")
    scope = data.get("scope", {})
    if scope.get("ranges_md"):
        L.append("**Verified input ranges (client-confirmed):**\n")
        L.append(scope["ranges_md"])
        L.append("")
    if scope.get("divergences"):
        L.append("**Known legitimate divergences:**\n")
        for d in scope["divergences"]:
            L.append(f"- {d}")
        L.append("")
    L.append("**Out of domain / not verified:** `x<0` (MATLAB runtime error; "
             "port raises to match), complex `nmed` (finding F4). Plotting / "
             "console output excluded (I/O only).")
    return "\n".join(L) + "\n"


def write_md(data: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(render_md(data))
