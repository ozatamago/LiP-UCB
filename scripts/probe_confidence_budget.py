"""How much of LiP-UCB's 47% gap to calibrated GridUCB is over-exploration?

Both write width = sigma sqrt(2 beta / n). At T = 10^4 on triangle_1d,
beta(LiP) = 30.23 against beta(Grid) = 18.00, split as +3.02 from the union
bound (S_M = 2044 vs K = 100) and +9.21 from the time index (2 log t vs
2 log n). Balanced regret carries beta^{1/(d+2)}, so 1.68x in beta predicts
only 1.19x in regret -- the remainder should be the additive L r_m term, which
GridUCB has no counterpart for. This measures the split.

Both tie-breaks are run: the fairness test showed "first" is a legitimate rule
under Algorithm 2's "any maximizer" and is the BETTER one for LiP-UCB, so
reporting it keeps the comparison conservative for the claim that LiP-UCB
loses.

Usage:
    lipucb/bin/python scripts/probe_confidence_budget.py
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

from lipucb.experiment.registry import make_algorithm, make_benchmark
from lipucb.experiment.runner import SingleRunConfig, run_single

BENCH = "triangle_1d"
HORIZONS = (1_000, 3_000, 10_000, 30_000)
SEEDS = 5
SIGMA, DELTA = 0.10, 0.05
TIE_BREAKS = ("first", "random")

# "per_scale" and "both" are NOT valid union bounds -- they skip the
# allocation across the M+1 scales. They stay in the table as the upper bound
# on what tightening the spatial union could buy for free; the *_valid arms
# are the ones a revision could actually adopt.
ARMS = [
    ("LiP-UCB (paper)", "lip_ucb_tight_confidence", {"confidence_rule": "paper"}),
    ("local-count [valid]", "lip_ucb_tight_confidence", {"confidence_rule": "local_count"}),
    ("per-scale [VALID]", "lip_ucb_tight_confidence", {"confidence_rule": "per_scale_valid"}),
    ("both [VALID]", "lip_ucb_tight_confidence", {"confidence_rule": "both_valid"}),
    ("per-scale [invalid]", "lip_ucb_tight_confidence", {"confidence_rule": "per_scale"}),
    ("both [invalid]", "lip_ucb_tight_confidence", {"confidence_rule": "both"}),
    ("GridUCB calibrated", "grid_ucb_cal", {}),
]

T_CRIT = {4: 2.776, 2: 4.303}


def job(spec):
    label, algo, extra, horizon, seed, tie = spec
    cfg = dict(algorithm=algo, benchmark=BENCH, noise="gaussian", horizon=horizon,
               seed=seed, noise_sigma=SIGMA, algo_sigma=SIGMA, delta=DELTA,
               output_dir=None, **extra)
    if algo.startswith("lip_ucb"):
        cfg["tie_break"] = tie
    elif tie != TIE_BREAKS[0]:
        return None  # GridUCB has no tie-break; run it once
    result = run_single(SingleRunConfig(**cfg))
    return (label, horizon, tie, seed,
            result["summary"]["final_cumulative_regret"])


def paired(a, b):
    seeds = sorted(set(a) & set(b))
    d = np.asarray([a[s] - b[s] for s in seeds])
    n = len(seeds)
    sd = float(d.std(ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if sd > 0 else 0.0
    t = (float(d.mean()) / se) if se > 0 else 0.0
    return float(d.mean()), t, T_CRIT.get(n - 1, 2.776), n


def betas():
    bench = make_benchmark(BENCH)
    print("exploration coefficient beta at the balanced scale")
    print(f"{'T':>7s} " + " ".join(f"{label:>19s}" for label, _, _ in ARMS))
    for horizon in HORIZONS:
        grid = make_algorithm("grid_ucb_cal", bench, np.random.default_rng(0),
                              {"horizon": horizon, "sigma": SIGMA, "delta": DELTA})
        K = grid.grid_size
        cells = []
        for label, algo, extra in ARMS:
            if algo == "grid_ucb_cal":
                cells.append(f"{math.log(math.pi**2 * K / (3*DELTA)) + 2*math.log(horizon/K):20.2f}")
                continue
            obj = make_algorithm(algo, bench, np.random.default_rng(0),
                                 {"horizon": horizon, "sigma": SIGMA,
                                  "delta": DELTA, **extra})
            kstar = (math.sqrt(horizon) / SIGMA) ** (2.0 / 3.0)
            m = min(range(len(obj.k)), key=lambda i: abs(obj.k[i] - kstar))
            n_cell = max(1, int(horizon / obj.k[m]))
            cells.append(f"{obj.beta(n_cell, horizon, m):20.2f}")
        print(f"{horizon:7d} " + " ".join(cells))
    print()


def fit_exponent(per_horizon: dict[int, float]) -> float:
    """Least-squares alpha in R_T ~ C T^alpha over the measured horizons."""
    ts = sorted(per_horizon)
    xs = np.log(np.asarray(ts, dtype=float))
    ys = np.log(np.asarray([per_horizon[t] for t in ts]))
    return float(np.polyfit(xs, ys, 1)[0])


def exponents(out, tie):
    """Paired per-seed exponent comparison against GridUCB.

    Whether the residual gap is a CONSTANT or a change in the exponent is an
    observable claim: fit alpha per seed for each arm, then test the paired
    difference against GridUCB. A constant-factor difference leaves alpha
    unchanged; only an exponent difference moves it.
    """
    print(f"\nfitted exponent alpha, paired against GridUCB (tie_break = {tie})")
    print(f"{'arm':>19s} {'alpha':>7s} {'d alpha':>8s} {'sd':>7s} "
          f"{'t':>7s} {'crit':>5s} {'sig?':>5s}")
    grid_alpha = {}
    for seed in range(SEEDS):
        grid_alpha[seed] = fit_exponent({
            h: out[("GridUCB calibrated", h, "-")][seed] for h in HORIZONS})
    ga = np.asarray([grid_alpha[s] for s in range(SEEDS)])
    print(f"{'GridUCB calibrated':>19s} {ga.mean():7.4f}")
    for label, _, _ in ARMS:
        if label == "GridUCB calibrated":
            continue
        arm_alpha = np.asarray([
            fit_exponent({h: out[(label, h, tie)][seed] for h in HORIZONS})
            for seed in range(SEEDS)])
        d = arm_alpha - ga
        sd = float(d.std(ddof=1))
        se = sd / math.sqrt(SEEDS) if sd > 0 else 0.0
        t = (float(d.mean()) / se) if se > 0 else 0.0
        crit = T_CRIT[SEEDS - 1]
        print(f"{label:>19s} {arm_alpha.mean():7.4f} {d.mean():+8.4f} {sd:7.4f} "
              f"{t:7.2f} {crit:5.2f} {'YES' if abs(t) > crit else 'no':>5s}")


def main() -> int:
    betas()
    specs = [(label, algo, extra, horizon, seed, tie)
             for label, algo, extra in ARMS
             for horizon in HORIZONS
             for seed in range(SEEDS)
             for tie in TIE_BREAKS]
    print(f"{len(specs)} job slots", flush=True)
    out: dict[tuple, dict[int, float]] = {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for row in pool.map(job, specs):
            if row is None:
                continue
            label, horizon, tie, seed, regret = row
            key = (label, horizon, tie if label != "GridUCB calibrated" else "-")
            out.setdefault(key, {})[seed] = regret

    for tie in TIE_BREAKS:
        print(f"\n{'='*112}\ntie_break = {tie}\n{'='*112}")
        print(f"{'T':>7s} " + " ".join(f"{label:>19s}" for label, _, _ in ARMS))
        for horizon in HORIZONS:
            cells = []
            for label, _, _ in ARMS:
                key = (label, horizon, "-" if label == "GridUCB calibrated" else tie)
                cells.append(f"{statistics.fmean(out[key].values()):20.1f}")
            print(f"{horizon:7d} " + " ".join(cells), flush=True)

        print(f"\n{'T':>7s} {'arm':>20s} {'vs paper':>9s} {'vs GridUCB':>11s} "
              f"{'gap closed':>11s} {'t vs paper':>11s} {'sig?':>5s}")
        for horizon in HORIZONS:
            paper = out[("LiP-UCB (paper)", horizon, tie)]
            grid = out[("GridUCB calibrated", horizon, "-")]
            pm = statistics.fmean(paper.values())
            gm = statistics.fmean(grid.values())
            for label, _, _ in ARMS:
                if label in ("LiP-UCB (paper)", "GridUCB calibrated"):
                    continue
                arm = out[(label, horizon, tie)]
                am = statistics.fmean(arm.values())
                mean, t, crit, n = paired(arm, paper)
                closed = (pm - am) / (pm - gm) if pm > gm else float("nan")
                print(f"{horizon:7d} {label:>19s} {am/pm:9.3f} {am/gm:11.3f} "
                      f"{closed:10.0%} {t:11.2f} "
                      f"{'YES' if abs(t) > crit else 'no':>5s}", flush=True)
        exponents(out, tie)
    print("\nDONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
