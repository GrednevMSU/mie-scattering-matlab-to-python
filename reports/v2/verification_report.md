# Mie Scattering — MATLAB → Python Verification (1.0.0)

## Result: **PASSED**

**Executive summary.** This report confirms that the Python translation of the Mie light-scattering code reproduces the original MATLAB results. The two implementations were run on 714 independent input cases (8 documented usage scenarios, seeded and reproducible) and their outputs agree to about 1.9e-09 in relative terms (~9 matching significant digits), within the agreed engineering tolerances (every value passing the absolute-or-relative test). Verified envelope: tissue-optics refractive indices with absorbing particles, size parameter x from 0.05 to 150 (spheres up to ~10 µm). No correctness defects were found in the delivered original code; the only intentional differences from MATLAB are documented (suppressed console output, and a NaN-vs-finite value in the physically-undefined no-scattering case) and do not affect any verified quantity. Bottom line: the migration can be trusted within the stated envelope.

- Checks: **15** passed, **0** failed, **6** info, **0** deviation
- Generated: 2026-07-10 17:00:03
- Reference engine: MATLAB 25.1 (MACA64)
- Python: 3.14.6, numpy 2.5.1, scipy 1.18.0
- Corpus seed: 20260707

_Pass rule: PASS if (abs err <= abs tol) OR (rel err <= rel tol). PASS is tagged PASS(both|rel|abs|mixed) to show which branch carried it. INFO = non-gating (indeterminate). DEVIATION = intentional flagged difference._

## Summary

| Function | Fixtures | Max rel err (significant) | Status |
|---|---|---|---|
| `mie_abcd` | 242 | 1.855e-09 | **PASS** |
| `mie` | 243 | 1.134e-12 | **PASS** |
| `getMieScatter` | 229 | 8.619e-13 | **PASS** |

## Scenario coverage matrix

| Scenario | Fixtures | Covered | Notes |
|---|---|---|---|
| demoMie air (nmed=1, water sphere) | 6 | yes | atmospheric case: sphere in air |
| demoMie-2009 tissue (nmed=1.33, dia up to 10 um) | 3 | yes | sphere in water medium |
| Docstring polystyrene-in-water (npar 1.57) | 1 | yes | getMieScatter documented example |
| Absorbing particles Im(npar) > 0 | 445 | yes | complex-argument Bessel (risk R2) |
| Size parameter 0.05 <= x <= 50 | 87 | yes | original envelope |
| Size parameter 50 < x <= 150 (extended) | 154 | yes | extended envelope, large spheres |
| Degenerate m=1 (non-scattering) | 1 | yes | qsca underflow, NaN anisotropy (R8) |
| x == 0 singularity branch | 1 | yes | special-case return row (R9) |

## Branch coverage map (`mie`)

| Branch | Condition | Behaviour | Status | Fixtures |
|---|---|---|---|---|
| `x == 0` | size parameter exactly zero | returns [re(m) im(m) 0 0 0 0 0 0 1.5] (hard-coded 1.5) | VERIFIED (exact) | edge_x0 |
| `x > 0` | normal physical size parameter | full Mie computation via mie_abcd | VERIFIED | all other fixtures |
| `x < 0` | negative (unphysical) size parameter | neither branch runs -> MATLAB errors (no return value); port raises ValueError | OUT OF DOMAIN (not verified; matches original by erroring) | none (excluded: x = pi*dia*nmed/lambda > 0 always) |

## Details

### `mie_abcd` — PASS

| Output | Status | Max rel (sig) | Worst-rel | Max abs | Worst-abs | Tolerance |
|---|---|---|---|---|---|---|
| `coeff_re` | PASS(mixed) | 1.855e-09 | edge_x100 (bn, n=60) 3.041e-06/3.041e-06 | 1.555e-12 | edge_round_half_06 (cn, n=135) -4.026e+00/-4.026e+00 | rel 1e-08 / abs 1e-12 |
| `coeff_im` | PASS(mixed) | 1.741e-09 | sweep_0057 (an, n=62) 1.059e-06/1.059e-06 | 3.548e-12 | edge_round_half_06 (cn, n=135) -1.893e+00/-1.893e+00 | rel 1e-08 / abs 1e-12 |
| `coeff_abs` | PASS(abs) | 4.254e-12 | edge_round_half_06 (an, n=28) 1.476e-03/1.476e-03 | 4.121e-13 | sweep_0197 (dn, n=113) 1.431e+01/1.431e+01 | rel 1e-08 / abs 1e-12 |

- `coeff_re`: Re of an,bn,cn,dn; half-integer complex-argument besselj at orders up to ~175 for x<=150 drifts to ~2e-9 rel (R2); 1e-8 calibrated to the extended envelope, abs floor confirms ~1e-12
- `coeff_im`: Im of an,bn,cn,dn; complex-argument besselj drift grows with order/|Im(z)| (R2); 1e-8 for the x<=150 envelope, abs floor confirms ~1e-12
- `coeff_abs`: modulus |coeff|; magnitude-stable invariant complementing re/im (R2); same envelope calibration

### `mie` — PASS

