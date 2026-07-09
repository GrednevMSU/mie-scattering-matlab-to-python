# Mie Scattering — Verified MATLAB → Python Migration

This repository contains a Python port of the Mätzler (2002) Mie-scattering
routines (`mie`, `mie_abcd`) and the Jacques/Brown `getMieScatter` wrapper,
**together with a verification harness that proves the Python results match the
original MATLAB numerically.** Running one command reproduces the original
MATLAB results, runs the Python port on the identical inputs, and produces a
single colour-coded report you can read at a glance.

![verify](../../actions/workflows/verify.yml/badge.svg)

**Three independent witnesses** confirm the migration: (1) a local **MATLAB**
run (committed under `reports/`), (2) the client's own **MATLAB** run via
`./verify.sh`, and (3) a cloud **GNU Octave** run in GitHub Actions (the badge
above). The same Python port passes against all three reference engines.

---

## How to verify this migration yourself (English)

You need **either MATLAB or [Octave](https://octave.org/download)** (Octave is
free) and **Python 3.9+**. Three steps:

1. **Open a terminal in this folder.**
2. **Run the one-command check:**
   - macOS / Linux: `./verify.sh`
   - Windows: `verify.bat`
3. **Read `report.html`** (it opens automatically). A green **PASSED** banner at
   the top means every Python result matched the original MATLAB within the
   agreed tolerances. A red **FAILED** banner lists exactly which value diverged.

That is all. The script installs the Python dependencies into a local `.venv`
by itself. If you don't have MATLAB, install Octave first — the script detects
whichever engine is present.

**What the report shows:** a pass/fail row per function, the largest relative
error found, the tolerance it was checked against, and — when you expand a row —
the worst-case input and a residual plot. The footer states exactly what was
verified and over which input ranges.

---

## Как самостоятельно проверить эту миграцию (Русский)

Нужен **MATLAB или бесплатный [Octave](https://octave.org/download)** и **Python
3.9+**. Три шага:

1. **Откройте терминал в этой папке.**
2. **Запустите проверку одной командой:**
   - macOS / Linux: `./verify.sh`
   - Windows: `verify.bat`
3. **Откройте `report.html`** (откроется автоматически). Зелёный баннер
   **PASSED** сверху означает, что все результаты Python совпали с исходным
   MATLAB в пределах согласованных допусков. Красный баннер **FAILED** покажет,
   какое именно значение разошлось.

Скрипт сам создаёт локальное окружение `.venv` и ставит зависимости Python.
Если MATLAB нет — установите Octave, скрипт сам определит доступный движок
(включая `/Applications/MATLAB_*.app`, даже если его нет в PATH).

**Три независимых свидетеля** подтверждают миграцию: (1) локальный запуск
**MATLAB** (в папке `reports/`), (2) запуск **MATLAB** у клиента через
`./verify.sh`, (3) облачный **Octave** в GitHub Actions. Один и тот же порт
Python проходит против всех трёх эталонных движков.

**Что в отчёте:** сводка «прошло/не прошло» с пояснением, какой критерий
сработал — `PASS(both)` / `PASS(rel)` / `PASS(abs)`; матрица покрытия сценариев;
карта веток (`x==0`, `x>0`, `x<0`); максимальная относительная и абсолютная
погрешность с худшими случаями отдельно; SHA-256 корпуса. В подвале — что
именно и на каких диапазонах проверено. Флаг `--fix-nonscattering` включает
«исправленное» конечное значение вместо NaN при `npar==nmed` (отмечается как
DEVIATION).

---

## Architecture (one paragraph)

The original MATLAB in `matlab_src/` is treated as the source of truth and is
**never modified**. `generate_fixtures.m` writes a fixed, seeded corpus of input
points to `fixtures/` (inputs are *data*, not code, so the test set cannot be
biased by the port). `run_reference.m` runs the unmodified MATLAB on that corpus
and stores the golden outputs in `reference_outputs/`. The Python port in
`python_src/` mirrors the MATLAB function-for-function. `verify/compare.py`
re-runs the port on the *same* inputs, compares every output against the golden
reference using the documented per-output tolerances in `verify/tolerances.yaml`,
and renders `report.html` (+ a Markdown copy). The process exits non-zero on any
failure, so it doubles as a CI gate.

```
   matlab_src/  (ORIGINAL MATLAB — never modified)
        │
        │  generate_fixtures.m  ──►  fixtures/inputs_*.mat + manifest.json   (seeded input corpus)
        │  run_reference.m      ──►  reference_outputs/ref_*.mat + env.json  (golden outputs)
        ▼
   ┌─────────────────┐        same inputs        ┌──────────────────────┐
   │  MATLAB / Octave │◄─────────────────────────►│  python_src/ (PORT)  │
   └─────────────────┘                            └──────────────────────┘
                     \                            /
                      \        verify/compare.py /  (tolerances.yaml)
                       ▼                          ▼
                 report.html  +  verification_report.md
                 (PASSED / FAILED banner, per-function rows, exit code)
```

---

## What was verified / limitations

See **`VERIFICATION_NOTES.md`** for the full analysis: function inventory, the
risk table of every MATLAB↔Python divergence hazard (rounding of `nmax`,
half-integer Bessel functions, conjugate transpose, non-scattering
singularities…), the tolerance justifications, and the input corpus design.
Intentional deviations from the original are logged in
**`ORIGINAL_CODE_FINDINGS.md`**; the MATLAB↔Python symbol map is in
**`NAME_MAP.md`**.

Verified envelope (client-confirmed): tissue-optics refractive indices
(real parts 1.0–1.6), absorbing particles up to `Im(npar)=0.1`, non-absorbing
(real) medium, size parameter `x ≤ 50`. Plotting/console code (`demoMie`, the
`getMieScatter` stdout line) is I/O only and excluded from numerical
verification. A complex medium index (`nmed`) is outside the verified envelope
(finding F4).

## Repository layout

```
matlab_src/            original MATLAB (untouched)
python_src/            Python port (numpy/scipy)
verify/                compare.py, report.py, tolerances.yaml
generate_fixtures.m    build the seeded input corpus  -> fixtures/
run_reference.m        run original MATLAB            -> reference_outputs/
verify.sh / verify.bat one-command verification (Linux/macOS / Windows)
report.html            generated report (after running verify)
VERIFICATION_NOTES.md  analysis, risk table, corpus design
ORIGINAL_CODE_FINDINGS.md, NAME_MAP.md
.github/workflows/verify.yml   CI: Octave + Python, uploads report
```
