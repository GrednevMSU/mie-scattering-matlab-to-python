# VERIFICATION_NOTES.md

**Project:** Verified MATLAB → Python migration of the Mätzler (2002) Mie
scattering routines plus the Jacques/Brown `getMieScatter` wrapper.
**Deliverable:** a verification harness proving numerical equivalence between the
original unmodified MATLAB in `./harness/matlab_src/` and the Python port, producing a
single human-readable HTML report.

This document is the Phase 1 (code analysis) and Phase 2 (test-corpus design)
output. **Work stops after Phase 2 for review.**

---

## 0. Source provenance

Christian Mätzler, *MATLAB Functions for Mie Scattering and Absorption*,
University of Bern, Institut für Angewandte Physik, Research Report No. 2002-08,
June 2002. Algorithms from Bohren & Huffman (1983), *Absorption and Scattering
of Light by Small Particles*, pp. 100, 103, 119–122, 477.
Wrapper `getMieScatter` by Steven Jacques (2009), corrected by Rob Brown
(Rockwell Collins, 2017).

The physics: light of wavelength `lambda` scatters off a dielectric sphere of
diameter `dia` embedded in a medium. The dimensionless **size parameter**
`x = k·a = π·dia·nmed/lambda` and the **relative refractive index**
`m = npar/nmed` (possibly complex, imaginary part = absorption) determine the
scattering/extinction/absorption **efficiencies** `Q` and the **asymmetry
parameter** `g = <cosθ>`.

### File encoding / line endings (mechanical, non-numeric)

| File | Line ending | Note |
|---|---|---|
| `mie-v1.m` | CR (classic Mac) | non-ASCII `ä` in author comment (line 13) |
| `mie_abcd-v1.m` | CR | non-ASCII `ä` in author comment (line 8) |
| `demoMie-v1.m` | CRLF | — |
| `getMieScatter-v1.m` | LF | — |

Octave/MATLAB read all three line-ending styles transparently, so the reference
runner (Phase 3) can consume the originals unmodified. The `ä` characters live
only in comments and do not affect numerics. **No edits will be made to
`./harness/matlab_src/`.**

---

## 1. Inventory

### 1.1 Call graph & entry points

```
demoMie (script, ENTRY, plotting/IO)
   └── getMieScatter(lambda, dia, fv, npar, nmed)   [ENTRY, public API]
          └── mie(m, x)
                 └── mie_abcd(m, x)
```

- **Public numerical API:** `getMieScatter`, `mie`, `mie_abcd` — all verified.
- **`demoMie`** — plotting + console I/O only; **excluded** from element-wise
  numerical verification. Its numeric core (the `musgp` sweep it builds) is
  identical to repeated `getMieScatter` calls and is covered by the
  `getMieScatter` fixtures. Verified by inspection + optional sweep fixture.

### 1.2 `mie_abcd(m, x)` — `harness/matlab_src/mie_abcd-v1.m`

Computes the Mie coefficients `aₙ, bₙ, cₙ, dₙ` for orders `n = 1 … nmax`.

| | Name | Type / shape | Physical meaning |
|---|---|---|---|
| **In** | `m` | complex scalar | relative refractive index `npar/nmed` (`m' + i·m''`) |
| **In** | `x` | real scalar `> 0` | size parameter `k·a` |
| **Out** | `result` | complex `4 × nmax` | rows = `[aₙ; bₙ; cₙ; dₙ]` |

Internals: `nmax = round(2 + x + 4·x^(1/3))`; orders `nu = n + 0.5`;
half-integer `besselj`/`bessely` scaled by `sqrt(π/2/·)` to form
spherical/Riccati-Bessel functions; Hankel `hx = bx + i·yx`; downshifted
sequences `b1x, b1z, y1x` seeded with the `n = 0` closed forms
(`sin(x)/x`, `-cos(x)/x`); logarithmic-derivative-style combinations
`ax, az, ahx`; then the four coefficient ratios. `z = m·x` (complex when `m`
complex). `bessely` is only ever evaluated at the **real** argument `x`.

