# Mie Scattering — Verified MATLAB → Python Migration

A Python port of the Mätzler (2002) Mie-scattering routines (`mie`, `mie_abcd`)
and the Jacques/Brown `getMieScatter` wrapper, delivered **with a verification
harness that proves the Python results reproduce the original MATLAB
numerically** — 714 seeded input cases, per-output tolerances, and a single
colour-coded report you can read at a glance.

[![CI](https://github.com/GrednevMSU/mie-scattering-matlab-to-python/actions/workflows/verify.yml/badge.svg)](https://github.com/GrednevMSU/mie-scattering-matlab-to-python/actions/workflows/verify.yml)
![Python](https://img.shields.io/badge/python-3.9%20%7C%203.11%20%7C%203.13-blue)
![Tests](https://img.shields.io/badge/tests-506%20passing-brightgreen)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Ruff](https://img.shields.io/badge/lint-ruff-261230)](https://github.com/astral-sh/ruff)

> The CI badge covers one workflow with four jobs: MATLAB-equivalent
> verification on **GNU Octave**, the **pytest** matrix (3.9/3.11/3.13),
> **notebook** execution, and **ruff** lint.

---

## Executive summary of the verification

The Python translation was run against the original MATLAB on **714 independent
input cases** (8 documented usage scenarios, seeded and reproducible). Every
compared value agrees within the agreed engineering tolerances — worst relative
error ~2×10⁻⁹, driven by high-order complex-argument Bessel functions and
independently confirmed to ~10⁻¹² absolute. Validated live against **MATLAB
R2025a** and **GNU Octave 11.3**, and cross-checked against an independent
Bohren–Huffman implementation (~10⁻¹²). The only intentional differences from
MATLAB are documented (suppressed console output; a NaN-vs-finite value in the
physically-undefined no-scattering case) and affect no verified quantity.

![reference vs python](reports/figures/reference_vs_python.png)

*MATLAB reference vs Python port for every numeric output and coefficient across
all fixtures; points lie on the y = x line. Full interactive report:
[`report.html`](report.html) (open the raw file) — see also the
[scenario coverage matrix and branch map](verification_report.md).*

---

## Verify it yourself (English)

You need **MATLAB or free [Octave](https://octave.org/download)** and **Python
3.9+**. Three steps:

1. Open a terminal in this folder.
2. Run one command — macOS/Linux: `./verify.sh` · Windows: `verify.bat`
3. Read `report.html` (opens automatically). A green **PASSED** banner means
   every Python result matched the original MATLAB within tolerance; a red
   **FAILED** banner names the diverging value.

The script creates a local `.venv`, installs the Python deps, auto-detects
MATLAB (including `/Applications/MATLAB_*.app`) or Octave, and rebuilds the
report. **Three independent witnesses** confirm the migration: a local MATLAB
run (committed under `reports/`), the client's own MATLAB run via `verify.sh`,
and a cloud Octave run in CI.

## Проверьте сами (Русский)

Нужен **MATLAB или бесплатный [Octave](https://octave.org/download)** и **Python
3.9+**. Три шага:

1. Откройте терминал в этой папке.
2. Одна команда — macOS/Linux: `./verify.sh` · Windows: `verify.bat`
3. Откройте `report.html` (откроется сам). Зелёный **PASSED** — все результаты
   Python совпали с исходным MATLAB в пределах допусков; красный **FAILED**
   укажет расхождение.

Скрипт сам создаёт `.venv`, ставит зависимости, находит MATLAB (в т.ч.
`/Applications/MATLAB_*.app`) или Octave и пересобирает отчёт. Отчёт содержит:
статусы `PASS(both/rel/abs)`, матрицу покрытия сценариев, карту веток, худшие
случаи по относительной и абсолютной погрешности отдельно и SHA-256 корпуса.

---

## Quickstart (use the port)

```bash
pip install 'git+https://github.com/GrednevMSU/mie-scattering-matlab-to-python'
```

```python
from mie_py import mie, mie_abcd, get_mie_scatter

u = mie(1.33 + 0j, 5.0)          # [Re(m), Im(m), x, qext, qsca, qabs, qb, g, qratio]
qsca, g = u[4], u[7]

mus, g, musp = get_mie_scatter(  # tissue-optics wrapper -> [mus, g, musp] (cm^-1)
    lambda_=0.633, dia=0.05, fv=0.05, npar=1.57 + 0j, nmed=1.33)
```

A runnable tour (usage + both demo scenarios + a verification teaser) is in
[`notebooks/quickstart.ipynb`](notebooks/quickstart.ipynb). The MATLAB↔Python
symbol map is in [`NAME_MAP.md`](NAME_MAP.md).

---

## Architecture

The original MATLAB in `matlab_src/` is the source of truth and is **never
modified**. `generate_fixtures.m` writes a fixed, seeded corpus (inputs are
*data*, so the test set cannot be biased by the port). `run_reference.m` runs the
unmodified MATLAB on that corpus and stores golden outputs. The port in `mie_py/`
mirrors it function-for-function; `verify/compare.py` re-runs the port on the
same inputs, compares against the golden reference using the per-output
tolerances in `verify/tolerances.yaml`, and renders `report.html`. Non-zero exit
on any failure — it doubles as a CI gate.

```
   matlab_src/  (ORIGINAL MATLAB — never modified)
        │  generate_fixtures.m  ──►  fixtures/ + manifest.json (seeded corpus, SHA-256)
        │  run_reference.m      ──►  reference_outputs/         (golden outputs)
        ▼
   ┌──────────────────┐     same inputs      ┌────────────────────┐
   │  MATLAB / Octave  │◄────────────────────►│   mie_py/  (PORT)  │
   └──────────────────┘                      └────────────────────┘
                     \                        /
                      \   verify/compare.py  /   (tolerances.yaml)
                       ▼                      ▼
              report.html  +  verification_report.md  (+ figures)
```

Reproduce the report **without MATLAB** (uses the committed golden):

```bash
docker build -t mie-verify .
docker run --rm -v "$PWD/out:/out" mie-verify   # writes out/report.html
```

---

## Benchmark

Single-machine `mie()` timing (MATLAB R2025a vs Python on this hardware); see
[`BENCHMARK.md`](BENCHMARK.md) for methodology and caveats.

| x | nmax | Python [µs] | MATLAB [µs] | ratio |
|---|---|---|---|---|
| 1 | 7 | 55.9 | 318.9 | 0.18× |
| 50 | 67 | 335.1 | 593.8 | 0.56× |
| 150 | 173 | 1743 | 1761 | 0.99× |

The port is ~2× faster on short series and reaches parity on long ones. Speed is
**not** a project goal; timing is shown for transparency. Numbers vary with
hardware and BLAS.

---

## Methodology & scope

- [`VERIFICATION_NOTES.md`](VERIFICATION_NOTES.md) — function inventory, the risk
  table of every MATLAB↔Python divergence hazard (nmax rounding, half-integer
  Bessel functions, conjugate transpose, non-scattering singularities…),
  tolerance justifications, corpus design.
- [`ORIGINAL_CODE_FINDINGS.md`](ORIGINAL_CODE_FINDINGS.md) — documented
  deviations (F1–F6) and the two review claims that were **not** defects.
- [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) — provenance and license
  status of the original MATLAB.
- [`docs/whitepaper.md`](docs/whitepaper.md) — methodology write-up
  (placeholder / outline).

**Verified envelope:** tissue-optics refractive indices (real 1.0–1.6), absorbing
particles up to `Im(npar)=0.1`, non-absorbing (real) medium, size parameter
`x ≤ 150` (`dia ≤ 10 µm`). Out of domain: `x < 0` (matches original by erroring)
and complex `nmed` (finding F4).

---

## Services — verified numerical migration

I port legacy MATLAB/Fortran/C numerical code to Python **and deliver the proof
it still computes the same answers**: a reproducible equivalence harness and a
report a non-specialist can audit. Engagements come in three tiers (scope
below; contact for a quote).

| | **Basic** | **Standard** | **Enterprise** |
|---|---|---|---|
| Port to NumPy/SciPy | ✓ | ✓ | ✓ |
| Bug-for-bug fidelity + documented deviations | ✓ | ✓ | ✓ |
| Seeded fixture corpus + reference runner | ✓ | ✓ | ✓ |
| Per-output tolerances with written justification | ✓ | ✓ | ✓ |
| Single-file HTML pass/fail report | ✓ | ✓ | ✓ |
| pytest suite + packaging (`pip install`) | | ✓ | ✓ |
| Convergence figures + benchmark | | ✓ | ✓ |
| CI (cloud second-engine witness) + Docker | | ✓ | ✓ |
| Extended envelope / edge-case hardening | | ✓ | ✓ |
| Multi-engine cross-validation (MATLAB + Octave) | | | ✓ |
| Whitepaper + methodology write-up | | | ✓ |
| Handover, training, maintenance window | | | ✓ |

This repository is a **worked Basic→Standard example** end to end. *Prices depend
on code size, algorithm complexity, and required envelope — contact for a quote.*

**Contact:** [nikgrednev@gmail.com](mailto:nikgrednev@gmail.com) ·
[github.com/GrednevMSU](https://github.com/GrednevMSU)

---

## Repository layout

```
matlab_src/         original MATLAB (untouched, third-party — see THIRD_PARTY_NOTICES.md)
mie_py/             Python port (numpy/scipy)
verify/             compare.py, report.py, plots.py, tolerances.yaml
tests/              pytest suite + committed MATLAB golden
bench/              benchmark.py, bench_matlab.m, BENCHMARK output
notebooks/          quickstart.ipynb
reports/            golden report.html + figures (v1 archived, v2 current)
generate_fixtures.m · run_reference.m · verify.sh · verify.bat · Dockerfile
VERIFICATION_NOTES.md · ORIGINAL_CODE_FINDINGS.md · NAME_MAP.md · CHANGELOG.md
```

License: [MIT](LICENSE) for the port and harness; `matlab_src/` is third-party —
see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
