"""Major Issue 4.2, re-run after the 2026-09-26 audit.

One driver for every 4.2 experiment the paper keeps, one run store, one
process pool.  Three corrections against the earlier probes:

1. Selection is separated from evaluation.  Wherever a "best" fixed scale (or
   a best exploration coefficient) is compared against, it is chosen on a
   TUNING block of seeds and the ratio is reported on a disjoint EVALUATION
   block.  The earlier code chose the best scale on the very seeds it then
   scored, so its bootstrap interval ignored the selection.  Hindsight-best
   comparisons are still computable from the stored runs, but only as
   exploratory description, labelled as such.

2. Diagnostics ride on the runs they explain.  They are hooks on the reported
   run, not separate loops with their own seeding and grid:
     D  (propagation gap)      on A's reference arm, first N_D eval seeds
     E  (value of the running  on B's reference arm -- which is also C's
         minimum)                comparison arm -- first N_E eval seeds, so
                                 E's grid, constants and seeds are C's exactly.
                                 Earlier, C pinned the grid at the largest
                                 horizon while E used each horizon's default
                                 (513 against 2049 points on triangle at T=1e3)
     G  (binding scale)        on I's family arm at T in {1e3, 1e4}
   Each diagnostic flag is trajectory-neutral (tested), so the run IS the
   reported run.

3. Nothing is transcribed.  E's earlier output printed regret ratios typed
   into the source; every number now comes from the stored runs.

Common conventions
  * f* = 0.8 instances (at f* = 1 the envelope's ceiling is attained and the
    selection degenerates to tie-breaking).
  * Gaussian noise; the generating sigma equals the algorithm's sigma.
  * Every experiment except A pins the candidate grid at its value for the
    largest horizon, 3e4, so a horizon or scale comparison never moves the
    candidate set.  A varies sigma at T = 1e4 on each sigma's default grid;
    sigma therefore also moves M and the grid, and A is reported as such.
  * beta_coefficient C (F-I) replaces the paper's confidence radius by
    beta_t = C log(t+1).  Those arms are deliberate exploration-matched
    analyses, NOT the theorem's setting, whatever the class is called.

Usage:
    lipucb/bin/python scripts/run_revision_42.py --dry-run
    lipucb/bin/python scripts/run_revision_42.py --workers 6
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.experiment.registry import make_benchmark
from lipucb.experiment.runner import SingleRunConfig, run_single
from _persist import REVISION, Store, run_id, write_provenance  # noqa: E402

EXPERIMENT = "ablation_4_2"
BENCHMARKS = ("triangle_peak08", "sine_peak08")
DELTA, TIE_BREAK = 0.05, "random"
SIGMAS = tuple(round(0.01 * 10 ** (k / 4), 4) for k in range(7))
SIGMA_MAIN = 0.10
HORIZONS = (1_000, 3_000, 10_000, 30_000)
PIN_HORIZON = max(HORIZONS)
T_A = 10_000
SWEEP_HORIZONS = (1_000, 10_000)
SWEEP_SCALES = {"triangle_peak08": (0, 2, 4, 6), "sine_peak08": (0, 1, 2, 4)}
SWEEP_COEFFICIENTS = (0.0156, 0.0312, 0.0625, 0.125, 0.25, 0.5, 1.0, 2.0,
                      4.0, 8.0)
PRICE_COEFFICIENTS = (0.0625, 1.0)
T_H = 10_000
G_HORIZONS = (1_000, 10_000)

EVAL0, TUNE0 = 1_000, 9_000
N = {"A": 150, "B": 55, "C": 55, "D": 20, "E": 20, "F": 40, "G": 40,
     "H": 40, "I": 40, "TUNE": 20}
E_STRIDE = 10          # E's domain-wide gap is sampled; the decision check
                       # is taken every round


def eval_seeds(n):
    return [EVAL0 + s for s in range(n)]


def tune_seeds(n=None):
    return [TUNE0 + s for s in range(N["TUNE"] if n is None else n)]


def pinned_grid(bench: str) -> int:
    b = make_benchmark(bench)
    return FaithfulLiPUCB.default_grid_points_per_axis(
        b.dimension, float(b.lipschitz_constant), SIGMA_MAIN, PIN_HORIZON)


def depth(bench: str, T: int) -> int:
    b = make_benchmark(bench)
    return FaithfulLiPUCB.scale_family(
        b.dimension, float(b.lipschitz_constant), SIGMA_MAIN, T)["M"]


def spec(arm, bench, T, seed, *, sigma=SIGMA_MAIN, beta=None, scale=None,
         pinned=True):
    """A run's full identity.  The diagnostic riding on it is a function of
    the identity, so every experiment that asks for this run gets the same
    key and the same record."""
    grid = pinned_grid(bench) if pinned else None
    diag = None
    if arm == "reference" and beta is None and not pinned and T == T_A \
            and seed < EVAL0 + N["D"]:
        diag = "D"
    elif arm == "reference" and beta is None and pinned \
            and EVAL0 <= seed < EVAL0 + N["E"]:
        diag = "E"
    elif arm == "reference" and beta in PRICE_COEFFICIENTS and pinned \
            and T in G_HORIZONS and EVAL0 <= seed < EVAL0 + N["G"]:
        diag = "G"
    return {"experiment": EXPERIMENT, "arm": arm, "benchmark": bench,
            "horizon": T, "sigma": sigma, "beta_coefficient": beta,
            "scale": scale, "grid_points_per_axis": grid, "seed": seed,
            "delta": DELTA, "tie_break": TIE_BREAK, "diag": diag}


# ------------------------------------------------------------------ builders
# Each returns the specs an experiment reads; the report imports these, so
# what is aggregated is by construction what was run.
def jobs_A():
    out = []
    for bench in BENCHMARKS:
        for sigma in SIGMAS:
            for s in eval_seeds(N["A"]):
                for arm in ("reference", "no_propagation"):
                    out.append(spec(arm, bench, T_A, s, sigma=sigma,
                                    pinned=False))
    return out


def jobs_B():
    out = []
    for bench in BENCHMARKS:
        M = depth(bench, PIN_HORIZON)
        for T in HORIZONS:
            out += [spec("reference", bench, T, s) for s in eval_seeds(N["B"])]
            for m in range(M + 1):
                out += [spec("single_scale", bench, T, s, scale=m)
                        for s in eval_seeds(N["B"]) + tune_seeds()]
    return out


def jobs_C():
    out = []
    for bench in BENCHMARKS:
        for T in HORIZONS:
            for s in eval_seeds(N["C"]):
                out += [spec("reference", bench, T, s),
                        spec("no_recursive", bench, T, s)]
    return out


def jobs_F():
    out = []
    for bench in BENCHMARKS:
        for T in SWEEP_HORIZONS:
            for c in SWEEP_COEFFICIENTS:
                seeds = eval_seeds(N["F"]) + tune_seeds()
                out += [spec("reference", bench, T, s, beta=c) for s in seeds]
                for m in SWEEP_SCALES[bench]:
                    out += [spec("single_scale", bench, T, s, beta=c, scale=m)
                            for s in seeds]
    return out


def jobs_H():
    out = []
    for bench in BENCHMARKS:
        M = depth(bench, T_H)
        for c in PRICE_COEFFICIENTS:
            for k in range(M + 1):
                out += [spec("prefix", bench, T_H, s, beta=c, scale=k)
                        for s in eval_seeds(N["H"])]
                out += [spec("single_scale", bench, T_H, s, beta=c, scale=k)
                        for s in eval_seeds(N["H"]) + tune_seeds()]
    return out


def jobs_I():
    out = []
    for bench in BENCHMARKS:
        for T in HORIZONS:
            M = depth(bench, T)
            for c in PRICE_COEFFICIENTS:
                out += [spec("reference", bench, T, s, beta=c)
                        for s in eval_seeds(N["I"])]
                for k in range(M + 1):
                    out += [spec("single_scale", bench, T, s, beta=c, scale=k)
                            for s in eval_seeds(N["I"]) + tune_seeds()]
    return out


BUILDERS = {"A": jobs_A, "B": jobs_B, "C": jobs_C, "F": jobs_F, "H": jobs_H,
            "I": jobs_I}


def all_jobs(only=None):
    unique = {}
    for name, build in BUILDERS.items():
        if only and name not in only:
            continue
        for j in build():
            unique.setdefault(run_id(j), j)
    return list(unique.values())


# ---------------------------------------------------------------- execution
ALGORITHM = {"reference": "lip_ucb_faithful",
             "no_propagation": "lip_ucb_no_propagation",
             "single_scale": "lip_ucb_single_scale",
             "prefix": "lip_ucb_scale_subset",
             "no_recursive": "lip_ucb_no_recursive"}


def _config(j):
    cfg = dict(benchmark=j["benchmark"], noise="gaussian",
               horizon=j["horizon"], seed=j["seed"], noise_sigma=j["sigma"],
               algo_sigma=j["sigma"], delta=DELTA, output_dir=None,
               tie_break=TIE_BREAK, algorithm=ALGORITHM[j["arm"]],
               beta_coefficient=j["beta_coefficient"],
               grid_points_per_axis=j["grid_points_per_axis"])
    if j["arm"] == "no_propagation":
        cfg["local_index"] = "cone_truncated"
    if j["arm"] in ("single_scale", "prefix"):
        cfg.update(scale=int(j["scale"]), allow_scale_beyond_M=True)
    if j["diag"] == "D":
        cfg["propagation_gap"] = True
    return SingleRunConfig(**cfg)


class _RecursionShadow:
    """Diagnostic E on the reported run's own path.

    A no-recursion envelope is fed exactly the observations the reference
    receives.  Before each update it records whether the choice the reference
    made would also be a maximizer of the shadow envelope (the only way the
    running minimum can change what the algorithm does); after each update,
    every E_STRIDE rounds, the domain-wide gap the minimum buys.
    """

    def __init__(self, j):
        self.j = j
        self.shadow = None
        T = j["horizon"]
        self.agree = np.zeros(T, dtype=bool)
        self.max_diff = np.zeros(T, dtype=np.float32)
        # Exact agreement of two maximizers is too strict a test of whether
        # the decision changed in a way that matters: the neighbouring grid
        # point costs almost nothing.  So also: how far below the shadow's
        # maximum the choice sits, how far the choice is from the nearest
        # shadow maximizer, and what the shadow's nearest maximizer is worth
        # under the TRUE function relative to the choice.
        self.shortfall = np.zeros(T, dtype=np.float32)
        self.distance = np.zeros(T, dtype=np.float32)
        self.value_diff = np.zeros(T, dtype=np.float32)
        self.gap, self.gap_q, self.level = [], [], []
        self.benchmark = make_benchmark(j["benchmark"])

    def before(self, t, x, alg):
        from lipucb.algorithms.lip_ucb_ablations import NoRecursiveLiPUCB
        if self.shadow is None:
            b = make_benchmark(self.j["benchmark"])
            self.shadow = NoRecursiveLiPUCB(
                bounds=b.bounds, horizon=self.j["horizon"],
                lipschitz_constant=float(b.lipschitz_constant),
                sigma=self.j["sigma"], delta=DELTA, tie_break=TIE_BREAK,
                grid_points_per_axis=self.j["grid_points_per_axis"],
                rng=np.random.default_rng(0))   # never asked to choose
            assert np.array_equal(self.shadow._grid, alg._grid)
            assert self.shadow.M == alg.M
            assert self.shadow._log_const == alg._log_const
        if t == 1:
            self.agree[0] = True
            return
        grid = alg._grid[:, 0]
        idx = int(np.argmin(np.abs(grid - x[0])))
        sh = self.shadow._envelope
        sh_max = float(sh.max())
        self.agree[t - 1] = bool(sh[idx] >= sh_max - 1e-12)
        self.max_diff[t - 1] = sh_max - float(alg._envelope.max())
        self.shortfall[t - 1] = sh_max - float(sh[idx])
        maximizers = np.flatnonzero(sh >= sh_max - 1e-12)
        near = int(maximizers[np.argmin(np.abs(grid[maximizers] - x[0]))])
        self.distance[t - 1] = abs(float(grid[near]) - float(x[0]))
        self.value_diff[t - 1] = (
            float(self.benchmark.evaluate(np.asarray([grid[near]])))
            - float(self.benchmark.evaluate(np.asarray([x[0]]))))

    def after(self, t, x, reward, alg):
        self.shadow._last_point = x
        self.shadow.receive_reward(t, reward)
        if t % E_STRIDE == 0:
            gap = self.shadow._envelope - alg._envelope
            idx = int(np.argmin(np.abs(alg._grid[:, 0] - x[0])))
            self.gap.append(float(gap.mean()))
            self.gap_q.append(float(gap[idx]))
            self.level.append(float(alg._envelope.mean()))

    def report(self):
        a = self.agree[1:]
        return {"mean_gap_over_domain": float(np.mean(self.gap)),
                "mean_gap_at_query": float(np.mean(self.gap_q)),
                "mean_envelope_level": float(np.mean(self.level)),
                "gap_over_level": float(np.mean(self.gap) / np.mean(self.level)),
                "cells_final": int(self.shadow._cell_count),
                "fraction_rounds_choice_also_shadow_argmax": float(a.mean()),
                "mean_max_difference": float(self.max_diff[1:].mean()),
                "mean_shortfall_at_choice": float(self.shortfall[1:].mean()),
                "mean_distance_to_shadow_argmax": float(self.distance[1:].mean()),
                "median_distance_to_shadow_argmax": float(np.median(self.distance[1:])),
                "mean_value_diff_shadow_minus_choice": float(self.value_diff[1:].mean()),
                "mean_abs_value_diff": float(np.abs(self.value_diff[1:]).mean())}


def execute(j):
    store = Store(REVISION, EXPERIMENT)
    record = store.load(j)
    if record is not None:
        return j, True
    before = after = None
    extra = {}
    history_extra = {}
    diag = j["diag"]
    if diag == "E":
        shadow = _RecursionShadow(j)
        before, after = shadow.before, shadow.after
    elif diag == "G":
        box = {}

        def before(t, x, alg):
            if t == 1:
                alg.binding_scale = True       # neutral; see test_binding_scale

        def after(t, x, reward, alg):
            if t == j["horizon"]:
                box["report"] = alg.binding_scale_report()
                box["M"] = int(alg.M)
    result = run_single(_config(j), before_update=before, after_update=after)
    if diag == "D":
        extra = {"propagation": result["summary"]["propagation_report"]}
    elif diag == "E":
        extra = {"recursion": shadow.report()}
        history_extra = {"choice_also_shadow_argmax": shadow.agree,
                         "shadow_minus_reference_max": shadow.max_diff,
                         "shadow_shortfall_at_choice": shadow.shortfall,
                         "distance_to_shadow_argmax": shadow.distance,
                         "value_diff_shadow_minus_choice": shadow.value_diff}
    elif diag == "G":
        extra = {"binding": box["report"], "M": box["M"]}
    h = result["history"]
    store.save(j, result, extra=extra or None, history={
        "x": np.asarray(h["x"], dtype=np.float64),
        "reward": np.asarray(h["reward"], dtype=np.float64), **history_extra})
    return j, False


def cost_rank(j):
    """Expensive runs first, so the pool drains evenly at the end."""
    arm_w = {"prefix": 4.0, "reference": 1.5, "no_recursive": 1.5,
             "no_propagation": 1.2, "single_scale": 1.0}[j["arm"]]
    return -(j["horizon"] * arm_w * (2.0 if j["diag"] == "E" else 1.0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--only", nargs="*", choices=sorted(BUILDERS))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    jobs = all_jobs(args.only)
    store = Store(REVISION, EXPERIMENT)
    todo = [j for j in jobs if store.load(j) is None]
    per = {k: len(b()) for k, b in BUILDERS.items()}
    print(f"=== 4.2 re-run: {len(jobs)} unique runs "
          f"(per experiment before sharing: {per}), {len(todo)} to run ===",
          flush=True)
    for bench in BENCHMARKS:
        print(f"  {bench}: pinned grid {pinned_grid(bench)}, "
              f"M(T) = {[depth(bench, T) for T in HORIZONS]}")
    diag = {d: sum(1 for j in jobs if j["diag"] == d) for d in "DEG"}
    print(f"  diagnostics riding on runs: {diag}")
    if args.dry_run:
        return
    write_provenance(REVISION, EXPERIMENT, {"N": N, "runs_to_do": len(todo)})
    todo.sort(key=cost_rank)
    start = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(execute, j) for j in todo]
        for i, fut in enumerate(as_completed(futures), 1):
            fut.result()
            if i % 100 == 0 or i == len(todo):
                el = time.time() - start
                print(f"  {i}/{len(todo)}  {el/60:.1f} min", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