### 1.3 `mie(m, x)` — `harness/matlab_src/mie-v1.m`

Assembles scattering efficiencies from the coefficients.

| | Name | Type / shape | Physical meaning |
|---|---|---|---|
| **In** | `m` | complex scalar | relative refractive index |
| **In** | `x` | real scalar `≥ 0` | size parameter |
| **Out** | `result` | real `1 × 9` row | `[m' m'' x qext qsca qabs qb asy qratio]` |

Output element map (1-based → 0-based):

| idx (MATLAB) | idx (py) | symbol | meaning |
|---|---|---|---|
| 1 | 0 | `real(m)` | real refractive index ratio |
| 2 | 1 | `imag(m)` | imag (absorption) part |
| 3 | 2 | `x` | size parameter (echoed) |
| 4 | 3 | `qext` | extinction efficiency |
| 5 | 4 | `qsca` | scattering efficiency |
| 6 | 5 | `qabs` | absorption efficiency = qext − qsca |
| 7 | 6 | `qb` | backscattering efficiency |
| 8 | 7 | `asy` | asymmetry `g = <cosθ>` |
| 9 | 8 | `qratio` | `qb / qsca` |

Branches:
- `x == 0` → returns `[real(m) imag(m) 0 0 0 0 0 0 1.5]` (singularity guard;
  note the **hard-coded `qratio = 1.5`** in slot 9).
- `x > 0` → normal computation.
- `x < 0` → **no `else` branch**: `result` is never assigned → MATLAB raises
  *"Output argument 'result' not assigned"*. Negative `x` is unphysical; the
  corpus excludes it, and the port replicates the error (see risk R9).

Key numeric constructs: `cn = 2n+1`, `c1n = n(n+2)/(n+1)`, `c2n = cn/n/(n+1)`;
`qext = 2/x²·Σ cₙ·Re(aₙ+bₙ)`; `qsca = 2/x²·Σ cₙ·(|aₙ|²+|bₙ|²)`;
backscatter `qb = |Σ (2n+1)(-1)ⁿ(aₙ-bₙ)|² / x²` (uses **conjugate** transpose,
risk R3); asymmetry via the displaced `g1` array (rows = re/im of aₙ, bₙ shifted
by one order).

### 1.4 `getMieScatter(lambda, dia, fv, npar, nmed)` — `harness/matlab_src/getMieScatter-v1.m`

Converts a single Mie result into tissue-optics coefficients.

| | Name | Type/shape | Units / meaning |
|---|---|---|---|
| **In** | `lambda` | real scalar | wavelength [µm] |
| **In** | `dia` | real scalar | sphere diameter [µm] |
| **In** | `fv` | real scalar | volume fraction of spheres [-] |
| **In** | `npar` | scalar (may be complex) | particle refractive index |
| **In** | `nmed` | scalar (may be complex) | medium refractive index |
| **Out** | `musgp` | real `1 × 3` | `[mus g musp]` |

`mus` = scattering coefficient [cm⁻¹], `g` = anisotropy [-],
`musp = mus·(1−g)` = reduced scattering coefficient [cm⁻¹].

