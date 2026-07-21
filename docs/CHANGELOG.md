# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- Repository reorganized for a clean first impression: root now holds only
  `README.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `verify.sh`/`verify.bat`,
  `report.html`, and `mie_py/`. `generate_fixtures.m`, `run_reference.m`, the
  original `matlab_src/`, and the comparison engine (formerly `verify/`) now
  live under `harness/`; methodology docs moved under `docs/`;
  `verification_report.md` moved under `reports/`. **No numerical content,
  fixture bytes, hashes, or reported results changed** — see
  `docs/CORPUS_CHANGELOG.md`.

## [1.0.0] — 2026-07-10

First public release: verified Python port of the Mätzler (2002) Mie routines
and the Jacques/Brown `getMieScatter` wrapper, with a MATLAB
numerical-equivalence harness.

### Added
- Python port `mie_py` (`mie`, `mie_abcd`, `get_mie_scatter`) with bug-for-bug
  MATLAB semantics; `fix_nonscattering` flag for the F2 deviation.
- Verification harness: seeded fixture corpus (`generate_fixtures.m`, 714 cases,
  SHA-256 in the manifest), MATLAB/Octave reference runner (`run_reference.m`),
  comparison engine (`verify/compare.py`) with per-output tolerances
  (`tolerances.yaml`) and branch-tagged PASS(both|rel|abs|mixed) verdicts.
- Self-contained `report.html` + `verification_report.md`: executive summary,
  scenario coverage matrix, `mie` branch map, corpus provenance, and three
  aggregate convergence figures (reference-vs-python scatter, error histogram,
  (x, Re m) error heatmap).
- `notebooks/quickstart.ipynb`, benchmark (`bench/`, `BENCHMARK.md`), pytest
  suite (`tests/`, 506 tests from committed MATLAB golden), PEP 621 packaging
  (`pyproject.toml`), Dockerfile, and CI (Octave verify + pytest matrix +
  notebook execution + ruff lint).
- Verified envelope extended to size parameter `x ≤ 150`, `dia ≤ 10 µm`
  (demoMie-2009 large-particle tissue scenario).

### Verified
- Numerical equivalence PASSED (15/15) against **MATLAB R2025a** and **GNU
  Octave 11.3**; worst relative error ~2e-9 (high-order complex-argument
  Bessel), inside tolerance; port independently cross-checked against a
  Bohren–Huffman `bhmie` implementation (~1e-12).

### Notes
- Documented deviations from the original are I/O suppression (F3) and the
  non-scattering NaN default (F2, reversible via `fix_nonscattering`); neither
  affects a verified quantity. See `ORIGINAL_CODE_FINDINGS.md`.
- Original `matlab_src/` code has no formal license; see `THIRD_PARTY_NOTICES.md`.

[1.0.0]: https://github.com/GrednevMSU/mie-scattering-matlab-to-python/releases/tag/v1.0.0
