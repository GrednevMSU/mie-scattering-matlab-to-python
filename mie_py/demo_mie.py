"""Port of the ``demoMie`` script (``harness/matlab_src/demoMie-v1.m``, S. Jacques 2009).

Plotting/console driver — **excluded from numerical verification** (risk R16).
Included so the migration mirrors the original file-for-file. The numeric core
it exercises is identical to repeated :func:`get_mie_scatter` calls, which are
verified directly.

Run as a script: ``python -m mie_py.demo_mie``
"""
from __future__ import annotations

import numpy as np

from .get_mie_scatter import get_mie_scatter


def run_sweep(lambdas: np.ndarray, diameters: np.ndarray,
              vf: float = 0.05, npar: complex = 1.33,
              nmed: complex = 1.0) -> np.ndarray:
    """Replicate the ``demoMie`` sweep loop (lines building ``musgp``).

    Returns an array of shape ``(len(lambdas), len(diameters), 3)`` holding
    ``[mus, g, musp]`` for each (wavelength, diameter) pair.
    """
    out = np.zeros((len(lambdas), len(diameters), 3))
    for j, dia in enumerate(diameters):
        for i, lam in enumerate(lambdas):
            out[i, j, :] = get_mie_scatter(lam, dia, vf, npar, nmed)
    return out


def main() -> None:
    """Reproduce ``demoMie``: sweep water spheres in air and plot."""
    import matplotlib.pyplot as plt  # local import: not needed for verification

    nmed = 1.0      # medium refractive index (air)
    npar = 1.33     # particle refractive index (water)
    vf = 0.05       # volume fraction
    lambdas = np.arange(0.5, 14.0 + 1e-9, 0.1)   # [µm]  (matches 0.5:0.1:14)
    diameters = np.array([5.0])                  # [µm]

    musgp = run_sweep(lambdas, diameters, vf, npar, nmed)

    ynames = [r"$\mu_s$ [cm$^{-1}$]", r"$g$ [-]", r"$\mu_s'$ [cm$^{-1}$]"]
    fig, axes = plt.subplots(3, 1, figsize=(7, 9))
    colors = "rgb"
    for k in range(3):
        ax = axes[k]
        for j, dia in enumerate(diameters):
            ax.plot(lambdas, musgp[:, j, k], colors[j] + "-",
                    label="dia = %0.3f um" % dia)
        ax.set_xlabel(r"wavelength $\lambda$ [$\mu$m]")
        ax.set_ylabel(ynames[k])
        ax.legend()
    fig.tight_layout()
    plt.show()
    print("done")


if __name__ == "__main__":
    main()