| Output | Status | Max rel (sig) | Worst-rel | Max abs | Worst-abs | Tolerance |
|---|---|---|---|---|---|---|
| `real_m` | PASS(both) | 0 | typ_demo_01 1.330e+00/1.330e+00 | 0 | typ_demo_01 1.330e+00/1.330e+00 | exact (0) |
| `imag_m` | PASS(both) | 0 | edge_x150_absorb 5.000e-02/5.000e-02 | 0 | typ_demo_01 0/0 | exact (0) |
| `x` | PASS(both) | 0 | typ_demo_01 3.142e+01/3.142e+01 | 0 | typ_demo_01 3.142e+01/3.142e+01 | exact (0) |
| `qext` | PASS(abs) | 1.554e-14 | sweep_0057 1.757e+00/1.757e+00 | 3.197e-14 | sweep_0218 2.079e+00/2.079e+00 | rel 1e-11 / abs 1e-13 |
| `qsca` | PASS(abs) | 6.089e-14 | sweep_0089 1.641e+00/1.641e+00 | 9.992e-14 | sweep_0089 1.641e+00/1.641e+00 | rel 1e-11 / abs 1e-13 |
| `qabs` | PASS(mixed) | 2.919e-13 | sweep_0089 3.864e-01/3.864e-01 | 1.128e-13 | sweep_0089 3.864e-01/3.864e-01 | rel 1e-09 / abs 1e-13 |
| `qb` | PASS(rel) | 1.134e-12 | edge_round_half_06 1.145e+00/1.145e+00 | 1.299e-12 | edge_round_half_06 1.145e+00/1.145e+00 | rel 1e-09 / abs 1e-13 |
| `asy` (+2 INFO) | PASS(both) | 7.382e-14 | typ_polystyrene 1.871e-02/1.871e-02 | 6.994e-15 | sweep_0089 9.059e-01/9.059e-01 | rel 1e-08 / abs 1e-10 |
| `qratio` (+2 INFO) | PASS(both) | 1.113e-12 | edge_round_half_06 5.693e-01/5.693e-01 | 6.336e-13 | edge_round_half_06 5.693e-01/5.693e-01 | rel 1e-08 / abs 1e-10 |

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

| Output | Status | Max rel (sig) | Worst-rel | Max abs | Worst-abs | Tolerance |
|---|---|---|---|---|---|---|
| `mus` | PASS(mixed) | 1.795e-14 | sweep_0005 1.059e-01/1.059e-01 | 7.276e-12 | sweep_0015 2.057e+03/2.057e+03 | rel 1e-10 / abs 1e-12 |
| `g` (+1 INFO) | PASS(both) | 8.619e-13 | sweep_0018 1.315e-03/1.315e-03 | 5.884e-15 | sweep_0136 6.587e-01/6.587e-01 | rel 1e-08 / abs 1e-10 |
| `musp` (+1 INFO) | PASS(both) | 4.852e-14 | sweep_0089 1.002e+00/1.002e+00 | 8.242e-13 | sweep_0015 2.378e+02/2.378e+02 | rel 1e-08 / abs 1e-12 |

- `mus`: mus = qsca * (pi d^2/4) * rho * 1e4; inherits qsca tol plus exact arithmetic
- `g`: anisotropy = mie asy slot; ratio error growth (R15), indeterminate when non-scattering (R8)
- `musp`: musp = mus*(1-g); inherits g's looser bound and its indeterminacy when non-scattering (R8): at m=1 MATLAB/Octave yield NaN (0*(1-NaN)) while the port yields finite ~1e-29

## Corpus provenance

Seed `20260707`. SHA-256 of the input fixtures:

- `inputs_mie.mat`: `140c68a815560956fae2929e155571b7adf3eade23e14ba315a2a512f2066b8f`
- `inputs_mie_abcd.mat`: `1e034284d890304bacb8eac4f3339a4e460c4a06882bcbe92f299c5fdab2e8d5`
- `inputs_getMieScatter.mat`: `ae58420ef433966254d0a0a893555e84c8d06011e39f429dd245956f8bf8d4d0`

## Scope & limitations

**Verified input ranges (client-confirmed):**

| Param | Range | Notes |
|---|---|---|
| `lambda` [µm] | 0.3 – 14 | `demoMie` `0.5:0.1:14`; docstring 0.633; extended to 0.3 to reach `x≈140` |
| `dia` [µm] | 0.05 – 10 | extended to 10 µm (demoMie-2009 large-sphere scenario) |
| `fv` [-] | 0.001 – 0.1 | `demoMie` 0.05; docstring 0.05 |
| `npar` real | 1.30 – 1.60 | water 1.33, cells, polystyrene ~1.57 |
| `npar` imag | 0 – 0.1 | absorbing particles (client-confirmed) |
| `nmed` real | 1.00 – 1.40 | air 1.0 → water 1.33 |
| `nmed` imag | 0 | non-absorbing medium (water/air in this band) |
| **`x = π·dia·nmed/λ`** | **0.05 – 150** | hard filter on the randomized sweep |

**Known legitimate divergences:**

- mie.asy: non-gating when scattering vanishes (ref qsca < 1e-20); ratio of summed coefficients over qsca; error growth in ratios (R15), indeterminate when non-scattering (R8)
- mie.qratio: non-gating when scattering vanishes (ref qsca < 1e-20); qb/qsca; ratio error growth (R15), indeterminate when non-scattering (R8)
- getMieScatter.g: non-gating when scattering vanishes (ref qsca < 1e-20); anisotropy = mie asy slot; ratio error growth (R15), indeterminate when non-scattering (R8)
- getMieScatter.musp: non-gating when scattering vanishes (ref qsca < 1e-20); musp = mus*(1-g); inherits g's looser bound and its indeterminacy when non-scattering (R8): at m=1 MATLAB/Octave yield NaN (0*(1-NaN)) while the port yields finite ~1e-29

**Out of domain / not verified:** `x<0` (MATLAB runtime error; port raises to match), complex `nmed` (finding F4). Plotting / console output excluded (I/O only).
