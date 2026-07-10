"""mie(m, x) reproduces the MATLAB golden 9-vector within tolerances.yaml."""
import json
import os

import pytest

from mie_py import mie

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "golden", "scalars.json"), encoding="utf-8") as _fh:
    _MIE = json.load(_fh)["mie"]

OUTPUTS = ["real_m", "imag_m", "x", "qext", "qsca", "qabs", "qb", "asy", "qratio"]


@pytest.mark.parametrize("case", _MIE, ids=lambda c: c["id"])
def test_mie_matches_reference(case, tolerances, agree):
    m = complex(*case["m"])
    py = mie(m, case["x"])          # default: reproduces MATLAB NaN at m=1
    ref = case["result"]
    specs = tolerances["functions"]["mie"]["outputs"]
    failures = []
    for j, name in enumerate(OUTPUTS):
        spec = specs[name]
        ok, mabs, mrel = agree(ref[j], py[j],
                               float(spec["max_abs_err"]), float(spec["max_rel_err"]))
        if not ok:
            failures.append(f"{name}: ref={ref[j]:.6g} py={py[j]:.6g} "
                            f"abs={mabs:.2e} rel={mrel:.2e}")
    assert not failures, f"{case['id']}: " + "; ".join(failures)
