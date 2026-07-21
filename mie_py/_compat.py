"""MATLAB-compatibility helpers shared by the Mie port.

Centralizes the small semantic differences between MATLAB and NumPy that would
otherwise silently corrupt results. See docs/VERIFICATION_NOTES.md section 3 (risk
table) for the full catalogue.
"""
from __future__ import annotations

import numpy as np

# Below this scattering efficiency the particle is treated as non-scattering:
# qsca underflows toward zero and the anisotropy ratios (asy, qratio, g) become
# a 0/0 indeterminate form. See risk R8 / finding F2. Must match
# `non_scattering_qsca_floor` in harness/tolerances.yaml.
NONSCATTER_QSCA_FLOOR = 1.0e-20


def matlab_round(v: float) -> float:
    """Replicate MATLAB ``round``: round half **away from zero**.

    NumPy's ``np.round``/``round`` use banker's rounding (round-half-to-even),
    so ``round(2.5)`` is ``2`` in NumPy but ``3`` in MATLAB. In the Mie code
    ``nmax = round(2 + x + 4*x^(1/3))`` sets the coefficient-array length; a
    one-off here changes every downstream result (divergence risk **R1**).

    For the Mie use the argument is always positive, but this implementation is
    sign-correct for completeness.

    Parameters
    ----------
    v : float
        Value to round.

    Returns
    -------
    float
        ``sign(v) * floor(abs(v) + 0.5)``.
    """
    return float(np.sign(v) * np.floor(np.abs(v) + 0.5))
