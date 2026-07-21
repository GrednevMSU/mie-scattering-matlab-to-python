"""Shared pytest fixtures + tolerance-aware comparison helper.

Golden reference values (frozen from the MATLAB run, tests/golden/) let the
suite run standalone with no MATLAB/Octave. Tolerances come from the single
source of truth, harness/tolerances.yaml.
"""
import json
import os
import sys

import numpy as np
import pytest
import yaml

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
# make the package importable whether or not it is pip-installed
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


@pytest.fixture(scope="session")
def tolerances():
    with open(os.path.join(_ROOT, "harness", "tolerances.yaml"), encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@pytest.fixture(scope="session")
def golden_scalars():
    with open(os.path.join(_HERE, "golden", "scalars.json"), encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="session")
def golden_coeffs():
    return np.load(os.path.join(_HERE, "golden", "coeffs.npz"), allow_pickle=True)


@pytest.fixture(scope="session")
def agree():
    return _agree


def _agree(ref, py, atol, rtol):
    """Element-wise PASS iff (|err| <= atol) OR (rel <= rtol) OR NaN==NaN OR
    same-signed Inf==Inf. Mirrors the harness rule. Returns (ok, max_abs,
    max_rel)."""
    ref = np.asarray(ref, dtype=float).ravel()
    py = np.asarray(py, dtype=float).ravel()
    with np.errstate(invalid="ignore", divide="ignore"):
        abs_err = np.abs(py - ref)
        denom = np.abs(ref)
        rel = np.where(denom > 0, abs_err / denom, np.inf)
        both_nan = np.isnan(ref) & np.isnan(py)
        both_inf = np.isinf(ref) & np.isinf(py) & (np.sign(ref) == np.sign(py))
        ok = both_nan | both_inf | (abs_err <= atol) | (rel <= rtol)
        fin_abs = abs_err[np.isfinite(abs_err) & ~both_nan]
        fin_rel = rel[np.isfinite(rel) & ~both_nan]
    return (bool(np.all(ok)),
            float(np.max(fin_abs)) if fin_abs.size else 0.0,
            float(np.max(fin_rel)) if fin_rel.size else 0.0)
