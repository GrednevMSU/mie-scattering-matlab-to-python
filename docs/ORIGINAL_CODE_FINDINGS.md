# ORIGINAL_CODE_FINDINGS.md

Suspected issues in the **original** MATLAB. Per project rules, none are fixed
silently: the port replicates original behavior by default (bug-for-bug), and a
fix — where one is well-defined — is available behind an explicit flag.

Legend: **Sev** = severity for the verified use; **Default** = what the port
does with no flags.

---

## F1 — `mie` has no branch for `x < 0` (undefined output)
- **Where:** `harness/matlab_src/mie-v1.m` lines 15-47 (`if x==0 … elseif x>0 … end`).
- **Issue:** For `x < 0` neither branch runs, so `result` is never assigned and
  MATLAB raises *"Output argument 'result' not assigned"*.
- **Sev:** Low. Negative `x` is unphysical (`x = π·dia·nmed/λ` with all factors
  positive) and excluded from the corpus.
- **Default:** `mie` raises `ValueError` with an explanatory message, mirroring
  the original failure mode rather than silently returning something.
- **Fix flag:** none — raising is the faithful behavior. See risk **R9**.

## F2 — `qratio`/`asy` divide by a vanishing `qsca` (ill-conditioned near `m == 1`)
- **Where:** `mie-v1.m` lines 44-45 (`asy = 4/x2*sum(...)/qsca; qratio = qb/qsca`).
- **Issue:** When `npar == nmed` (`m = 1`) the coefficients nearly vanish.
  **Verified empirically with the port:** `qsca` does not reach exact zero — it
  underflows to ~`1e-32`. So `asy` and `qratio` are *finite but numerically
  indeterminate* (tiny ÷ tiny, with sign cancellation in the `asy1+asy2`
  numerator), **not** `NaN` as one might assume. Their values are essentially
  floating-point noise and can differ between MATLAB and SciPy.
- **Sev:** Low/edge. A physical degeneracy (no scattering ⇒ anisotropy
  undefined). Present in the corpus as `edge_m1`.
- **Default (bug-for-bug):** `mie(..., fix_nonscattering=False)` — the port
  **reproduces MATLAB's `NaN`** for `asy`/`qratio` (and hence
  `getMieScatter`'s `g` and `musp = mus*(1-NaN) = NaN`) whenever
  `qsca < 1e-20`. MATLAB reaches `NaN` via an exact `0/0`; the port would
  otherwise compute a finite ~1e-1 noise value (its `qsca` underflows to
  ~1e-32 rather than exactly 0), so the default explicitly returns `NaN` to
  match. The scattering efficiencies `qext/qsca/qabs` (sums of positive terms)
  agree across engines to ~1e-12 and are hard-compared.
- **Fix flag:** `fix_nonscattering=True` returns the finite computed values
  instead of `NaN`. This is an **intentional deviation**: the comparison engine,
  run with `--fix-nonscattering`, labels the affected rows **DEVIATION
  (flag=fix_nonscattering)** rather than FAIL. See risk **R8**.

## F3 — `getMieScatter` always prints to stdout, even as a library call
- **Where:** `getMieScatter-v1.m` line 63 (`fprintf('%0.3f %0.3f %0.6f %0.3f %0.3f \n', …)`).
- **Issue:** A pure computation function emits console output on every call —
  noise when used programmatically (e.g. the 226-point sweep).
- **Sev:** Low (I/O only, no numeric effect).
- **Default:** `get_mie_scatter` **suppresses** the line by default
  (`verbose=False`) — a documented I/O deviation, not a numeric one.
- **Fix flag:** `verbose=True` reproduces the exact line; `_report_line(...)`
  returns it as a string for optional formatting checks. See risk **R16**.

## F4 — complex `nmed` is latently unsupported (documented but broken)
- **Where:** `getMieScatter-v1.m` line 8 docstring ("npar and nmed can be
  imaginary numbers") vs. line 25 `x = pi*dia/(lambda/nmed)` feeding `mie`.
- **Issue:** If `nmed` is complex, `x` becomes complex. `mie` then evaluates
  `x > 0` (MATLAB compares real parts only, with subtle semantics) and
  `round(2 + x + 4*x^(1/3))` on a complex value, producing a complex/garbage
  `nmax`. The documented "imaginary medium" path does not actually work as a
  real physical model here. (An **absorbing particle** — complex `npar` with
  real `nmed` — *is* well-defined and fully supported/tested.)
- **Sev:** Medium as a latent trap; **out of scope** for the verified corpus.
- **Default:** Not guarded. The client-confirmed corpus keeps `nmed` **real**
  (medium non-absorbing), so `x` is real and the path is never exercised.
- **Fix flag:** none. Flagged here so the client knows complex-`nmed` inputs are
  outside the verified envelope. See VERIFICATION_NOTES.md §5.4.

## F5 — `mie` reuses the coefficient row `f(3,:)` as scratch
- **Where:** `mie-v1.m` line 39 (`f(3,:) = fn.*gn`) overwrites the `c_n` row of
  the matrix returned by `mie_abcd`.
- **Issue:** Harmless in-place reuse (the `c_n` row is not needed again in
  `mie`), but it makes the code harder to read and would bite a refactor.
- **Sev:** Cosmetic; no numeric effect.
- **Default:** The port computes a separate local `f3` and does **not** mutate
  the coefficient matrix. Numerically identical.
- **Fix flag:** n/a.

## F6 — `getMieScatter` comment references `Mie.m` (capital M) but calls `mie`
- **Where:** `getMieScatter-v1.m` line 14 comment `"Uses ... Mie.m"` vs line 27
  executable call `u = mie(m, x)'` (lowercase).
- **Issue:** A **documentation fossil**. In the upstream Jacques distribution
  the core file was named `Mie.m` (capital) on a case-insensitive (Windows/mac)
  filesystem, while the call is lowercase `mie` — which breaks on a
  case-sensitive filesystem (Linux/Octave). **In the delivered `harness/matlab_src/`
  this is NOT an active bug:** the file is `mie-v1.m` and the reference runner
  stages it as lowercase `mie.m`, matching the lowercase call. Only the *comment*
  still says `Mie.m`.
- **Sev:** None for the delivered code (cosmetic comment). Flagged because a
  naive re-import of the *original* capital-`Mie.m` file would break on Linux.
- **Default:** The port uses lowercase `mie` throughout; case-consistent by
  construction.
- **Fix flag:** n/a.

## Note on two claims raised in review (not defects in the delivered code)
- **"Undeclared `fv` in demoMie":** not present. `demoMie-v1.m` declares
  `vf = 0.05` (line 26) and passes `vf` to `getMieScatter` (line 39). The
  variable is `vf`, correctly declared and used; `fv` is only the *formal
  parameter name* inside `getMieScatter`. No undeclared-variable bug exists in
  the delivered `demoMie-v1.m`.
- **"Case-sensitive `Mie`/`mie` break":** see F6 — a comment fossil, not an
  active runtime break in the delivered files (the call is lowercase and matches
  the lowercase file).

---

**Net:** no numeric-correctness bug exists in the delivered original code for
the verified envelope. The two default deviations from MATLAB are (F3) I/O
suppression and (F2) the non-scattering NaN, both documented and neither
affecting a verified quantity; (F2)'s finite alternative is available behind
`fix_nonscattering` and surfaced as DEVIATION when used.
