"""Port of ``mie`` from ``harness/matlab_src/mie-v1.m`` (C. Mätzler, 2002).

Assembles the Mie scattering efficiencies from the coefficients returned by
:func:`mie_abcd`. Bug-for-bug faithful to the original.
"""
from __future__ import annotations

import numpy as np

from ._compat import NONSCATTER_QSCA_FLOOR, matlab_round
from .mie_abcd import mie_abcd


def mie(m: complex, x: float, fix_nonscattering: bool = False) -> np.ndarray:
    """Mie efficiencies for refractive-index ratio ``m`` and size parameter ``x``.

    Reference: ``harness/matlab_src/mie-v1.m`` lines 15-47; Bohren & Huffman (1983)
    pp. 103, 119-122, 477.

    Parameters
    ----------
    m : complex
        Relative refractive index ``m' + i·m''``.
    x : float
        Size parameter ``k·a``; must be ``>= 0``.
    fix_nonscattering : bool, optional
        Controls the degenerate ``m == 1`` (``npar == nmed``) case where the
        particle does not scatter. **Default ``False`` reproduces the original
        MATLAB behaviour bug-for-bug**: ``qsca`` collapses to (near) zero and
        ``asy``/``qratio`` are returned as ``NaN`` (the ``0/0`` form MATLAB
        yields). Set ``True`` to instead return the finite floating-point values
        the raw arithmetic produces (~1e-1 noise) — an *intentional deviation*
        from the original, logged as finding F2 (risk **R8**).

    Returns
    -------
    numpy.ndarray
        Real length-9 vector
        ``[real(m), imag(m), x, qext, qsca, qabs, qb, asy, qratio]``.

    Notes
    -----
    * ``x == 0`` returns ``[m', m'', 0,0,0,0,0,0, 1.5]`` (singularity guard;
      the ``1.5`` in the ``qratio`` slot is hard-coded in the original —
      line 16).
    * ``x < 0`` has **no branch** in the original: MATLAB raises
      *"Output argument 'result' not assigned"*. Negative ``x`` is unphysical
      and excluded from the corpus; this port raises ``ValueError`` to mirror
      the failure (risk **R9**).
    * The backscatter uses the **conjugate** transpose ``q*q'`` for a complex
      scalar, i.e. ``|q|^2`` (risk **R3**), not ``q^2``.
    * When ``m == 1`` (``npar == nmed``) the coefficients nearly vanish and
      ``qsca`` underflows to ~1e-32 (not exact 0). ``asy``/``qratio`` are then
      finite but numerically indeterminate (tiny ÷ tiny); replicated faithfully.
      The comparison engine reports them as non-gating INFO when the reference
      ``qsca < 1e-20`` (risk **R8**).
    """
    if x == 0:                                                    # line 15
        # Avoid the singularity at x = 0 (line 16).
        return np.array([np.real(m), np.imag(m),
                         0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.5], dtype=float)
    if x < 0:
        # Original leaves `result` unassigned -> MATLAB error (risk R9).
        raise ValueError(
            "mie: x must be >= 0 (original MATLAB leaves 'result' unassigned "
            "for x < 0)")

    # ---- normal situation, x > 0 (lines 18-46) --------------------------
    nmax = int(matlab_round(2 + x + 4 * x ** (1.0 / 3.0)))        # line 18
    n1 = nmax - 1                                                 # line 19
    n = np.arange(1, nmax + 1, dtype=float)                       # line 20
    cn = 2 * n + 1
    c1n = n * (n + 2) / (n + 1)
    c2n = cn / n / (n + 1)
    x2 = x * x                                                    # line 21

    f = mie_abcd(m, x)                                            # line 22
    anp = np.real(f[0, :])                                        # line 23
    anpp = np.imag(f[0, :])
    bnp = np.real(f[1, :])                                        # line 24
    bnpp = np.imag(f[1, :])

    # Displaced arrays for the asymmetry parameter (lines 25-29, p. 120).
    # Preallocated zeros; columns 0:n1 hold orders 2..nmax; last column stays 0.
    g1 = np.zeros((4, nmax), dtype=float)
    g1[0, :n1] = anp[1:nmax]                                      # line 26
    g1[1, :n1] = anpp[1:nmax]                                     # line 27
    g1[2, :n1] = bnp[1:nmax]                                      # line 28
    g1[3, :n1] = bnpp[1:nmax]                                     # line 29

    dn = cn * (anp + bnp)                                         # line 30
    qext = 2 * np.sum(dn) / x2                                    # lines 31-32

    en = cn * (anp * anp + anpp * anpp + bnp * bnp + bnpp * bnpp)  # line 33
    qsca = 2 * np.sum(en) / x2                                    # lines 34-35
    qabs = qext - qsca                                            # line 36

    fn = (f[0, :] - f[1, :]) * cn                                 # line 37
    gn = (-1.0) ** n                                              # line 38
    f3 = fn * gn                                                  # line 39 (f(3,:))
    q = np.sum(f3)                                                # line 40
    # Conjugate transpose on a complex scalar: q*q' = |q|^2 (risk R3, line 41).
    qb = float(np.real(q * np.conj(q)) / x2)

    asy1 = c1n * (anp * g1[0, :] + anpp * g1[1, :]
                  + bnp * g1[2, :] + bnpp * g1[3, :])             # line 42
    asy2 = c2n * (anp * bnp + anpp * bnpp)                        # line 43
    if qsca < NONSCATTER_QSCA_FLOOR and not fix_nonscattering:
        # Non-scattering degeneracy: reproduce MATLAB's NaN (0/0) by default
        # (bug-for-bug, finding F2 / risk R8).
        asy = np.nan
        qratio = np.nan
    else:
        with np.errstate(divide="ignore", invalid="ignore"):
            asy = 4 / x2 * np.sum(asy1 + asy2) / qsca             # line 44
            qratio = qb / qsca                                   # line 45

    return np.array([np.real(m), np.imag(m), x,
                     qext, qsca, qabs, qb, asy, qratio], dtype=float)  # line 46
