"""Compare LiP-UCB and calibrated GridUCB at matched exploration.

Both analyses produce a confidence width of the form
``sigma sqrt(2 beta_t / n)`` with

    LiP-UCB   beta_t = log(pi^2 S_M / (3 delta)) + 2 log t
    GridUCB   beta   = log(pi^2 K   / (3 delta)) + 2 log n

i.e. a union-bound cardinality, a multiple of ``log t``, and problem
constants. Srinivas et al. (2010), Theorem 1, have the same shape for GP-UCB,
``beta_t = 2 log(|D| t^2 pi^2 / (6 delta))``, and their own experiments scale
it DOWN by a factor 5 chosen by cross-validation, remarking "we did not
optimize constants in our regret bounds".

Comparing the two methods at their respective THEORETICAL beta therefore
compares two unoptimized constants, not two algorithms. This script gives both
the practical form ``beta_t = C log(t+1)``, sweeps ``C``, and compares each
method at its own best ``C``.

Decision rule:
  * matched at best C  -> the measured gap was the unoptimized constant, and
    any mechanism claim must be made at matched C;
  * LiP-UCB still behind at best C -> the gap is structural, i.e. the
    deterministic bias L r_m that cell-averaged statistics must carry and
    per-point statistics do not.

Usage:
    lipucb/bin/python scripts/probe_beta_coefficient_sweep.py
"""

from __future__ import annotations

import math
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

from lipucb.experiment.runner import SingleRunConfig, run_single

# triangle_1d has d_near = 0 (its kappa-eps near-optimal set is an interval of
# length proportional to eps, so its eps/(8L)-packing number is constant in
# eps). On such an instance the best C runs to 0 -- greedy is near-optimal --
# and the tuned comparison degenerates into "which method can get closest to
# greedy". sine_1d's packing number does grow with 1/eps, so exploration is
# actually needed there; it is the instance on which a tuned comparison means
# something.
BENCHMARKS = ("triangle_1d", "sine_1d")
HORIZONS = (1_000, 10_000)
SEEDS = 8
SIGMA, DELTA = 0.10, 0.05
# The coefficient matching each method's own theoretical beta at the balanced
# scale is about 3.3 (LiP-UCB) and 2.0 (GridUCB) at T = 10^4, so the sweep
# brackets both by a factor 16 either way.
# Extended DOWNWARD: the first sweep put GridUCB's optimum at its lower
# boundary (0.125) at every horizon, so it never bracketed the optimum.
COEFFICIENTS = (0.0156, 0.0312, 0.0625, 0.125, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0)
TIE_BREAK = "random"   # the setting under which the untuned gap is largest

T_CRIT = {4: 2.776}


def job(spec):
    method, coefficient, horizon, seed, bench = spec
    if method == "lip":
        cfg = dict(algorithm="lip_ucb_tight_confidence",
                   confidence_rule="tuned",
                   confidence_coefficient=coefficient,
                   tie_break=TIE_BREAK)
    else:
        cfg = dict(algorithm="grid_ucb_cal",
                   confidence_coefficient_grid=coefficient)
    result = run_single(SingleRunConfig(
        benchmark=bench, noise="gaussian", horizon=horizon, seed=seed,
        noise_sigma=SIGMA, algo_sigma=SIGMA, delta=DELTA, output_dir=None,
        **cfg))
    return (method, coefficient, horizon, seed, bench,
            result["summary"]["final_cumulative_regret"])


def paired(a, b):
    seeds = sorted(set(a) & set(b))
    d = np.asarray([a[s] - b[s] for s in seeds])
    n = len(seeds)
    sd = float(d.std(ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if sd > 0 else 0.0
    return float(d.mean()), ((float(d.mean()) / se) if se > 0 else 0.0), n


def main() -> int:
    specs = [(method, coefficient, horizon, seed, bench)
             for bench in BENCHMARKS
             for method in ("lip", "grid")
             for coefficient in COEFFICIENTS
             for horizon in HORIZONS
             for seed in range(SEEDS)]
    print(f"{len(specs)} runs, tie_break={TIE_BREAK}, seeds={SEEDS}", flush=True)
    out: dict[tuple, dict[int, float]] = {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for method, coefficient, horizon, seed, bench, regret in pool.map(job, specs):
            out.setdefault((bench, method, coefficient, horizon), {})[seed] = regret

    for bench in BENCHMARKS:
        print(f"\n{'='*118}\n{bench}\n{'='*118}")
        for method, label in (("lip", "LiP-UCB"), ("grid", "GridUCB calibrated")):
            print(f"\n{label}: regret against C in beta_t = C log(t+1)")
            print(f"{'T':>7s} " + " ".join(f"{c:>8.4f}" for c in COEFFICIENTS)
                  + f" {'best C':>8s} {'at edge?':>9s}")
            for horizon in HORIZONS:
                means = {c: statistics.fmean(out[(bench, method, c, horizon)].values())
                         for c in COEFFICIENTS}
                best = min(means, key=means.get)
                edge = "YES" if best in (COEFFICIENTS[0], COEFFICIENTS[-1]) else "no"
                print(f"{horizon:7d} "
                      + " ".join(f"{means[c]:8.1f}" for c in COEFFICIENTS)
                      + f" {best:8.4f} {edge:>9s}", flush=True)

        print(f"\nratio LiP / Grid at a COMMON C")
        print(f"{'T':>7s} " + " ".join(f"{c:>8.4f}" for c in COEFFICIENTS))
        for horizon in HORIZONS:
            cells = []
            for c in COEFFICIENTS:
                lm = statistics.fmean(out[(bench, "lip", c, horizon)].values())
                gm = statistics.fmean(out[(bench, "grid", c, horizon)].values())
                cells.append(f"{lm/gm:8.3f}")
            print(f"{horizon:7d} " + " ".join(cells), flush=True)

        print(f"\neach method at its own best C, paired on seed")
        print(f"{'T':>7s} {'LiP C*':>8s} {'LiP':>8s} {'Grid C*':>8s} {'Grid':>8s} "
              f"{'ratio':>7s} {'t':>7s} {'sig?':>5s}")
        for horizon in HORIZONS:
            lm = {c: statistics.fmean(out[(bench, "lip", c, horizon)].values())
                  for c in COEFFICIENTS}
            gm = {c: statistics.fmean(out[(bench, "grid", c, horizon)].values())
                  for c in COEFFICIENTS}
            lc, gc = min(lm, key=lm.get), min(gm, key=gm.get)
            mean, t, n = paired(out[(bench, "lip", lc, horizon)],
                                out[(bench, "grid", gc, horizon)])
            crit = 2.365 if n == 8 else T_CRIT.get(n - 1, 2.776)
            print(f"{horizon:7d} {lc:8.4f} {lm[lc]:8.1f} {gc:8.4f} {gm[gc]:8.1f} "
                  f"{lm[lc]/gm[gc]:7.3f} {t:7.2f} "
                  f"{'YES' if abs(t) > crit else 'no':>5s}", flush=True)
    print("\nDONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
