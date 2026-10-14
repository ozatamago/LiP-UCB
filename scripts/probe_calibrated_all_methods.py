"""Experiment 1: every calibrated method on both instance classes.

The 4.1 calibration trial used only triangle_1d, whose near-optimality
dimension is 0 (measured log-log packing slope 0.019). We now know the
ordering between a multiscale covering method and a fixed discretisation
reverses with d_near, so a suite confined to d_near = 0 cannot support a
conclusion about either. sine_1d has a smooth maximum, hence d_near = 1/2
(measured 0.482), and L = 2 pi rather than 1.

Every method uses the same known sigma and the same delta; each keeps the
confidence construction its own analysis prescribes. This is therefore the
"as analysed" comparison: it measures the algorithms together with the
conservativeness of their analyses. Experiment 2 separates those.

Usage:
    lipucb/bin/python scripts/probe_calibrated_all_methods.py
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

METHODS = [
    ("LiP-UCB",            "lip_ucb_faithful", {}),
    ("GridUCB width only", "grid_ucb_cal",     {"grid_rule": "legacy"}),
    ("GridUCB width+grid", "grid_ucb_cal",     {"grid_rule": "calibrated"}),
    ("HOO",                "hoo_cal",          {}),
    ("Zooming",            "zooming_cal",      {}),
    ("HCT",                "hct_cal",          {}),
    ("POO",                "poo_cal",          {}),
    ("PCT",                "pct_cal",          {}),
    ("StoSOO",             "sto_soo_cal",      {"partition": "deterministic"}),
]

T_CRIT = 2.365   # df = 7, two-sided, alpha = 0.05


def job(spec):
    label, algorithm, extra, bench, seed = spec
    result = run_single(SingleRunConfig(
        benchmark=bench, noise="gaussian", horizon=HORIZON, seed=seed,
        noise_sigma=SIGMA, algo_sigma=SIGMA, delta=DELTA, output_dir=None,
        algorithm=algorithm, tie_break="random", **extra))
    return label, bench, seed, float(result["summary"]["final_cumulative_regret"])


def paired_t(a, b):
    """Paired t statistic for a - b; same seed drives both arms."""
    d = [x - y for x, y in zip(a, b)]
    m = statistics.fmean(d)
    s = statistics.stdev(d)
    if s == 0.0:
        return math.inf if m > 0 else (-math.inf if m < 0 else 0.0)
    return m / (s / math.sqrt(len(d)))


def main() -> None:
    jobs = [(label, algorithm, extra, bench, seed)
            for bench in BENCHMARKS
            for label, algorithm, extra in METHODS
            for seed in range(SEEDS)]
    print("=== CALIBRATED COMPARISON ON BOTH INSTANCE CLASSES ===")
    print(f"{len(jobs)} runs, T={HORIZON}, sigma={SIGMA}, {SEEDS} seeds, "
          f"tie_break=random", flush=True)

    table = {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for label, bench, seed, regret in pool.map(job, jobs, chunksize=1):
            table.setdefault((bench, label), {})[seed] = regret

    for bench in BENCHMARKS:
        print("\n" + "=" * 78)
        print(f"{bench}")
        print("=" * 78)
        lip = [table[(bench, "LiP-UCB")][s] for s in range(SEEDS)]
        print(f"{'method':>20}{'mean':>10}{'sd':>9}{'ratio to LiP':>15}"
              f"{'t':>9}{'sig?':>7}")
        rows = []
        for label, _, _ in METHODS:
            vals = [table[(bench, label)][s] for s in range(SEEDS)]
            rows.append((statistics.fmean(vals), label, vals))
        for mean, label, vals in sorted(rows):
            sd = statistics.stdev(vals)
            if label == "LiP-UCB":
                print(f"{label:>20}{mean:>10.1f}{sd:>9.1f}{'1.000':>15}"
                      f"{'--':>9}{'--':>7}")
                continue
            t = paired_t(vals, lip)
            sig = "YES" if abs(t) > T_CRIT else "no"
            print(f"{label:>20}{mean:>10.1f}{sd:>9.1f}"
                  f"{mean/statistics.fmean(lip):>15.3f}{t:>9.2f}{sig:>7}")
    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
