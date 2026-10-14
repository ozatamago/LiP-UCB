"""Issue 4.3: does maximizing over the grid instead of the domain cost regret?

Two benchmark families, because the answer turns out to depend entirely on
whether the optimum coincides with the envelope's clipping ceiling:

  f* = 1.0   the shipped benchmarks. fbar is clipped at 1 and fbar >= f, so
             fbar(x*) = 1 exactly, forever: the envelope's maximum is
             identically 1 and the argmax never discriminates on value.
  f* < 1.0   the maximum leaves the ceiling after a few rounds, so the
             maximization is a real maximization.
"""
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, "/Users/yusuke/Desktop/Program/LiP-UCB/src")
import numpy as np

from lipucb.algorithms.lip_ucb_ablations import ExactMax1DLiPUCB
from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.benchmarks.base import Benchmark
from lipucb.experiment.registry import make_noise

SIGMA, DELTA = 0.10, 0.05
HORIZONS = (1_000, 3_000, 10_000)
PEAKS = (1.0, 0.8)
SEEDS = 3


class ScaledTriangle(Benchmark):
    def __init__(self, peak):
        super().__init__(name=f"triangle_peak{peak}", dimension=1,
                         bounds=((0.0, 1.0),), lipschitz_constant=1.0)
        self.peak = float(peak)

    def evaluate(self, x):
        p = self.check_in_domain(x)
        return float(self.peak - abs(p[0] - 0.3))

    @property
    def optimum(self):
        return np.array([0.3])

    @property
    def optimum_value(self):
        return self.peak


# (label, factory) -- the grid conditions use the SAME class as the paper's
# reference implementation, only at different resolutions.
def arms(bench, horizon, rng):
    common = dict(bounds=bench.bounds, rng=rng, horizon=horizon,
                  lipschitz_constant=bench.lipschitz_constant,
                  sigma=SIGMA, delta=DELTA, tie_break="random")
    q = FaithfulLiPUCB.default_grid_points_per_axis(
        1, bench.lipschitz_constant, SIGMA, horizon)
    return {
        "exact": lambda: ExactMax1DLiPUCB(**common),
        "grid x1": lambda: FaithfulLiPUCB(**common),
        "grid x1/4": lambda: FaithfulLiPUCB(
            grid_points_per_axis=(q - 1) // 4 + 1,
            require_grid_condition=False, **common),
    }


def job(spec):
    peak, horizon, seed, arm = spec
    bench = ScaledTriangle(peak)
    noise = make_noise("gaussian", sigma=SIGMA)
    aseed, nseed = np.random.SeedSequence(seed).spawn(2)
    algo = arms(bench, horizon, np.random.default_rng(aseed))[arm]()
    rng = np.random.default_rng(nseed)
    regret = 0.0
    for t in range(1, horizon + 1):
        x = algo.pull(t)
        value = bench.evaluate(x)
        algo.receive_reward(t, noise.observe(value, rng))
        regret += bench.optimum_value - value
    return (peak, horizon, arm, regret)


def main():
    specs = [(peak, horizon, seed, arm)
             for peak in PEAKS
             for horizon in HORIZONS
             for seed in range(SEEDS)
             for arm in ("exact", "grid x1", "grid x1/4")]
    print(f"{len(specs)} runs", flush=True)
    out = {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for peak, horizon, arm, regret in pool.map(job, specs):
            out.setdefault((peak, horizon, arm), []).append(regret)

    print(f"\n{'f*':>5s} {'T':>6s} {'exact':>9s} {'grid x1':>9s} "
          f"{'grid x1/4':>10s}   grid/exact  (x1 / x1/4)")
    for peak in PEAKS:
        for horizon in HORIZONS:
            e = statistics.fmean(out[(peak, horizon, "exact")])
            g1 = statistics.fmean(out[(peak, horizon, "grid x1")])
            g4 = statistics.fmean(out[(peak, horizon, "grid x1/4")])
            print(f"{peak:5.2f} {horizon:6d} {e:9.1f} {g1:9.1f} {g4:10.1f}   "
                  f"{g1/e:.3f}x / {g4/e:.3f}x", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
