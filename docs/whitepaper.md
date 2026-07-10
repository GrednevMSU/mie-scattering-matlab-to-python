# Whitepaper — Verified numerical migration (method) *(placeholder)*

> Placeholder for the full methodology write-up. The complete method is already
> documented across `VERIFICATION_NOTES.md` (risk table, tolerance rationale,
> corpus design) and `ORIGINAL_CODE_FINDINGS.md` (deviations). This document will
> consolidate them into a standalone narrative.

Planned outline:

1. **Problem** — why "it runs in Python" is not proof of a correct port.
2. **Reference-as-data** — seeding a fixture corpus before porting so the test
   set cannot be biased by the port; provenance via SHA-256 and a recorded seed.
3. **Divergence taxonomy** — the concrete ways MATLAB and NumPy/SciPy disagree
   (integer rounding, half-integer complex-argument Bessel, conjugate transpose,
   non-scattering singularities) and how each is handled.
4. **Tolerance model** — per-output absolute-OR-relative bounds with written
   justification; branch-tagged verdicts; significance-aware reporting.
5. **Multi-engine witnesses** — MATLAB + Octave + independent algorithm.
6. **Reproducibility** — one-command harness, Docker, CI, committed golden.

_Status: to be written._
