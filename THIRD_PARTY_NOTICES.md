# Third-party notices

The files in **`harness/matlab_src/`** are **not** original to this repository. They are
the third-party MATLAB code whose Python port and verification this project
provides. They are included unmodified for reproducibility of the verification.

## Original works

| File(s) in `harness/matlab_src/` | Author(s) | Year | Source |
|---|---|---|---|
| `mie-v1.m`, `mie_abcd-v1.m` | Christian Mätzler (Institute of Applied Physics, University of Bern) | 2002 | *MATLAB Functions for Mie Scattering and Absorption*, IAP Research Report No. 2002-08 |
| `getMieScatter-v1.m`, `demoMie-v1.m` | Steven Jacques (Oregon Medical Laser Center); corrections by Rob Brown (Rockwell Collins) | 2009 / 2017 | Oregon Medical Laser Center (omlc.org) |

Sources / references:
- Mätzler report (PDF): <https://omlc.org/software/mie/maetzlermie/Maetzler2002.pdf>
- OMLC Mie software page: <https://omlc.org/software/mie/>
- Underlying algorithm: C. F. Bohren & D. R. Huffman, *Absorption and Scattering
  of Light by Small Particles*, Wiley (1983), pp. 100, 103, 119–122, 477.

Author attribution is preserved verbatim in the header comment of every ported
file's docstring (each `mie_py/*.py` cites the originating `harness/matlab_src`
file, author and year).

## ⚠️ License status of the original code — UNRESOLVED, please read

As of this writing (verified July 2026 against omlc.org and the published
report), **the original MATLAB code carries no explicit open-source license**
(no MIT/BSD/GPL/Apache text, no formal terms-of-use). It was published as an
academic research report and as educational code on omlc.org. The OMLC site
describes the code as prepared and shared by the authors and, for the hosted
material, notes that the authors gave permission to distribute it; use is
conventionally permitted **with citation/attribution**, but this is an academic
courtesy, **not a formal license grant**.

**Implication:** redistributing `harness/matlab_src/` in a public repository relies on
that customary academic permission plus attribution. This is common practice for
this widely-circulated code, but it is **not the same as a formal license**, and
the repository author has **not** obtained written redistribution permission.

**Options (decide before wider distribution):**
1. **Keep `harness/matlab_src/` with attribution** (current state) — pragmatic and
   common, low but non-zero risk; this notice documents the provenance.
2. **Obtain explicit permission** from C. Mätzler / OMLC (S. Jacques) to
   redistribute, and record it here.
3. **Remove `harness/matlab_src/`** and have each client supply the original files
   themselves; the harness then runs against their copy. The Python port and
   verification code (MIT) are unaffected.

The MIT `LICENSE` in this repository applies **only** to the author's own work
(the port, the harness, docs, reports) — **not** to `harness/matlab_src/`.

## Redistributed reference data

`reference_outputs/*.mat` and `tests/golden/*` are numerical **outputs** computed
by running the original code; they are data, not the original source, and are
included so the Python side can be verified without a MATLAB/Octave installation.
