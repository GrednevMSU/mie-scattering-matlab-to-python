"""get_mie_scatter(...) reproduces the MATLAB golden [mus, g, musp]."""
import json
import os

import pytest

from mie_py import get_mie_scatter

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "golden", "scalars.json"), encoding="utf-8") as _fh:
    _GMS = json.load(_fh)["getMieScatter"]

OUTPUTS = ["mus", "g", "musp"]


@pytest.mark.parametrize("case", _GMS, ids=lambda c: c["id"])
def test_get_mie_scatter_matches_reference(case, tolerances, agree):
    npar = complex(*case["npar"])
    py = get_mie_scatter(case["lambda"], case["dia"], case["fv"], npar, case["nmed"])
    ref = case["musgp"]
    specs = tolerances["functions"]["getMieScatter"]["outputs"]
    failures = []
    for j, name in enumerate(OUTPUTS):
        spec = specs[name]
        ok, mabs, mrel = agree(ref[j], py[j],
                               float(spec["max_abs_err"]), float(spec["max_rel_err"]))
        if not ok:
            failures.append(f"{name}: ref={ref[j]:.6g} py={py[j]:.6g} "
                            f"abs={mabs:.2e} rel={mrel:.2e}")
    assert not failures, f"{case['id']}: " + "; ".join(failures)
