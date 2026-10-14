"""Is tie_break="first" a defensible choice, or does it exploit the benchmark?

"first" gives LiP-UCB much lower regret than "random" (233 vs 292 at T=1e4),
and Algorithm 2 admits ANY maximizer, so on the face of it "first" is a legal
and better choice. But "first" works by sweeping left to right and halting at
the LEFTMOST global maximizer -- and every shipped benchmark has f* = 1 (so
the envelope's ceiling is attained exactly at the optimum, which is what stops
the sweep) with triangle_1d's optimum at x = 0.3, in the left half.

Prediction: mirror the optimum into the right half and "first" should collapse,
because the sweep must now cross the whole domain before it stops. If it does,
"first" is exploiting benchmark layout, not a property of the algorithm, and
"random" is the only defensible shared setting.
"""
import math
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, "/Users/yusuke/Desktop/Program/LiP-UCB/src")
import numpy as np

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.benchmarks.base import Benchmark
from lipucb.experiment.registry import make_noise

HORIZONS = (1_000, 10_000)
SEEDS = 5
OPTIMA = (0.3, 0.7)          # left half (as shipped) and mirrored


class TriangleAt(Benchmark):
    def __init__(self, xstar):
        super().__init__(name=f"triangle_at{xstar}", dimension=1,
                         bounds=((0.0, 1.0),), lipschitz_constant=1.0)
        self.xstar = float(xstar)

    def evaluate(self, x):
        p = self.check_in_domain(x)
        return float(1.0 - abs(p[0] - self.xstar))

    @property
    def optimum(self):
        return np.array([self.xstar])

    @property
    def optimum_value(self):
        return 1.0


def job(spec):
    xstar, horizon, seed, tie = spec
    bench = TriangleAt(xstar)
    noise = make_noise("gaussian", sigma=0.1)
    aseed, nseed = np.random.SeedSequence(seed).spawn(2)
    algo = FaithfulLiPUCB(
        bounds=bench.bounds, rng=np.random.default_rng(aseed), horizon=horizon,
        lipschitz_constant=1.0, sigma=0.1, delta=0.05, tie_break=tie)
    rng = np.random.default_rng(nseed)
    regret = 0.0
    xs = []
    for t in range(1, horizon + 1):
        x = algo.pull(t)
        value = bench.evaluate(x)
        algo.receive_reward(t, noise.observe(value, rng))
        regret += 1.0 - value
        xs.append(float(x[0]))
    xs = np.asarray(xs)
    return (xstar, horizon, tie, seed, regret, float(xs.min()),
            float(xs.max()), len(set(xs.tolist())), algo.grid_points_per_axis)


T_CRIT = {4: 2.776}


def main():
    specs = [(xstar, horizon, seed, tie)
             for xstar in OPTIMA
             for horizon in HORIZONS
             for seed in range(SEEDS)
             for tie in ("first", "random")]
    print(f"{len(specs)} runs", flush=True)
    out, cover = {}, {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for xstar, horizon, tie, seed, regret, lo, hi, distinct, q in pool.map(job, specs):
            out.setdefault((xstar, horizon, tie), {})[seed] = regret
            cover[(xstar, horizon, tie)] = (lo, hi, distinct, q)

    print(f"\n{'x*':>4s} {'T':>6s} {'first':>9s} {'random':>9s} "
          f"{'first/random':>13s} {'t':>8s} {'sig?':>5s}   "
          f"{'first: x range':>22s} {'distinct':>9s}")
    for xstar in OPTIMA:
        for horizon in HORIZONS:
            f = out[(xstar, horizon, "first")]
            r = out[(xstar, horizon, "random")]
            seeds = sorted(set(f) & set(r))
            d = np.asarray([f[s] - r[s] for s in seeds])
            sd = float(d.std(ddof=1))
            t = float(d.mean()) / (sd / math.sqrt(len(seeds))) if sd > 0 else 0.0
            lo, hi, distinct, q = cover[(xstar, horizon, "first")]
            fm, rm = statistics.fmean(f.values()), statistics.fmean(r.values())
            print(f"{xstar:4.1f} {horizon:6d} {fm:9.1f} {rm:9.1f} "
                  f"{fm/rm:13.3f} {t:8.2f} "
                  f"{'YES' if abs(t) > 2.776 else 'no':>5s}   "
                  f"{'[%.3f, %.3f]' % (lo, hi):>22s} {distinct:6d}/{q}",
                  flush=True)
    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
