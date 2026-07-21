# NAME_MAP.md — MATLAB → Python symbol mapping

Structure and names are mirrored one-to-one; identifiers become `snake_case`
where MATLAB used `camelCase`.

## Files / functions

| MATLAB original | Python port | Symbol |
|---|---|---|
| `harness/matlab_src/mie_abcd-v1.m` → `mie_abcd(m,x)` | `mie_py/mie_abcd.py` | `mie_abcd(m, x)` |
| `harness/matlab_src/mie-v1.m` → `mie(m,x)` | `mie_py/mie.py` | `mie(m, x)` |
| `harness/matlab_src/getMieScatter-v1.m` → `getMieScatter(...)` | `mie_py/get_mie_scatter.py` | `get_mie_scatter(lambda_, dia, fv, npar, nmed, verbose=False)` |
| `harness/matlab_src/demoMie-v1.m` (script) | `mie_py/demo_mie.py` | `main()`, `run_sweep(...)` — **excluded from numeric verification** |
| — (new) | `mie_py/_compat.py` | `matlab_round(v)` — MATLAB round-half-away-from-zero |

The originals carry the illegal-identifier suffix `-v1`; the reference runner
(`run_reference.m`) copies them to valid names (`mie.m`, …) in a temp staging
dir at run time. The originals are never modified.

## Variable / argument name changes

| MATLAB | Python | Reason |
|---|---|---|
| `lambda` | `lambda_` | `lambda` is a Python keyword |
| `getMieScatter` | `get_mie_scatter` | snake_case |
| `musgp` | (return value) | returned as `numpy.ndarray([mus, g, musp])` |
| `mie`'s `f(3,:)` scratch row | local `f3` | port does not mutate the coefficient matrix; numerically identical |
| bare `i` (imaginary unit) | `1j` | risk R10 |

## Return-shape conventions

| Function | MATLAB shape | Python shape |
|---|---|---|
| `mie_abcd` | `4 × nmax` complex | `np.ndarray (4, nmax)` complex |
| `mie` | `1 × 9` real row | `np.ndarray (9,)` real |
| `get_mie_scatter` | `1 × 3` real row | `np.ndarray (3,)` real |

Output element order is preserved exactly; see VERIFICATION_NOTES.md §1.3 for
the `mie` 9-vector element map.

## Intentional behavioural deviations (not numeric)

1. **I/O suppression** — `getMieScatter` always `fprintf`s a status line
   (original line 63). `get_mie_scatter` suppresses this by default and exposes
   it via `verbose=True` (and `_report_line(...)` for exact-string checks).
   Numeric output is unchanged. Logged as risk R16 / finding F3.

All *numeric* semantics are preserved bug-for-bug; see ORIGINAL_CODE_FINDINGS.md.
