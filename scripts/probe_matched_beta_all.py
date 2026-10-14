"""Experiment 2: separating the proof technique from the algorithm.

Every method here has a confidence width of the form ``sigma sqrt(2 beta/n)``.
What differs is beta, and beta is an artefact of each paper's analysis:

    LiP-UCB   log(pi^2 S_M/(3 delta)) + 2 log t   = 30.23   (S_M = 2044 cells)
    GridUCB   log(pi^2 K  /(3 delta)) + 2 log n   = 19.52   (K = 22 arms)
    HOO       log T                               =  9.21   (no union over nodes)

(triangle_1d, T = 1e4, sigma = 0.1, delta = 0.05, at n = 455.)

Because beta enters the regret as beta^(1/(d+2)), that spread alone accounts
for a factor 1.157 against GridUCB and 1.486 against HOO before any algorithm
is run. A comparison at each method's own beta therefore measures how
conservative each analysis is at least as much as how good each algorithm is.

This script gives all three the same beta_t = C log(t+1) and sweeps C, so the
remaining difference is the mechanism: cell-averaged statistics with Lipschitz
propagation (LiP-UCB), per-point statistics on a fixed grid (GridUCB), and a
hierarchical partition with a geometric term (HOO).

Zooming, HCT, POO, PCT and StoSOO are excluded by construction: their split
rules compare the confidence width against nu rho^depth, so beta also controls
their partition; the registry refuses the parameter for them rather than
silently running a different experiment.

Usage:
    lipucb/bin/python scripts/probe_matched_beta_all.py
"""

from __future__ import annotations

import math
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lipucb.experiment.runner import SingleRunConfig, run_single

BENCHMARKS = ("triangle_1d", "sine_1d")
HORIZON = 10_000
SEEDS = 8
SIGMA, DELTA = 0.10, 0.05
COEFFICIENTS = (0.0156, 0.0312, 0.0625, 0.125, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0)
METHODS = ("LiP-UCB", "GridUCB", "HOO")
T_CRIT = 2.365   # df = 7


def config_for(method, coefficient):
    if method == "LiP-UCB":
        return dict(algorithm="lip_ucb_tight_confidence",
                    confidence_rule="tuned",
                    confidence_coefficient=coefficient)
    if method == "GridUCB":
        return dict(algorithm="grid_ucb_cal",
                    confidence_coefficient_grid=coefficient)
    return dict(algorithm="hoo_cal", confidence_coefficient_hoo=coefficient)


def job(spec):
    method, coefficient, bench, seed = spec
    result = run_single(SingleRunConfig(
        benchmark=bench, noise="gaussian", horizon=HORIZON, seed=seed,
        noise_sigma=SIGMA, algo_sigma=SIGMA, delta=DELTA, output_dir=None,
        tie_break="random", **config_for(method, coefficient)))
    return method, coefficient, bench, seed, float(
        result["summary"]["final_cumulative_regret"])


def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m, s = statistics.fmean(d), statistics.stdev(d)
    if s == 0.0:
        return math.copysign(math.inf, m) if m else 0.0
    return m / (s / math.sqrt(len(d)))


def main() -> None:
    jobs = [(m, c, b, s) for b in BENCHMARKS for m in METHODS
            for c in COEFFICIENTS for s in range(SEEDS)]
    print("=== MATCHED EXPLORATION: beta_t = C log(t+1) FOR EVERY METHOD ===")
    print(f"{len(jobs)} runs, T={HORIZON}, sigma={SIGMA}, {SEEDS} seeds",
          flush=True)
    table = {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for m, c, b, s, regret in pool.map(job, jobs, chunksize=1):
            table.setdefault((b, m, c), {})[s] = regret

    for bench in BENCHMARKS:
        print("\n" + "=" * 112)
        print(bench)
        print("=" * 112)
        head = "".join(f"{c:>9}" for c in COEFFICIENTS)
        print(f"{'method':>10}{head}{'best C':>9}{'best R':>9}{'edge?':>7}")
        best = {}
        for m in METHODS:
            means = [statistics.fmean(table[(bench, m, c)].values())
                     for c in COEFFICIENTS]
            i = min(range(len(means)), key=lambda j: means[j])
            best[m] = (COEFFICIENTS[i], means[i])
            edge = "YES" if i in (0, len(COEFFICIENTS) - 1) else "no"
            row = "".join(f"{v:>9.1f}" for v in means)
            print(f"{m:>10}{row}{COEFFICIENTS[i]:>9}{means[i]:>9.1f}{edge:>7}")

        print(f"\n{'pair':>22}{'own-best ratio':>17}{'t':>9}{'sig?':>7}"
              f"   (paired on seed, each at its own best C)")
        lip_c = best["LiP-UCB"][0]
        lip = [table[(bench, "LiP-UCB", lip_c)][s] for s in range(SEEDS)]
        for m in ("GridUCB", "HOO"):
            c, _ = best[m]
            other = [table[(bench, m, c)][s] for s in range(SEEDS)]
            t = paired_t(lip, other)
            ratio = statistics.fmean(lip) / statistics.fmean(other)
            sig = "YES" if abs(t) > T_CRIT else "no"
            print(f"{'LiP-UCB / ' + m:>22}{ratio:>17.3f}{t:>9.2f}{sig:>7}")

        print(f"\n{'ratio at a COMMON C':>22}")
        print(f"{'pair':>22}{head}")
        for m in ("GridUCB", "HOO"):
            row = ""
            for c in COEFFICIENTS:
                a = statistics.fmean(table[(bench, "LiP-UCB", c)].values())
                b = statistics.fmean(table[(bench, m, c)].values())
                row += f"{a/b:>9.3f}"
            print(f"{'LiP-UCB / ' + m:>22}{row}")
    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
