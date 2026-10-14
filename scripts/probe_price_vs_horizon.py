"""Experiment I: is the price of not knowing the scale a constant, or a rate?

Experiment H priced the multiscale family against the best, median and worst
fixed scale at a single horizon.  A single horizon cannot say where that price
lives.  If the ratio family / best-fixed is flat in ``T`` the price sits in the
constant and the rate is unaffected, which is what the analysis predicts; if
it grows in ``T`` the price sits in the rate, which would be a much heavier
finding than anything else in this section.

Note what a flat curve can and cannot establish.  Thirty-fold in ``T`` bounds
the growth; it does not prove a constant.  The sentence this experiment earns
is "no growth was detected between 1e3 and 3e4", and no more.

Two design points, both inherited from the rest of Major Issue 4.2:

  * The candidate grid is pinned at its value for the LARGEST horizon.  Its
    default is a function of ``T``, so without pinning the scale family and
    the candidate set would move together and the sweep would confound them.
  * ``M`` itself depends on ``T``, so the family gains members as ``T`` grows
    while the hindsight-best fixed scale also moves.  That is not a confound;
    it is the adaptivity being measured.

The family arm is the reference algorithm itself rather than the truncated
family at ``k = M`` that experiment H used.  The two coincide (tested in
tests/test_scale_subset.py), and the claim reads on the real algorithm.

Usage:
    lipucb/bin/python scripts/probe_price_vs_horizon.py --seeds 40
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.experiment.registry import make_benchmark
from lipucb.experiment.runner import SingleRunConfig, run_single

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _stats import describe, paired_ratio  # noqa: E402

OUT = Path("/private/tmp/claude-501/-Users-yusuke-Desktop-Program-LiP-UCB/"
           "b8366692-9ee6-43d7-8619-3ba0e8f8ed20/scratchpad")
BENCHMARKS = ("triangle_peak08", "sine_peak08")
HORIZONS = (1_000, 3_000, 10_000, 30_000)
PIN = max(HORIZONS)
SIGMA, DELTA, TIE_BREAK = 0.10, 0.05, "random"
COEFFICIENTS = (0.0625, 1.0)


def depth(bench: str, T: int) -> int:
    b = make_benchmark(bench)
    return FaithfulLiPUCB.scale_family(
        b.dimension, float(b.lipschitz_constant), SIGMA, T)["M"]


def pinned_grid(bench: str) -> int:
    b = make_benchmark(bench)
    return FaithfulLiPUCB.default_grid_points_per_axis(
        b.dimension, float(b.lipschitz_constant), SIGMA, PIN)


def job(spec):
    arm, k, T, coefficient, bench, seed = spec
    extra = ({} if arm == "family" else
             {"scale": int(k), "allow_scale_beyond_M": True})
    result = run_single(SingleRunConfig(
        benchmark=bench, noise="gaussian", horizon=T, seed=seed,
        noise_sigma=SIGMA, algo_sigma=SIGMA, delta=DELTA, output_dir=None,
        algorithm=("lip_ucb_faithful" if arm == "family"
                   else "lip_ucb_single_scale"),
        tie_break=TIE_BREAK, beta_coefficient=coefficient,
        grid_points_per_axis=pinned_grid(bench), **extra))
    return (arm, k, T, coefficient, bench, seed,
            float(result["summary"]["final_cumulative_regret"]))


def main():
    raise SystemExit(
        "Superseded on 2026-09-26 by scripts/run_revision_42.py (experiment I). This driver\n"
        "writes to a purged session scratchpad and predates the audit in\n"
        "paper/manuscript_revision/rerun_audit_4_2_4_3_2026_09_26.md; it is\n"
        "kept only as a record of how the earlier numbers were produced.")
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=40)
    args = ap.parse_args()

    jobs = []
    for bench in BENCHMARKS:
        for T in HORIZONS:
            for c in COEFFICIENTS:
                arms = [("family", -1)] + [("single", k)
                                           for k in range(depth(bench, T) + 1)]
                for arm, k in arms:
                    jobs += [(arm, k, T, c, bench, 5_000 + s)
                             for s in range(args.seeds)]
    # Cheap horizons first, so a partial run still carries whole cross-sections.
    jobs.sort(key=lambda j: j[2])

    path = OUT / "price_vs_horizon.json"
    rows = json.loads(path.read_text()) if path.exists() else []
    done = {tuple(r[:6]) for r in rows}
    todo = [j for j in jobs if j not in done]
    print("=== 4.2 EXPERIMENT I: does the price grow with T? ===")
    print(f"{len(jobs)} runs ({len(todo)} to run)", flush=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for i, row in enumerate(pool.map(job, todo, chunksize=1), 1):
            rows.append(row)
            if i % 100 == 0:
                path.write_text(json.dumps(rows))
                print(f"  {i}/{len(todo)}", flush=True)
    path.write_text(json.dumps(rows))
    report(rows)


def report(rows):
    cells = {}
    for arm, k, T, c, bench, seed, regret in rows:
        cells.setdefault((bench, c, T, arm, k), {})[seed] = regret
    for bench in BENCHMARKS:
        for c in COEFFICIENTS:
            print(f"\n{bench}, C = {c}")
            print(f"{'T':>7}{'M':>4}{'family':>10}{'best m':>8}"
                  f"{'its regret':>12}{'family / best fixed':>26}"
                  f"{'family / worst fixed':>26}")
            for T in HORIZONS:
                fam = cells.get((bench, c, T, "family", -1))
                M = depth(bench, T)
                sing = {k: cells[(bench, c, T, "single", k)]
                        for k in range(M + 1)
                        if (bench, c, T, "single", k) in cells}
                if not fam or len(sing) < M + 1:
                    continue
                med = {k: statistics.median(v.values()) for k, v in sing.items()}
                order = sorted(med, key=lambda k: med[k])
                out = []
                for k in (order[0], order[-1]):
                    s = sorted(set(fam) & set(sing[k]))
                    r = paired_ratio([fam[x] for x in s],
                                     [sing[k][x] for x in s], "median")
                    out.append(f"{r['ratio']:>10.3f}"
                               f"{'*' if r['excludes_one'] else ' '}"
                               f" [{r['lo']:.2f},{r['hi']:.2f}]")
                print(f"{T:>7}{M:>4}{describe(list(fam.values()))['median']:>10.1f}"
                      f"{order[0]:>8}{med[order[0]]:>12.1f}"
                      + "".join(out))
    print("\n  * = the 95% bootstrap interval excludes 1")
    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
