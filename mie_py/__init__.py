"""Python port of the Mätzler (2002) Mie scattering routines + Jacques/Brown
``getMieScatter`` wrapper.

Public API mirrors the original MATLAB functions (see NAME_MAP.md):

    mie_abcd(m, x)            -> (4, nmax) complex   (matlab_src/mie_abcd-v1.m)
    mie(m, x)                 -> length-9 real       (matlab_src/mie-v1.m)
    get_mie_scatter(...)      -> length-3 real       (matlab_src/getMieScatter-v1.m)

Intentional deviations from the originals are logged in ORIGINAL_CODE_FINDINGS.md;
numeric-semantic divergence handling is documented in VERIFICATION_NOTES.md §3.
"""
from __future__ import annotations

from ._compat import matlab_round
from .get_mie_scatter import get_mie_scatter
from .mie import mie
from .mie_abcd import mie_abcd

__all__ = ["mie", "mie_abcd", "get_mie_scatter", "matlab_round"]
