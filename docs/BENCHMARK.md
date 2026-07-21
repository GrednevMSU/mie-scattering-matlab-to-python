# Benchmark — `mie()` timing (MATLAB vs Python)

Single-machine, single-call timing of the core `mie()` routine across representative Bessel series lengths. **Honest numbers: read the methodology and caveats.**

## Environment

- Machine: Apple M1 (macOS-26.5.1-arm64-arm-64bit-Mach-O)
- Python: 3.14.6, numpy 2.5.1, scipy 1.18.0
- Reference engine: MATLAB 25.1 (MACA64)

## Methodology

- Python: `timeit`, best of 7 runs of 2000 calls each, with a warmup; the minimum per-call time is reported (standard for microbenchmarks).
- MATLAB: `timeit()` (built-in warmup + robust estimate).
- Fixed input `m = (1.4+0.01j)`, size parameters x = 1, 10, 50, 100, 150.
- Results **vary** with CPU, BLAS/LAPACK build, and system load. Treat absolute values as indicative, ratios as more stable.

## Results

| x | nmax | Python [µs] | MATLAB [µs] | ratio (py / matlab) |
|---|---|---|---|---|
| 1 | 7 | 55.9 | 318.9 | 0.18× |
| 10 | 21 | 114.0 | 408.8 | 0.28× |
| 50 | 67 | 335.1 | 593.8 | 0.56× |
| 100 | 121 | 1524.5 | 1602.2 | 0.95× |
| 150 | 173 | 1743.1 | 1760.6 | 0.99× |

![benchmark](../bench/figures/benchmark.png)

## Interpretation

- Across these sizes the Python port is on average **0.48× the MATLAB time** (i.e. 52% faster). This is a per-call latency comparison of a scalar routine; neither implementation is vectorized across many particles here.
- The Python port is already vectorized over Bessel orders (numpy array ops), matching the original MATLAB structure; no hand-tuned acceleration was added. For batch workloads, vectorizing `mie()` over many `x` at once would help both sides and is left as documented future work.
- The point of this project is **numerical equivalence**, not speed; timing is provided for transparency.
