"""Port of ``getMieScatter`` from ``harness/matlab_src/getMieScatter-v1.m``
(S. Jacques 2009; corrections R. Brown 2017).

Converts a single Mie result into tissue-optics coefficients
``[mus, g, musp]``.
"""
from __future__ import annotations

import numpy as np

from .mie import mie


def _report_line(lambda_: float, dia: float, rho: float,
                 mus: float, g: float) -> str:
    """Reproduce the exact stdout line from the original (line 63).

    ``fprintf('%0.3f %0.3f %0.6f %0.3f %0.3f \\n', lambda, dia, rho, mus, g)``
    """
    return "%0.3f %0.3f %0.6f %0.3f %0.3f \n" % (lambda_, dia, rho, mus, g)


def get_mie_scatter(lambda_: float, dia: float, fv: float,
                    npar: complex, nmed: complex,
                    verbose: bool = False,
                    fix_nonscattering: bool = False) -> np.ndarray:
    """Scattering / anisotropy / reduced-scattering for a sphere suspension.

    Reference: ``harness/matlab_src/getMieScatter-v1.m`` lines 21-65.

    Parameters
    ----------
    lambda_ : float
        Wavelength in the ambient medium [µm]. (Named ``lambda_`` because
        ``lambda`` is a Python keyword.)
    dia : float
        Sphere diameter [µm].
    fv : float
        Volume fraction of spheres in the medium [-].
    npar : complex
        Particle refractive index (may be complex = absorbing).
    nmed : complex
        Medium refractive index (may be complex; the verified corpus keeps it
        real — see docs/ORIGINAL_CODE_FINDINGS.md finding F4 on complex ``nmed``).
    verbose : bool, optional
        If ``True``, print the original's stdout report line (line 63). The
        original **always** prints; this port suppresses it by default as a
        documented I/O deviation (risk **R16**). Numeric output is unaffected.
    fix_nonscattering : bool, optional
        Passed through to :func:`mie`. Default ``False`` reproduces MATLAB's
        ``NaN`` anisotropy (and hence ``musp = mus*(1-NaN) = NaN``) when
        ``npar == nmed``; ``True`` returns the finite values (finding F2).

    Returns
    -------
    numpy.ndarray
        Real length-3 vector ``[mus, g, musp]``:
        ``mus`` scattering coefficient [cm^-1], ``g`` anisotropy [-],
        ``musp`` reduced scattering coefficient [cm^-1].
    """
    # Medium is non-absorbing in the verified envelope: a real-valued nmed
    # keeps the size parameter x real. Coercing a stray complex(imag=0) avoids
    # a complex x (finding F4) which would break mie's x<0 branch. A genuinely
    # complex nmed is out of scope and left as-is (will surface as an error).
    if isinstance(nmed, complex) and nmed.imag == 0.0:
        nmed = nmed.real
    if isinstance(nmed, np.complexfloating) and np.imag(nmed) == 0.0:
        nmed = float(np.real(nmed))

    Vsphere = 4.0 / 3.0 * np.pi * (dia / 2.0) ** 3   # sphere volume, line 21
    rho = fv / Vsphere                               # #/µm^3, line 22

    m = npar / nmed                                  # index ratio, line 24
    x = np.pi * dia / (lambda_ / nmed)               # size parameter, line 25

    u = mie(m, x, fix_nonscattering=fix_nonscattering)  # Mätzler subroutine, line 27
    qsca = u[4]                                       # Qsca, line 30
    g = u[7]                                          # anisotropy, line 31

    A = np.pi * dia ** 2 / 4.0                        # cross-section [µm^2], line 33
    sigma_s = qsca * A                                # scattering x-section, line 34
    mus = sigma_s * rho * 1e4                         # scattering coeff [cm^-1], line 35
    musp = mus * (1.0 - g)                            # reduced coeff [cm^-1], line 36

    if verbose:
        print(_report_line(lambda_, dia, rho, mus, g), end="")

    # real([mus g musp]): discard any imaginary residue (risk R13, line 65).
    return np.real(np.array([mus, g, musp]))
