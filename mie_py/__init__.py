"""Python port of the Mätzler (2002) Mie scattering routines + Jacques/Brown
``getMieScatter`` wrapper.

Public API mirrors the original MATLAB functions (see docs/NAME_MAP.md):

    mie_abcd(m, x)            -> (4, nmax) complex   (harness/matlab_src/mie_abcd-v1.m)
    mie(m, x)                 -> length-9 real       (harness/matlab_src/mie-v1.m)
    get_mie_scatter(...)      -> length-3 real       (harness/matlab_src/getMieScatter-v1.m)

Intentional deviations from the originals are logged in docs/ORIGINAL_CODE_FINDINGS.md;
numeric-semantic divergence handling is documented in docs/VERIFICATION_NOTES.md §3.
"""
from __future__ import annotations

from ._compat import matlab_round
from .get_mie_scatter import get_mie_scatter
from .mie import mie
from .mie_abcd import mie_abcd


def _version() -> str:
    try:
        from importlib.metadata import PackageNotFoundError, version
        try:
            return version("mie-scattering-verified")
        except PackageNotFoundError:
            pass
    except Exception:  # pragma: no cover
        pass
    import os
    vf = os.path.join(os.path.dirname(os.path.dirname(__file__)), "VERSION")
    try:
        with open(vf, encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:  # pragma: no cover
        return "0.0.0"


__version__ = _version()
__all__ = ["mie", "mie_abcd", "get_mie_scatter", "matlab_round", "__version__"]
