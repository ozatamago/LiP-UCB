"""Audit finding 3: is "what works is the multiscale family" supportable?

The audit points out that the report's OWN 4.1 data has grid_ucb_cal -- single
scale, no cone -- beating LiP-UCB, and beating every member of the variant-B
single-scale family. But the two run groups are not comparable as recorded:
the 4.1 horizon runs used tie_break="first" (the parameter was not plumbed
through the runner at the time) and the default argmax grid, while the 4.2
family scan used tie_break="random" and a grid pinned at q=2049.

So re-run them side by side under one set of conditions, and record the
RESOLUTION each arm actually uses, since a resolution mismatch would explain a
gap without implicating the cone.
"""
import math
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, "/Users/yusuke/Desktop/Program/LiP-UCB/src")
import numpy as np

from lipucb.experiment.registry import make_algorithm, make_benchmark
from lipucb.experiment.runner import SingleRunConfig, run_single

PINNED_Q = 2049
HORIZONS = (1_000, 3_000, 10_000, 30_000)
SEEDS = 5
BENCH = "triangle_1d"

ARMS = [
    ("LiP-UCB", "lip_ucb_faithful", {}),
    ("GridUCB calibrated", "grid_ucb_cal", {}),
    ("single scale m=3", "lip_ucb_single_scale", {"scale": 3}),
    ("single scale m=4", "lip_ucb_single_scale", {"scale": 4}),
    ("single scale m=5", "lip_ucb_single_scale", {"scale": 5}),
]


def job(spec):
    label, algo, extra, horizon, seed = spec
    cfg = dict(algorithm=algo, benchmark=BENCH, noise="gaussian",
               horizon=horizon, seed=seed, noise_sigma=0.1, algo_sigma=0.1,
               delta=0.05, tie_break="random", output_dir=None, **extra)
    # GridUCB has no argmax grid; pinning one is meaningless (and rejected).
    if algo.startswith("lip_ucb"):
        cfg["grid_points_per_axis"] = PINNED_Q
        cfg["require_grid_condition"] = False
        cfg["allow_scale_beyond_M"] = True
    result = run_single(SingleRunConfig(**cfg))
    return (label, horizon, seed, result["summary"]["final_cumulative_regret"])


def resolutions():
    """How many cells/arms does each method actually discretize into?"""
    bench = make_benchmark(BENCH)
    rows = []
    for horizon in HORIZONS:
        for label, algo, extra in ARMS:
            params = {"horizon": horizon, "sigma": 0.1, "delta": 0.05,
                      "tie_break": "random", **extra}
            if algo.startswith("lip_ucb"):
                params.update(grid_points_per_axis=PINNED_Q,
                              require_grid_condition=False,
                              allow_scale_beyond_M=True)
            obj = make_algorithm(algo, bench, np.random.default_rng(0), params)
            if algo == "grid_ucb_cal":
                res = f"K={obj.grid_size} arms"
            elif algo == "lip_ucb_single_scale":
                res = f"k_m={obj.k[obj.scale]} cells, r_m={obj.radii[obj.scale]:.4f}"
            else:
                res = f"M={obj.M}, S_M={obj.S_M}"
            rows.append((horizon, label, res))
    return rows


T_CRIT = {2: 4.303, 3: 3.182, 4: 2.776}


def paired(a, b, n_df_key=4):
    seeds = sorted(set(a) & set(b))
    d = np.asarray([a[s] - b[s] for s in seeds])
    n = len(seeds)
    sd = float(d.std(ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if sd > 0 else 0.0
    t = (float(d.mean()) / se) if se > 0 else 0.0
    return float(d.mean()), t, T_CRIT.get(n - 1, 2.776), int((d < 0).sum()), n


def main():
    print("resolution actually used by each arm")
    for horizon, label, res in resolutions():
        print(f"  T={horizon:6d}  {label:20s} {res}")

    specs = [(label, algo, extra, horizon, seed)
             for label, algo, extra in ARMS
             for horizon in HORIZONS
             for seed in range(SEEDS)]
    print(f"\n{len(specs)} runs", flush=True)
    out = {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for label, horizon, seed, regret in pool.map(job, specs):
            out.setdefault((label, horizon), {})[seed] = regret

    print(f"\n{'T':>6s} " + " ".join(f"{label:>20s}" for label, _, _ in ARMS))
    for horizon in HORIZONS:
        cells = " ".join(
            f"{statistics.fmean(out[(label, horizon)].values()):20.1f}"
            for label, _, _ in ARMS)
        print(f"{horizon:6d} {cells}", flush=True)

    print("\nGridUCB calibrated vs each LiP-UCB arm (paired, negative = GridUCB wins)")
    print(f"{'T':>6s} {'vs arm':>20s} {'mean diff':>10s} {'t':>8s} "
          f"{'crit':>6s} {'sig?':>5s} {'GridUCB wins':>13s}")
    for horizon in HORIZONS:
        grid = out[("GridUCB calibrated", horizon)]
        for label, _, _ in ARMS:
            if label == "GridUCB calibrated":
                continue
            mean, t, crit, wins, n = paired(grid, out[(label, horizon)])
            print(f"{horizon:6d} {label:>20s} {mean:10.1f} {t:8.2f} {crit:6.2f} "
                  f"{'YES' if abs(t) > crit else 'no':>5s} {wins}/{n:<11d}",
                  flush=True)
    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
