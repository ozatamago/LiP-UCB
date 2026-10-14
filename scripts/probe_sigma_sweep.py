"""Independent check of the audit's headline: is sigma the cone's throttle?

Every one of the 366 ablation runs and all 72 variant-C curves were taken at
sigma = 0.10. The report's OWN algebra bounds the cone's reach by
(1 - f(x_t) - gamma - L r_m)/L with gamma proportional to sigma, so sigma is
the variable that controls the mechanism -- and it is the variable never
varied. This sweeps it.

Confound the audit flagged: sigma also enters the scale depth via
eps_stat = (L^d sigma^2 / T)^{1/(d+2)}, so M moves with sigma (11/11/9/7 over
the four values). The "fixed-depth" arms below pin the scale family at its
sigma = 0.1 value so the effect can be attributed to gamma rather than depth.
"""
import math
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, "/Users/yusuke/Desktop/Program/LiP-UCB/src")
import numpy as np

from lipucb.algorithms.lip_ucb_ablations import NoPropagationLiPUCB
from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.experiment.registry import make_benchmark, make_noise

PINNED_Q = 2049
FAMILY_SIGMA = 0.10          # the depth every arm is pinned to when fixed_depth
SIGMAS = (0.0, 1e-3, 1e-2, 1e-1)
HORIZONS = (1_000, 3_000)
BENCHMARKS = ("triangle_1d", "two_peak_1d")
SEEDS = 5


class _FixedDepth:
    """Pin the scale family to FAMILY_SIGMA, leaving gamma to follow sigma."""

    @staticmethod
    def scale_family(dimension, lipschitz_constant, sigma, horizon):
        return FaithfulLiPUCB.scale_family(
            dimension, lipschitz_constant, FAMILY_SIGMA, horizon)


class FixedDepthReference(_FixedDepth, FaithfulLiPUCB):
    pass


class FixedDepthNoProp(_FixedDepth, NoPropagationLiPUCB):
    pass


def build(arm, bench, horizon, sigma, rng, fixed_depth):
    common = dict(bounds=bench.bounds, rng=rng, horizon=horizon,
                  lipschitz_constant=bench.lipschitz_constant,
                  sigma=sigma, delta=0.05, tie_break="random",
                  grid_points_per_axis=PINNED_Q, require_grid_condition=False)
    if arm == "lip":
        cls = FixedDepthReference if fixed_depth else FaithfulLiPUCB
        return cls(**common)
    cls = FixedDepthNoProp if fixed_depth else NoPropagationLiPUCB
    return cls(local_index=arm, **common)


def job(spec):
    bench_name, horizon, sigma, seed, arm, fixed_depth = spec
    bench = make_benchmark(bench_name)
    noise = make_noise("gaussian", sigma=sigma)
    aseed, nseed = np.random.SeedSequence(seed).spawn(2)
    algo = build(arm, bench, horizon, sigma, np.random.default_rng(aseed),
                 fixed_depth)
    rng = np.random.default_rng(nseed)
    regret = 0.0
    for t in range(1, horizon + 1):
        x = algo.pull(t)
        value = bench.evaluate(x)
        algo.receive_reward(t, noise.observe(value, rng))
        regret += bench.optimum_value - value
    return (bench_name, horizon, sigma, seed, arm, fixed_depth, regret,
            algo.M, algo.grid_points_per_axis)


T_CRIT = {2: 4.303, 3: 3.182, 4: 2.776}


def paired(a, b):
    """mean ratio, paired mean diff, sd, t, and sign agreement."""
    seeds = sorted(set(a) & set(b))
    x = np.asarray([a[s] for s in seeds])
    y = np.asarray([b[s] for s in seeds])
    d = x - y
    n = len(seeds)
    sd = float(d.std(ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if sd > 0 else 0.0
    t = (float(d.mean()) / se) if se > 0 else (math.inf if d.mean() else 0.0)
    return (float(x.mean() / y.mean()), float(d.mean()), sd, t,
            int((d > 0).sum()), n)


def main():
    specs = [(bench, horizon, sigma, seed, arm, fixed_depth)
             for fixed_depth in (False, True)
             for bench in BENCHMARKS
             for horizon in HORIZONS
             for sigma in SIGMAS
             for seed in range(SEEDS)
             for arm in ("lip", "cone_truncated", "flat")]
    print(f"{len(specs)} runs", flush=True)
    out = {}
    depth = {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for bench, horizon, sigma, seed, arm, fd, regret, M, q in pool.map(job, specs):
            out.setdefault((fd, bench, horizon, sigma, arm), {})[seed] = regret
            depth[(fd, sigma, horizon)] = M

    for fixed_depth in (False, True):
        tag = "scale depth PINNED at sigma=0.1" if fixed_depth else \
              "scale depth follows sigma (as the paper defines it)"
        print(f"\n{'='*100}\n{tag}\n{'='*100}")
        print(f"{'bench':12s} {'T':>5s} {'sigma':>7s} {'M':>3s} {'LiP':>8s} "
              f"{'coneTr':>8s} {'ratio':>7s} {'t':>7s} {'+/n':>5s}   "
              f"{'flat':>8s} {'ratio':>7s} {'t':>7s}")
        for bench in BENCHMARKS:
            for horizon in HORIZONS:
                for sigma in SIGMAS:
                    lip = out[(fixed_depth, bench, horizon, sigma, "lip")]
                    ct = out[(fixed_depth, bench, horizon, sigma, "cone_truncated")]
                    fl = out[(fixed_depth, bench, horizon, sigma, "flat")]
                    r1, d1, s1, t1, pos1, n = paired(ct, lip)
                    r2, _, _, t2, _, _ = paired(fl, lip)
                    t1s = "inf" if math.isinf(t1) else f"{t1:7.2f}"
                    t2s = "inf" if math.isinf(t2) else f"{t2:7.2f}"
                    print(f"{bench:12s} {horizon:5d} {sigma:7.0e} "
                          f"{depth[(fixed_depth, sigma, horizon)]:3d} "
                          f"{statistics.fmean(lip.values()):8.1f} "
                          f"{statistics.fmean(ct.values()):8.1f} {r1:7.3f} {t1s:>7s} "
                          f"{pos1}/{n:<3d} "
                          f"{statistics.fmean(fl.values()):8.1f} {r2:7.3f} {t2s:>7s}",
                          flush=True)
    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
