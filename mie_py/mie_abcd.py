"""Port of ``mie_abcd`` from ``harness/matlab_src/mie_abcd-v1.m`` (C. Mätzler, 2002).

Computes the Mie coefficients ``a_n, b_n, c_n, d_n`` for orders ``n = 1 … nmax``.
Bug-for-bug faithful to the original; intentional deviations are documented in
docs/ORIGINAL_CODE_FINDINGS.md and the divergence handling in docs/VERIFICATION_NOTES.md
section 3.
"""
from __future__ import annotations

import numpy as np
from scipy.special import jv, yv

from ._compat import matlab_round


def mie_abcd(m: complex, x: float) -> np.ndarray:
    """Mie coefficient matrix ``[a_n; b_n; c_n; d_n]`` for ``n = 1 … nmax``.

    Reference: ``harness/matlab_src/mie_abcd-v1.m`` lines 10-28; Bohren & Huffman (1983)
    pp. 100, 477.

    Parameters
    ----------
    m : complex
        Relative refractive index ``npar/nmed`` (``m' + i·m''``); the imaginary
        part is absorption. May be real-valued.
    x : float
        Size parameter ``k·a`` (must be ``> 0``; ``mie`` handles ``x == 0``
        before ever calling this function).

    Returns
    -------
    numpy.ndarray
        Complex array of shape ``(4, nmax)``; rows are ``a_n, b_n, c_n, d_n``.

    Notes
    -----
    * ``besselj``/``bessely`` at half-integer order are reproduced with
      ``scipy.special.jv``/``yv`` scaled by ``sqrt(pi/2/·)`` exactly as the
      original (risk **R2**). ``jv`` is used with a complex argument ``z = m·x``
      for absorbing particles; ``yv`` is only ever evaluated at the real
      argument ``x``.
    * The bare ``i`` in the MATLAB source is the imaginary unit (risk **R10**),
      here ``1j``.
    """
    # nmax: MATLAB round() is half-away-from-zero, not banker's (risk R1).
    nmax = int(matlab_round(2 + x + 4 * x ** (1.0 / 3.0)))         # line 10

    n = np.arange(1, nmax + 1, dtype=float)                        # line 11
    nu = n + 0.5
    z = m * x
    m2 = m * m

    sqx = np.sqrt(0.5 * np.pi / x)                                 # line 12
    sqz = np.sqrt(0.5 * np.pi / z)   # complex when z is complex

    bx = jv(nu, x) * sqx                                           # line 13
    bz = jv(nu, z) * sqz                                           # line 14 (complex)
    yx = yv(nu, x) * sqx                                           # line 15
    hx = bx + 1j * yx                                              # line 16

    # Downshifted sequences seeded with the n = 0 closed forms (lines 17-20).
    b1x = np.concatenate(([np.sin(x) / x], bx[:nmax - 1]))
    b1z = np.concatenate(([np.sin(z) / z], bz[:nmax - 1]))
    y1x = np.concatenate(([-np.cos(x) / x], yx[:nmax - 1]))
    h1x = b1x + 1j * y1x

    ax = x * b1x - n * bx                                          # line 21
    az = z * b1z - n * bz                                          # line 22
    ahx = x * h1x - n * hx                                         # line 23

    an = (m2 * bz * ax - bx * az) / (m2 * bz * ahx - hx * az)      # line 24
    bn = (bz * ax - bx * az) / (bz * ahx - hx * az)               # line 25
    cn = (bx * ahx - hx * ax) / (bz * ahx - hx * az)              # line 26
    dn = m * (bx * ahx - hx * ax) / (m2 * bz * ahx - hx * az)     # line 27

    return np.vstack((an, bn, cn, dn))                            # line 28
