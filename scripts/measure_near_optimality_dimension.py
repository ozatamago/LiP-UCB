"""Near-optimality dimension of each benchmark, measured the same way.

d_near is the growth exponent of the eps/(8L)-packing number of the
2eps-optimal set. Greedy packing is quadratic and does not scale to two
dimensions, so the count here is the number of cells of a grid of side
r = eps/(8L) that meet the set. Cell counting and packing differ by a factor
that depends on the dimension but not on eps, so the exponent -- which is all
d_near is -- is unchanged. The one-dimensional values are known from the
greedy computation and are reproduced here as a check on the substitution.

Usage:
    lipucb/bin/python scripts/measure_near_optimality_dimension.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

from lipucb.experiment.registry import BENCHMARKS, make_benchmark

KAPPA = 2.0
EXPONENTS_1D = range(2, 11)
EXPONENTS_2D = range(2, 9)          # 2^-8 already needs a 2e4 x 2e4 scan
KNOWN = {"triangle_1d": 0.0, "sine_1d": 0.5, "two_peak_1d": 0.0,
         "triangle_peak08": 0.0, "sine_peak08": 0.5,
         "ridge_2d": 1.0}


def scan(benchmark, resolution):
    """Points and values of one dense scan, shared across all eps.

    The scan does not depend on eps; computing it inside the eps loop
    repeated the most expensive step once per exponent.
    """
    d = benchmark.dimension
    axis = np.linspace(0.0, 1.0, resolution)
    if d == 1:
        pts = axis[:, None]
    else:
        gx, gy = np.meshgrid(axis, axis, indexing="ij")
        pts = np.stack([gx.ravel(), gy.ravel()], axis=1)
    values = np.fromiter((benchmark.evaluate(p) for p in pts),
                         dtype=float, count=pts.shape[0])
    return pts, values


def cell_count(benchmark, pts, values, eps):
    r = eps / (8.0 * float(benchmark.lipschitz_constant))
    near = pts[values >= values.max() - KAPPA * eps]
    if near.size == 0:
        return 0
    cells = np.floor(near / r).astype(np.int64)
    return len(np.unique(cells, axis=0))


# Downstream tables read the measured values from here rather than carrying
# a transcribed copy, which would silently go stale when a benchmark changes.
CACHE = ROOT / "results/revision_4_1_sigma_corrected/d_near.json"


def main() -> None:
    print(f"{'benchmark':>20}{'d':>3}{'L':>8}{'f*':>6}"
          f"{'d_near (measured)':>20}{'known':>8}")
    measured = {}
    for name in sorted(BENCHMARKS):
        b = make_benchmark(name)
        d = b.dimension
        exps = EXPONENTS_1D if d == 1 else EXPONENTS_2D
        resolution = 2_000_001 if d == 1 else 3_001
        pts, values = scan(b, resolution)
        rows = []
        for m in exps:
            eps = 2.0 ** -m
            count = cell_count(b, pts, values, eps)
            if count > 0:
                rows.append((eps, count))
        le = np.log([e for e, _ in rows])
        lc = np.log([c for _, c in rows])
        slope = float(np.polyfit(le, lc, 1)[0])
        known = KNOWN.get(name)
        measured[name] = {"d": d, "L": float(b.lipschitz_constant),
                          "f_star": float(b.optimum_value),
                          "d_near": max(-slope, 0.0), "known": known}
        print(f"{name:>20}{d:>3}{b.lipschitz_constant:>8.3f}"
              f"{b.optimum_value:>6.2f}{max(-slope, 0.0):>20.3f}"
              f"{'--' if known is None else f'{known:.2f}':>8}")
    CACHE.write_text(json.dumps(measured, indent=1))
    print(f"\nwrote {CACHE}")


if __name__ == "__main__":
    main()
