"""Edge-branch unit tests: x==0 exact row, NaN policy (default + flag),
out-of-domain x<0 raises. See docs/VERIFICATION_NOTES.md (R8, R9) and
docs/ORIGINAL_CODE_FINDINGS.md (F2)."""
import numpy as np
import pytest

from mie_py import get_mie_scatter, mie


def test_x0_returns_exact_special_row():
    # mie-v1.m line 16: result = [re(m) im(m) 0 0 0 0 0 0 1.5]
    out = mie(1.33 + 0j, 0.0)
    expected = np.array([1.33, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.5])
    assert np.array_equal(out, expected), "x==0 special row must be bit-exact"


def test_x0_complex_m_exact():
    out = mie(1.4 + 0.1j, 0.0)
    assert out[0] == 1.4 and out[1] == 0.1 and out[8] == 1.5
    assert np.array_equal(out[2:8], np.zeros(6))


def test_nan_policy_default_reproduces_matlab():
    # m == 1 (npar == nmed): non-scattering -> MATLAB yields NaN anisotropy.
    out = mie(1.0 + 0j, 10.0)
    assert np.isnan(out[7]), "asy must be NaN by default at m=1 (F2)"
    assert np.isnan(out[8]), "qratio must be NaN by default at m=1 (F2)"


def test_nan_policy_getmiescatter_default():
    musp = get_mie_scatter(0.633, 1.0, 0.05, 1.33 + 0j, 1.33)[2]
    assert np.isnan(musp), "musp must be NaN by default when npar==nmed (F2)"


def test_fix_nonscattering_flag_gives_finite():
    out = mie(1.0 + 0j, 10.0, fix_nonscattering=True)
    assert np.isfinite(out[7]), "asy must be finite with fix_nonscattering=True"
    assert np.isfinite(out[8]), "qratio must be finite with fix_nonscattering=True"
    musp = get_mie_scatter(0.633, 1.0, 0.05, 1.33 + 0j, 1.33,
                           fix_nonscattering=True)[2]
    assert np.isfinite(musp)


def test_scattering_case_unaffected_by_flag():
    a = mie(1.33 + 0j, 5.0)
    b = mie(1.33 + 0j, 5.0, fix_nonscattering=True)
    assert np.allclose(a, b), "flag must not change ordinary scattering results"


def test_negative_x_raises():
    # x<0 hits neither branch in the original -> MATLAB errors; port raises.
    with pytest.raises(ValueError):
        mie(1.33 + 0j, -1.0)