Chain: `Vsphere = 4/3·π·(dia/2)³`; `rho = fv/Vsphere` [#/µm³];
`m = npar/nmed`; `x = π·dia/(lambda/nmed)` = `π·dia·nmed/lambda`;
`u = mie(m,x)'`; `qsca = u(5)`, `g = u(8)`;
`A = π·dia²/4`; `sigma_s = qsca·A`; `mus = sigma_s·rho·1e4`;
`musp = mus·(1−g)`; **`musgp = real([mus g musp])`** (imaginary parts
discarded — risk R13).

**Side effect:** line 63 `fprintf('%0.3f %0.3f %0.6f %0.3f %0.3f \n', ...)`
**always** prints one line to stdout (the `if 0 … end` full report is disabled).
I/O only — excluded from numerical comparison; return value `musgp` is the
verified quantity. The printed line is verified by inspection / optional string
capture.

### 1.5 `demoMie` — `harness/matlab_src/demoMie-v1.m` (script, EXCLUDED)

Plotting/console driver. Sets `nmed=1` (air), `npar=1.33` (water), `vf=0.05`,
`lambda = 0.5:0.1:14` µm, `dia = 5` µm; loops calling `getMieScatter`; makes
3 subplots (µs, g, µsp vs λ). `home`, `disp`, `figure`, `plot`, `text`,
`subplot`, `xlabel`, `ylabel` are display-only. **These example values seed the
"typical-use" corpus** (see §5).

---

## 2. Dependency audit

| Item | Status |
|---|---|
| **Toolboxes** | **None.** `besselj`, `bessely`, `round`, `sum`, `real`, `imag`, `sqrt`, `sin`, `cos`, `pi`, `mean` are all base MATLAB / Octave built-ins. `besselj`/`bessely` are Specfun (base), **not** the Symbolic or any priced toolbox. Confirmed no `ode*`, `fzero`, `fminsearch`, `eig`, `svd`, `\`, `fft`, `interp1`, etc. |
| **Special functions** | `besselj(nu, ·)` at half-integer `nu` with **real** arg `x` and **complex** arg `z = m·x`; `bessely(nu, x)` real arg only. SciPy: `scipy.special.jv(nu, z)` (supports complex `z`), `scipy.special.yv(nu, x)`. ULP-level differences expected (risk R2). |
| **MEX / compiled** | None. |
| **RNG** | **None.** No `rand`/`randn`/`rng`/`randi`/`randperm` anywhere. Algorithms are fully deterministic. (RNG appears only in Phase 2 *fixture generation* to sample inputs — inputs are data, seeded and saved to disk; never inside the algorithm.) |
| **Global / persistent** | None. |
| **File I/O** | None read/written by the algorithms. Only `fprintf` to stdout in `getMieScatter` (line 63) and `disp`/`fprintf` in `demoMie`. |
| **Plotting** | `demoMie` only (`figure/plot/subplot/text/xlabel/ylabel/home`). |
| **`i` as imaginary unit** | `mie_abcd` lines 16, 20 use bare `i` for `√−1`. It is **not** shadowed anywhere (no local variable `i`), so it is the imaginary constant. Port uses `1j` (risk R10). |
| **Octave compatibility** | All built-ins used exist in Octave with matching semantics (`besselj`/`bessely` via the same Amos/`SLATEC` lineage). Harness targets Octave as the free reference engine; MATLAB also supported. `home` in `demoMie` is Octave-compatible. |

---

## 3. RISK TABLE — MATLAB/Python divergence hunt

Severity: **H** = can change results/shape outright, **M** = ULP-to-small
numeric drift or conditional bug, **L** = benign if handled with standard care.

| # | file:line | Category | Sev | Description | Proposed handling | Proposed tolerance |
|---|---|---|---|---|---|---|
| **R1** | `mie:18`, `mie_abcd:10` | Integer rounding | **H** | `nmax = round(2 + x + 4·x^(1/3))`. MATLAB `round` = **half away from zero**; NumPy `np.round`/`round()` = **banker's (half to even)**. If the argument is exactly `*.5`, `nmax` differs by 1 → different array lengths → totally different `Q`. | Argument is always `> 0` for `x > 0`, so replicate MATLAB `round` with `int(np.floor(v + 0.5))`. Centralize in one helper `matlab_round`. Add a fixture whose argument lands on `.5` (solve `2+x+4x^(1/3)=k+0.5`). | exact integer match (nmax identical) — **hard gate** |
| **R2** | `mie_abcd:13-15` | Special functions | **M** | `besselj`/`bessely` at half-integer order; complex argument `z=m·x` for `besselj`. SciPy `jv`/`yv` differ from MATLAB at ULP scale, and complex-arg Bessel can drift more, especially for large `|Im(z)|` (strongly absorbing particles) or large order. | Use `scipy.special.jv(nu, ·)` and `yv(nu, x)`; keep the identical `sqrt(π/2/·)` scaling and downshift construction. Do **not** substitute `spherical_jn` (no complex support). Track worst-case order/arg. | coefficients `an,bn,cn,dn`: `1e-9` rel (real-x parts), `1e-8` rel where `Im(z)` large; justify per fixture band |
| **R3** | `mie:41` | Complex conj transpose | **M** | `qb = q*q'/x2` where `q` is a **complex scalar** = `sum(f(3,:))`. `'` is conjugate transpose → `q·conj(q) = |q|²`. Using `.T`/plain `q*q` in Python would give a complex wrong value. | Port as `qb = (q*np.conj(q)).real / x2` (equivalently `abs(q)**2`). Document the `'` vs `.'` distinction. | inherits `qsca`/coeff tol; `1e-11` rel |
| **R4** | `getMieScatter:27` | Conj transpose | **L** | `u = mie(m,x)'` transposes a **real** `1×9` row → `9×1` col; `'` on real data is plain transpose. Benign, but shape matters for `u(5)`,`u(8)` indexing. | Port `mie` to return a 1-D array; index `[4]`,`[7]`. | n/a |
| **R5** | throughout | Indexing 1-based → 0-based | **H** (mechanical) | `f(1,:)`, `f(2,:)`, `g1(1,:)`, `bx(1:nmax-1)`, `anp(2:nmax)`, `u(5)`, `u(8)`, ranges `1:n1`. Off-by-one here silently corrupts everything. | Systematic `−1` on indices; MATLAB `a:b` (inclusive) → `a-1:b` slices. Unit-check `nmax`, `n1` and the displaced `g1` alignment against reference on first fixture. | exact |
| **R6** | `mie:46`, `mie_abcd:28` | Layout / array assembly | **L** | `result=[an;bn;cn;dn]` = **4×nmax** row-stack; `result=[real(m) … qratio]` = 1×9 row. Column-major storage irrelevant once shapes are explicit. | Build `np.array([an,bn,cn,dn])` (shape `(4,nmax)`) and a length-9 1-D array. | exact shape |
| **R7** | `mie:31,34,40,44`; `mie_abcd` | FP accumulation order | **L** | `sum()` over 1×nmax vectors; vectorized products `.*`. Summation order fixed & 1-D; associativity drift only. `asy = 4/x²·sum(asy1+asy2)/qsca`. | Use `np.sum` on the same-ordered vectors; keep operation grouping identical (don't refactor `Σ(a)+Σ(b)` into `Σ(a+b)` etc.). | `1e-12` rel (closed-form sums) |
| **R8** | `mie:44,45` | Ill-conditioned ratio / divide-by-zero | **M** (edge) | If `m == 1` (`npar == nmed`) the coefficients nearly vanish. **Verified empirically:** `qsca` does *not* reach exact 0 — it **underflows to ~1e-32** (nonzero). So `asy` and `qratio` are **finite but numerically indeterminate** (tiny ÷ tiny, with sign cancellation in the `asy1+asy2` numerator), *not* NaN. `qext`/`qsca`/`qabs` (sums of positive terms, no cancellation) still agree between engines to ~1e-12; only the two ratios are unreliable. | Do not guard (bug-for-bug). Comparison engine applies an **"indeterminate-when-non-scattering" rule**: when the reference `qsca < 1e-20`, `asy` and `qratio` (and `getMieScatter`'s `g`) are reported as **INFO / not-gating** with a documented reason; the scattering efficiencies are still hard-compared. NaN/Inf are still handled as equal-NaN / equal-Inf defensively. | `qext/qsca/qabs`: normal tol; `asy/qratio`: INFO when non-scattering |
| **R9** | `mie:15-47` | Empty / undefined branch | **M** (edge) | `x < 0` assigns no `result` → MATLAB error. `x == 0` returns the special 9-vector. | Corpus excludes `x < 0` (unphysical: `lambda,dia,nmed > 0` ⇒ `x > 0`). Port raises the same error class for `x<0`; handles `x==0` exactly. Include an `x==0` fixture. | exact (x==0 vector) |
| **R10** | `mie_abcd:16,20` | Complex literal | **L** | bare `i` = √−1. | Use `1j`; never name a variable `i`. | exact |
| **R11** | `mie_abcd:17-19` | Empty-array edge | **L** | `bx(1:nmax-1)` is empty iff `nmax-1 < 1`. Since `x>0 ⇒ nmax ≥ round(2⁺) = 2`, `nmax-1 ≥ 1` always → never empty. But verify the bound holds at the smallest corpus `x`. | Port slices `bx[:nmax-1]`; assert `nmax>=2`. Add smallest-`x` fixture to confirm. | exact |
| **R12** | `mie_abcd:17-19` | 0/0 seed terms | **L** | Seeds `sin(x)/x`, `-cos(x)/x`, `sin(z)/z`. For `x>0` finite; `z=m·x=0` only if `m=0` (unphysical `npar=0`). | Exclude `npar=0`. `x>0` guaranteed by R9. | n/a |
| **R13** | `getMieScatter:65` | Complex → real strip | **L** | `musgp = real([mus g musp])`. For complex `m`, intermediate `g`/`mus` may carry tiny imaginary residue; `real()` discards it. | Port with `np.real(...)`. Compare only real parts for `getMieScatter`. | inherits mus/g tol |
| **R14** | `mie:25-29` | Displaced-array alignment | **M** | `g1` is a `4×nmax` preallocated-zeros matrix; columns `1:n1` filled with orders `2:nmax` of `anp/anpp/bnp/bnpp`; last column stays 0. This one-order displacement drives the asymmetry sum. Easy to misalign in 0-based port. | `g1 = np.zeros((4,nmax)); g1[k, :n1] = arr[1:nmax]`. Unit-verify column alignment against reference. | exact structure; asy tol below |
| **R15** | `mie:44` | Derived-quantity error growth | **M** | `asy` and `qratio` are ratios of summed coefficients; relative error can be larger than the underlying coefficients, especially near-forward-peaked (large x) or weakly scattering cases. | Looser tol for `asy`, `qratio` than for `qsca`/`qext`. | `asy`,`qratio`: `1e-8` rel; `qext`,`qsca`,`qabs`: `1e-11` rel |
| **R16** | `getMieScatter:63`; `demoMie` | I/O side effects | **L** | `fprintf`/`disp`/plots. Non-numeric. | Exclude from element-wise verify; note in report scope. Optionally capture the printed line and string-compare formatting. | n/a |
| **R17** | `mie_abcd`, `mie` | Type semantics | **L** | No integer arithmetic, no `round()`-of-data other than `nmax` (R1), no int overflow, no char math. `n=(1:nmax)` is a double vector in MATLAB. | Use float arrays; `n = np.arange(1, nmax+1, dtype=float)`. | n/a |

**No divergence risks found in:** RNG (none), ode/solver tolerances (none),
`eig`/`svd`/`\`/`pinv` (none), `sort`/`unique` (none), `fft` (none),
short-circuit boolean logic (none), string handling (only in comments/printf).

---

## 4. Recommended verification strategy per function

| Function | Strategy | Outputs compared | Notes |
|---|---|---|---|
| `mie_abcd(m,x)` | **Direct element-wise** on complex matrix | `an,bn,cn,dn` (Re, Im, and `|·|`) | Gate on identical `nmax` first (R1). Special-fn tolerance (R2). Only `an,bn` feed `mie`; `cn,dn` (internal fields) verified too for completeness. |
| `mie(m,x)` | **Direct element-wise** on the 9-vector | each of the 9 slots | Tight tol for `qext/qsca/qabs`; looser for `asy/qratio` (R15). `asy/qratio` become INFO/non-gating when the reference `qsca < 1e-20` (non-scattering, R8). `x==0` exact-vector check (R9). |
| `getMieScatter(...)` | **Direct element-wise** on `[mus g musp]` | 3 slots | End-to-end; inherits `mie` tolerances plus arithmetic. Compare real parts (R13). Printed line = inspection/optional string check (R16). |
| `demoMie` | **Excluded** (plotting/IO). Optional **sweep-fixture** replicating its `musgp(i,j,:)` array to exercise `getMieScatter` across its λ range. | (if included) the `musgp` sweep matrix | Verified by inspection of plots + the sweep fixture if enabled. |

**Invariant / distribution comparison** is *not* required here — there is no
`eig`/`svd` sign ambiguity and no stochastic component, so **direct element-wise
comparison** is the primary method throughout, with equal-NaN handling for the
documented singular cases.

---

## 5. Phase 2 — Test corpus design

*(Fixture plan below; `generate_fixtures.m` and `fixtures/manifest.json` are the
concrete artifacts. Physical ranges confirmed with the client before
finalizing — see §5.4.)*

### 5.1 Corpus principles
- Inputs are **data**, generated by pure MATLAB/Octave into
  `fixtures/inputs_*.mat` (`-v7`, `scipy.io.loadmat`-readable) plus
  `fixtures/manifest.json`. The randomized sweep uses a **fixed seed** recorded
  in the manifest; the algorithms themselves use no RNG.
- Corpus is designed **before** the port so it cannot be biased by it.
- Three fixtures target `mie_abcd`/`mie` directly on `(m, x)`; `getMieScatter`
  fixtures use the physical `(lambda, dia, fv, npar, nmed)` inputs.

### 5.2 Fixture families (planned)

| id prefix | Function under test | Kind | What it stresses |
|---|---|---|---|
| `typ_*` | `getMieScatter`, `mie` | Typical | `demoMie` values (water-in-air, λ 0.5–14 µm, dia 5 µm) + docstring case (polystyrene-in-water: λ 0.633, dia 0.05 µm, npar 1.57, nmed 1.33). |
| `edge_x0` | `mie` | Boundary | `x == 0` singularity branch (R9): expect `[m' m'' 0 0 0 0 0 0 1.5]`. |
| `edge_xsmall` | `mie`, `mie_abcd` | Boundary | smallest physical `x` (~1e-3): confirm `nmax≥2`, no empty slice (R11). |
| `edge_xlarge` | `mie`, `mie_abcd` | Boundary | large `x` (~150–200): large `nmax`, forward-peaked `asy`, coeff drift (R2,R15). |
| `edge_round_half` | `mie_abcd` | Boundary | `x` chosen so `2+x+4x^(1/3)` ≈ integer+0.5 → the `round` tie (R1). |
| `edge_m1` | `mie`, `getMieScatter` | Boundary | `npar == nmed` ⇒ `m=1` ⇒ `qsca` underflows (~1e-32); `asy`,`qratio`,`g` indeterminate (INFO), scattering efficiencies still compared (R8). |
| `edge_absorb` | `mie`, `mie_abcd` | Boundary | complex `m` with growing `Im(m)` (absorbing particle): complex-arg Bessel stress (R2). |
| `edge_sizes` | `getMieScatter` | Boundary | vector-of-diameters / vector-of-λ (size 1 and N) to mirror `demoMie` array use. |
| `sweep_*` | `getMieScatter`, `mie` | Randomized | **N ≥ 200** parameter combinations, fixed seed, sampled from confirmed ranges (§5.4). Latin-hypercube-style or uniform grid+jitter across `(lambda, dia, fv, npar_re, npar_im, nmed)`. |

Each fixture `.mat` stores the raw inputs plus metadata; **no expected outputs**
are stored in fixtures (those come from the Phase 3 reference runner, so the
corpus stays port-agnostic).

### 5.3 `manifest.json` schema (per fixture)
```json
{
  "id": "sweep_0007",
  "function": "getMieScatter",
  "inputs": {"lambda": 0.633, "dia": 0.05, "fv": 0.05, "npar": [1.57, 0.0], "nmed": [1.33, 0.0]},
  "input_ranges": {"lambda_um": [0.4, 14], "...": "..."},
  "kind": "randomized",
  "seed": 20260707,
  "rationale": "typical polystyrene-in-water tissue-optics point"
}
```
(Complex numbers stored as `[re, im]` pairs; `.mat` stores native complex.)

### 5.4 Physical parameter ranges — **CONFIRMED WITH CLIENT (2026-07-07)**

Client decisions: (a) include **absorbing** particles up to `Im(npar) = 0.1`;
(b) **v2 extends the size parameter to `x ≤ 150`** (was `x ≤ 50`) to cover the
demoMie-2009 large-particle tissue scenario (`dia` up to 10 µm, `λ` down to
0.3 µm, `nmed = 1.33` ⇒ `x ≈ 139`); (c) **tissue-optics** refractive-index
domain (real parts 1.0–1.6). Final ranges used by `generate_fixtures.m`:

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

At `x = 150`, `nmax = round(2 + 150 + 4·150^(1/3)) = 173`; the port handles the
longer Bessel series with no code change (arrays are sized dynamically). The
worst relative coefficient drift at this envelope is ~2e-9 (high-order
complex-argument `besselj`, risk R2), covered by the calibrated `1e-8` coeff
relative tolerance and independently confirmed to ~1e-12 absolute.

The docstring polystyrene case (`npar = 1.57`) sits at the top of the real
range and is included verbatim as a `typ_*` fixture.

### 5.5 Concrete fixture list (as emitted by `generate_fixtures.m`)

Shared `(m, x)` cases drive **both** `mie` and `mie_abcd` (except `x==0`, which
`mie` handles before ever calling `mie_abcd`). Physical `(λ,dia,fv,npar,nmed)`
cases drive `getMieScatter`. Counts:

| Family | mie / mie_abcd | getMieScatter | Purpose |
|---|---|---|---|
| `typ_*` | 5 (demo λ points + polystyrene) | 8 (demo λ + polystyrene + tissue/air large) | typical use |
| `edge_x0` | mie only (1) | — | `x==0` branch (R9) |
| `edge_xsmall` | 1 (`x=1e-3`) | — | `nmax=2`, no empty slice (R11) |
| `edge_xlarge / x100 / x150 / x150_absorb` | 4 (`x=50…150`) | — | high order to `nmax≈173`, complex-arg Bessel at high order (R2,R15) |
| `edge_round_half` | 6 (`g(x)=n+0.5`, up to 150.5) | — | `round` tie (R1) |
| `edge_m1` | 1 (`m=1`) | 1 (`npar=nmed`) | non-scattering, NaN `asy`/`qratio` default (R8) |
| `edge_absorb` | 4 (`Im=1e-3…0.1`) | — | complex-arg Bessel (R2) |
| `sweep_*` | 220 (fixed seed, `x∈[0.05,150]`) | 220 (fixed seed, `x`-filtered ≤150) | randomized coverage (≥200) |

Totals (v2): **243 mie / 242 mie_abcd / 229 getMieScatter = 714 fixture calls.**
Seed = `20260707` (recorded in `manifest.json`, along with **SHA-256 of each
`inputs_*.mat`** for corpus auditability). Fixtures store **inputs only**;
expected outputs come from the reference runner so the corpus stays
port-agnostic. Storage: `fixtures/inputs_mie.mat`, `fixtures/inputs_mie_abcd.mat`,
`fixtures/inputs_getMieScatter.mat` (`-v7`), each holding parallel numeric
arrays keyed by an `ids` cellstr; `fixtures/manifest.json` carries the seed,
sha256 checksums, ranges, and the human-readable description of every fixture.

---

## 6. Environment note (relevant Phase 3+)

The harness runs against **three independent reference witnesses**: a local
**MATLAB** run (R2025a, the primary reference committed as `reports/`), a
**client-side MATLAB** run (`./verify.sh` auto-detects MATLAB, incl.
`/Applications/MATLAB_*.app`), and a cloud **Octave** run in GitHub Actions.
The reference runner needs MATLAB or Octave; the Python side needs
`numpy`/`scipy`/`matplotlib`/`pyyaml`. `verify.sh`/`verify.bat` and the CI
workflow install the Python deps automatically.
