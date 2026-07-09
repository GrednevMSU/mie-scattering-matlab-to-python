# Mie Scattering — MATLAB → Python Verification

## Result: **PASSED**

- Checks passed: **15**  ·  failed: **0**  ·  info: **0**
- Generated: 2026-07-09 14:20:47
- Reference engine: MATLAB 25.1 (MACA64)
- Python: 3.14.6, numpy 2.5.1, scipy 1.18.0

## Summary

| Function | Fixtures | Max rel err | Status |
|---|---|---|---|
| `mie_abcd` | 237 | 1.508e-09 | **PASS** |
| `mie` | 238 | 2.590e-13 | **PASS** |
| `getMieScatter` | 227 | 8.233e-12 | **PASS** |

## Details

### `mie_abcd` — PASS

| Output | Status | Max rel | Max abs | Tolerance | Worst fixture | ref / python |
|---|---|---|---|---|---|---|
| `coeff_re` | PASS | 1.508e-09 | 2.531e-13 | rel 1e-09 / abs 1e-12 | sweep_0188 (cn, n=12) | 1.340e-06 / 1.340e-06 |
| `coeff_im` | PASS | 1.910e-10 | 2.782e-13 | rel 1e-09 / abs 1e-12 | sweep_0136 (cn, n=32) | -6.281e-05 / -6.281e-05 |
| `coeff_abs` | PASS | 5.883e-13 | 3.313e-13 | rel 1e-09 / abs 1e-12 | sweep_0063 (bn, n=2) | 3.843e-06 / 3.843e-06 |

- `coeff_re`: Re of an,bn,cn,dn; half-integer besselj/bessely ULP, complex-arg for absorbing particles (R2)
- `coeff_im`: Im of an,bn,cn,dn; complex-argument besselj drift can exceed real-arg (R2)
- `coeff_abs`: modulus |coeff|; magnitude-stable invariant complementing re/im (R2)

### `mie` — PASS

| Output | Status | Max rel | Max abs | Tolerance | Worst fixture | ref / python |
|---|---|---|---|---|---|---|
| `real_m` | PASS | 0 | 0 | exact (0) | typ_demo_01 | 1.330e+00 / 1.330e+00 |
| `imag_m` | PASS | 0 | 0 | exact (0) | edge_absorb_01 | 1.000e-03 / 1.000e-03 |
| `x` | PASS | 0 | 0 | exact (0) | typ_demo_01 | 3.142e+01 / 3.142e+01 |
| `qext` | PASS | 5.605e-15 | 5.773e-15 | rel 1e-11 / abs 1e-13 | sweep_0054 | 2.290e-02 / 2.290e-02 |
| `qsca` | PASS | 1.758e-14 | 1.377e-14 | rel 1e-11 / abs 1e-13 | sweep_0063 | 5.366e-04 / 5.366e-04 |
| `qabs` | PASS | 3.456e-14 | 1.066e-14 | rel 1e-09 / abs 1e-13 | sweep_0206 | 2.570e-02 / 2.570e-02 |
| `qb` | PASS | 2.590e-13 | 1.155e-13 | rel 1e-09 / abs 1e-13 | sweep_0203 | 3.997e-02 / 3.997e-02 |
| `asy` (+2 INFO) | PASS | 2.084e-13 | 5.912e-15 | rel 1e-08 / abs 1e-10 | sweep_0125 | 6.405e-03 / 6.405e-03 |
| `qratio` (+2 INFO) | PASS | 2.514e-13 | 4.774e-14 | rel 1e-08 / abs 1e-10 | sweep_0203 | 2.240e-02 / 2.240e-02 |

