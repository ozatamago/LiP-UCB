"""Is a cross-validated exploration coefficient horizon-safe?

Srinivas et al. (2010) set ``beta_t = C log(t+1)`` and choose ``C`` by
cross-validation -- they scale their theoretical ``beta_t`` down by a factor 5.
Doing the same here raises a question their experiments do not address: the
coefficient is selected at one horizon and the guarantee is asymptotic.

``beta_t`` is not a free knob. The width ``sigma sqrt(2 beta_t / n)`` is the
radius of a confidence interval, and the union bound over scales, centres and
visit counts is what makes the envelope ``f_bar_t`` an upper bound on ``f``
with probability at least ``1 - delta``. Shrinking ``C`` below the value the
union bound requires makes the envelope INVALID: the optimum's neighbourhood
can be pruned and never revisited, which is linear regret. GridUCB cannot fail
this way for a different reason -- it pulls every one of its ``K`` arms once
before any score is defined, so no arm is ever unobserved.

The prediction is therefore asymmetric:
  * GridUCB at a small ``C``   -> sublinear at every horizon (insured by the
    initialisation sweep, which costs ``K E[f* - f(X)] = Theta(T^(d/(d+2))))``;
  * LiP-UCB at a small ``C``   -> sublinear up to the tuning horizon, then
    degrading towards linear.

Usage:
    lipucb/bin/python scripts/probe_horizon_safety.py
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

BENCHMARKS = ("sine_1d", "triangle_1d")
HORIZONS = (10_000, 30_000, 100_000)
SEEDS = 5
SIGMA, DELTA = 0.10, 0.05
TIE_BREAK = "random"
# 0.25 / 0.0312 are the coefficients cross-validated at T = 10^4 by
# scripts/probe_beta_coefficient_sweep.py; 1.0 is LiP-UCB's best at that
# horizon on triangle_1d; 3.3 and 2.0 are the coefficients implied by each
# method's own theoretical beta at the balanced scale, i.e. no tuning at all.
LIP_COEFFICIENTS = (0.25, 1.0, 3.3)
GRID_COEFFICIENTS = (0.0312, 0.125, 2.0)


def job(spec):
    method, coefficient, horizon, seed, bench = spec
    if method == "lip":
        cfg = dict(algorithm="lip_ucb_tight_confidence",
                   confidence_rule="tuned",
                   confidence_coefficient=coefficient)
    else:
        cfg = dict(algorithm="grid_ucb_cal",
                   confidence_coefficient_grid=coefficient)
    result = run_single(SingleRunConfig(
        benchmark=bench, noise="gaussian", horizon=horizon, seed=seed,
        noise_sigma=SIGMA, algo_sigma=SIGMA, delta=DELTA, output_dir=None,
        tie_break=TIE_BREAK, **cfg))
    return (method, coefficient, horizon, seed, bench,
            float(result["summary"]["final_cumulative_regret"]))


def main() -> None:
    jobs = [(m, c, T, s, b)
            for b in BENCHMARKS
            for m, coeffs in (("lip", LIP_COEFFICIENTS),
                              ("grid", GRID_COEFFICIENTS))
            for c in coeffs
            for T in HORIZONS
            for s in range(SEEDS)]
    print(f"=== HORIZON SAFETY OF A TUNED beta_t = C log(t+1) ===")
    print(f"{len(jobs)} runs, tie_break={TIE_BREAK}, seeds={SEEDS}", flush=True)
    table = {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for m, c, T, s, b, regret in pool.map(job, jobs, chunksize=1):
            table.setdefault((b, m, c, T), []).append(regret)

    for b in BENCHMARKS:
        print("\n" + "=" * 86)
        print(b)
        print("=" * 86)
        for m, coeffs in (("lip", LIP_COEFFICIENTS), ("grid", GRID_COEFFICIENTS)):
            label = "LiP-UCB" if m == "lip" else "GridUCB calibrated"
            print(f"\n{label}: mean regret, and the local slope "
                  f"d(log R)/d(log T) between consecutive horizons")
            head = "".join(f"{T:>12d}" for T in HORIZONS)
            print(f"{'C':>8}{head}   slope(1e4->3e4)  slope(3e4->1e5)")
            for c in coeffs:
                means = [statistics.fmean(table[(b, m, c, T)]) for T in HORIZONS]
                slopes = [
                    math.log(means[i + 1] / means[i])
                    / math.log(HORIZONS[i + 1] / HORIZONS[i])
                    for i in range(len(HORIZONS) - 1)
                ]
                row = "".join(f"{v:12.1f}" for v in means)
                print(f"{c:>8}{row}   {slopes[0]:15.3f}  {slopes[1]:15.3f}")
    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
