"""Freeze a committed golden dataset from the MATLAB reference outputs so the
pytest suite runs standalone (no MATLAB/Octave needed in CI).

Run once locally after `harness/run_reference.m`:  python tests/build_golden.py
Writes tests/golden/scalars.json (all mie + getMieScatter) and
tests/golden/coeffs.npz (a representative subset of mie_abcd matrices).
"""
import json
import os

import numpy as np
import scipy.io as sio

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
REF = os.path.join(_ROOT, "reference_outputs")
OUT = os.path.join(_HERE, "golden")
os.makedirs(OUT, exist_ok=True)


def sl(v):
    return [str(x).strip() for x in np.atleast_1d(v)]


def main():
    dm = sio.loadmat(os.path.join(REF, "ref_mie.mat"), squeeze_me=True)
    ids = sl(dm["ids"])
    m = np.atleast_1d(dm["m"]).astype(complex)
    x = np.atleast_1d(dm["x"]).astype(float)
    res = np.atleast_2d(dm["results"]).astype(float)
    mie = [{"id": ids[i], "m": [m[i].real, m[i].imag], "x": float(x[i]),
            "result": res[i].tolist()} for i in range(len(ids))]

    dg = sio.loadmat(os.path.join(REF, "ref_getMieScatter.mat"), squeeze_me=True)
    gid = sl(dg["ids"])
    lam = np.atleast_1d(dg["lambda"]).astype(float)
    dia = np.atleast_1d(dg["dia"]).astype(float)
    fv = np.atleast_1d(dg["fv"]).astype(float)
    npar = np.atleast_1d(dg["npar"]).astype(complex)
    nmed = np.real(np.atleast_1d(dg["nmed"]).astype(complex))
    gms = [{"id": gid[i], "lambda": float(lam[i]), "dia": float(dia[i]),
            "fv": float(fv[i]), "npar": [npar[i].real, npar[i].imag],
            "nmed": float(nmed[i]), "musgp": np.atleast_2d(dg["results"])[i].tolist()}
           for i in range(len(gid))]

    with open(os.path.join(OUT, "scalars.json"), "w", encoding="utf-8") as fh:
        json.dump({"source": "MATLAB reference (run_reference.m)",
                   "mie": mie, "getMieScatter": gms}, fh)

    # coeff subset: edges + a spread of sweeps
    da = sio.loadmat(os.path.join(REF, "ref_mie_abcd.mat"), squeeze_me=True)
    aid = sl(da["ids"])
    am = np.atleast_1d(da["m"]).astype(complex)
    ax = np.atleast_1d(da["x"]).astype(float)
    coeffs = np.asarray(da["coeffs"], dtype=object).ravel()
    want = [i for i, fid in enumerate(aid)
            if fid.startswith("edge") or fid.startswith("typ")
            or fid in ("sweep_0001", "sweep_0050", "sweep_0100",
                       "sweep_0150", "sweep_0200")]
    store = {"__ids__": np.array([aid[i] for i in want], dtype=object),
             "__m__": np.array([am[i] for i in want], dtype=complex),
             "__x__": np.array([ax[i] for i in want], dtype=float)}
    for j, i in enumerate(want):
        store[f"c{j}"] = np.asarray(coeffs[i])
    np.savez_compressed(os.path.join(OUT, "coeffs.npz"), **store)
    print(f"golden: {len(mie)} mie, {len(gms)} getMieScatter, "
          f"{len(want)} mie_abcd matrices")


if __name__ == "__main__":
    main()