- `real_m`: echoed input real(m); must match exactly (plumbing gate)
- `imag_m`: echoed input imag(m); must match exactly (plumbing gate)
- `x`: echoed input size parameter; must match exactly (plumbing gate)
- `qext`: closed-form 2/x^2 * sum((2n+1)Re(an+bn)); only besselj ULP (R2) + summation feed in
- `qsca`: sum of |an|^2+|bn|^2 (positive terms, no cancellation); besselj ULP dominated (R2)
- `qabs`: difference qext-qsca; catastrophic cancellation when qabs<<qext, so looser relative bound (R7,R15)
- `qb`: |sum (2n+1)(-1)^n (an-bn)|^2; sign-alternating sum accumulates more ULP (R2,R3)
- `asy`: ratio of summed coefficients over qsca; error growth in ratios (R15), indeterminate when non-scattering (R8)
- `qratio`: qb/qsca; ratio error growth (R15), indeterminate when non-scattering (R8)

### `getMieScatter` — PASS

| Output | Status | Max rel | Max abs | Tolerance | Worst fixture | ref / python |
|---|---|---|---|---|---|---|
| `mus` | PASS | 2.010e-14 | 1.592e-12 | rel 1e-10 / abs 1e-12 | sweep_0136 | 1.249e-01 / 1.249e-01 |
| `g` (+1 INFO) | PASS | 8.233e-12 | 1.176e-14 | rel 1e-08 / abs 1e-10 | sweep_0161 | 1.428e-03 / 1.428e-03 |
| `musp` (+1 INFO) | PASS | 6.643e-14 | 4.832e-13 | rel 1e-08 / abs 1e-12 | sweep_0119 | 6.485e-01 / 6.485e-01 |

- `mus`: mus = qsca * (pi d^2/4) * rho * 1e4; inherits qsca tol plus exact arithmetic
- `g`: anisotropy = mie asy slot; ratio error growth (R15), indeterminate when non-scattering (R8)
- `musp`: musp = mus*(1-g); inherits g's looser bound and its indeterminacy when non-scattering (R8): at m=1 MATLAB/Octave yield NaN (0*(1-NaN)) while the port yields finite ~1e-29

## Scope & limitations

**Verified input ranges (client-confirmed):**

| Param | Range | Notes |
|---|---|---|
| `lambda` [µm] | 0.4 – 14 | `demoMie` `0.5:0.1:14`; docstring 0.633 |
| `dia` [µm] | 0.05 – 6 | upper chosen so `x` stays reachable ≤ 50; sweep filters on `x` |
| `fv` [-] | 0.001 – 0.1 | `demoMie` 0.05; docstring 0.05 |
| `npar` real | 1.30 – 1.60 | water 1.33, cells, polystyrene ~1.57 |
| `npar` imag | 0 – 0.1 | absorbing particles (client-confirmed) |
| `nmed` real | 1.00 – 1.40 | air 1.0 → water 1.33 |
| `nmed` imag | 0 | non-absorbing medium (water/air in this band) |
| **`x = π·dia·nmed/λ`** | **0.05 – 50** | hard filter on the randomized sweep |

**Known legitimate divergences:**

- mie.asy: non-gating (INFO) when scattering vanishes (ref qsca < 1e-20). ratio of summed coefficients over qsca; error growth in ratios (R15), indeterminate when non-scattering (R8)
- mie.qratio: non-gating (INFO) when scattering vanishes (ref qsca < 1e-20). qb/qsca; ratio error growth (R15), indeterminate when non-scattering (R8)
- getMieScatter.g: non-gating (INFO) when scattering vanishes (ref qsca < 1e-20). anisotropy = mie asy slot; ratio error growth (R15), indeterminate when non-scattering (R8)
- getMieScatter.musp: non-gating (INFO) when scattering vanishes (ref qsca < 1e-20). musp = mus*(1-g); inherits g's looser bound and its indeterminacy when non-scattering (R8): at m=1 MATLAB/Octave yield NaN (0*(1-NaN)) while the port yields finite ~1e-29

_Plotting/console code excluded from numerical verification. Complex `nmed` is outside the verified envelope (finding F4)._
