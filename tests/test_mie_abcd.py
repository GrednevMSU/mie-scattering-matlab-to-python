"""mie_abcd(m, x) reproduces the MATLAB golden coefficient matrices.

Compares real and imaginary parts against the mie_abcd tolerances, and gates on
identical shape first (nmax rounding, risk R1).
"""
import os

import numpy as np
import pytest

from mie_py import mie_abcd

_HERE = os.path.dirname(os.path.abspath(__file__))
_G = np.load(os.path.join(_HERE, "golden", "coeffs.npz"), allow_pickle=True)
_IDS = list(_G["__ids__"])
_M = _G["__m__"]
_X = _G["__x__"]
_CASES = list(range(len(_IDS)))


@pytest.mark.parametrize("k", _CASES, ids=lambda k: str(_IDS[k]))
def test_mie_abcd_matches_reference(k, tolerances, agree):
    ref = np.asarray(_G[f"c{k}"])
    py = mie_abcd(complex(_M[k]), float(_X[k]))
    assert py.shape == ref.shape, (
        f"{_IDS[k]}: shape/nmax mismatch py={py.shape} ref={ref.shape} (R1)")
    specs = tolerances["functions"]["mie_abcd"]["outputs"]
    ok_re, mabs_re, mrel_re = agree(np.real(ref), np.real(py),
                                    float(specs["coeff_re"]["max_abs_err"]),
                                    float(specs["coeff_re"]["max_rel_err"]))
    ok_im, mabs_im, mrel_im = agree(np.imag(ref), np.imag(py),
                                    float(specs["coeff_im"]["max_abs_err"]),
                                    float(specs["coeff_im"]["max_rel_err"]))
    assert ok_re, f"{_IDS[k]} coeff_re: abs={mabs_re:.2e} rel={mrel_re:.2e}"
    assert ok_im, f"{_IDS[k]} coeff_im: abs={mabs_im:.2e} rel={mrel_im:.2e}"
