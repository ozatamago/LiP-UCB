"""Experiment H: does the family select its best member, or collapse onto
its finest one?

Experiment G found that at the exploration level LiP-UCB itself prefers
(C = 0.0625) the binding constraint at the selected point is the FINEST
retained scale in essentially every round, while at a high exploration level
(C = 1) many scales bind and the binding scale refines as the run proceeds.
That suggests a mechanism for the deficit found in Major Issue 4.2: the
minimum defining the envelope is won by whichever cone has the smallest
``gamma + L r_m``, and ``L r_m`` falls geometrically in ``m`` while ``gamma``
grows only like ``1/sqrt(N)``, so the fine end wins unless exploration keeps
the fine cells starved.

This turns that into a falsifiable prediction. Truncate the family at ``k``
and compare against the single scale ``k``:

  collapse:  regret(family {0..k}) == regret(single k)    for every k
  selection: regret(family {0..k}) == min_{j<=k} regret(single j)

The two coincide only where ``k`` is itself the best member, so any ``k``
past the best separates them. Both arms carry the union-bound constant
honest to their own cover, so the comparison is not rigged either way; the
prefix at ``k = M`` is the reference algorithm exactly (tested).

Usage:
    lipucb/bin/python scripts/probe_scale_collapse.py --seeds 40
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

import numpy as np

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.experiment.registry import make_benchmark
from lipucb.experiment.runner import SingleRunConfig, run_single

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _stats import describe, paired_ratio  # noqa: E402

OUT = Path("/private/tmp/claude-501/-Users-yusuke-Desktop-Program-LiP-UCB/"
           "b8366692-9ee6-43d7-8619-3ba0e8f8ed20/scratchpad")
BENCHMARKS = ("triangle_peak08", "sine_peak08")
HORIZON, SIGMA, DELTA, TIE_BREAK = 10_000, 0.10, 0.05, "random"
# One coefficient from each regime experiment G identified.
COEFFICIENTS = (0.0625, 1.0)


def depth(bench: str) -> int:
    b = make_benchmark(bench)
    return FaithfulLiPUCB.scale_family(
        b.dimension, float(b.lipschitz_constant), SIGMA, HORIZON)["M"]


def pinned_grid(bench: str) -> int:
    b = make_benchmark(bench)
    return FaithfulLiPUCB.default_grid_points_per_axis(
        b.dimension, float(b.lipschitz_constant), SIGMA, HORIZON)


def job(spec):
    arm, k, coefficient, bench, seed = spec
    result = run_single(SingleRunConfig(
        benchmark=bench, noise="gaussian", horizon=HORIZON, seed=seed,
        noise_sigma=SIGMA, algo_sigma=SIGMA, delta=DELTA, output_dir=None,
        algorithm=("lip_ucb_scale_subset" if arm == "prefix"
                   else "lip_ucb_single_scale"),
        scale=int(k), allow_scale_beyond_M=True, tie_break=TIE_BREAK,
        beta_coefficient=coefficient,
        grid_points_per_axis=pinned_grid(bench)))
    return (arm, k, coefficient, bench, seed,
            float(result["summary"]["final_cumulative_regret"]))


def main():
    raise SystemExit(
        "Superseded on 2026-09-26 by scripts/run_revision_42.py (experiment H). This driver\n"
        "writes to a purged session scratchpad and predates the audit in\n"
        "paper/manuscript_revision/rerun_audit_4_2_4_3_2026_09_26.md; it is\n"
        "kept only as a record of how the earlier numbers were produced.")
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=40)
    args = ap.parse_args()

    jobs = []
    for bench in BENCHMARKS:
        for k in range(depth(bench) + 1):
            for c in COEFFICIENTS:
                for arm in ("prefix", "single"):
                    jobs += [(arm, k, c, bench, 4_000 + s)
                             for s in range(args.seeds)]
    path = OUT / "scale_collapse.json"
    rows = json.loads(path.read_text()) if path.exists() else []
    done = {tuple(r[:5]) for r in rows}
    todo = [j for j in jobs if j not in done]
    print("=== 4.2 EXPERIMENT H: collapse onto the finest scale? ===")
    print(f"{len(jobs)} runs ({len(todo)} to run)", flush=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for i, row in enumerate(pool.map(job, todo, chunksize=1), 1):
            rows.append(row)
            if i % 100 == 0:
                path.write_text(json.dumps(rows))
                print(f"  {i}/{len(todo)}", flush=True)
    path.write_text(json.dumps(rows))

    cells = {}
    for arm, k, c, bench, seed, regret in rows:
        cells.setdefault((bench, c, arm, k), {})[seed] = regret
    for bench in BENCHMARKS:
        M = depth(bench)
        for c in COEFFICIENTS:
            ks = [k for k in range(M + 1)
                  if (bench, c, "prefix", k) in cells
                  and (bench, c, "single", k) in cells]
            if not ks:
                continue
            print(f"\n{bench}, T = {HORIZON}, C = {c}  (M = {M})")
            print(f"{'k':>4}{'prefix {0..k}':>15}{'single k':>12}"
                  f"{'best single j<=k':>18}{'prefix / single k':>26}"
                  f"{'prefix / best j<=k':>26}")
            singles = {k: statistics.median(
                cells[(bench, c, "single", k)].values()) for k in ks}
            for k in ks:
                pre = cells[(bench, c, "prefix", k)]
                sing = cells[(bench, c, "single", k)]
                seeds = sorted(set(pre) & set(sing))
                a = [pre[s] for s in seeds]
                b = [sing[s] for s in seeds]
                best_j = min(ks[:ks.index(k) + 1], key=lambda j: singles[j])
                bb = cells[(bench, c, "single", best_j)]
                common = sorted(set(pre) & set(bb))
                r1 = paired_ratio(a, b, "median")
                r2 = paired_ratio([pre[s] for s in common],
                                  [bb[s] for s in common], "median")
                mark = lambda r: "*" if r["excludes_one"] else " "
                print(f"{k:>4}{describe(a)['median']:>15.1f}"
                      f"{describe(b)['median']:>12.1f}"
                      f"{singles[best_j]:>13.1f} (j={best_j})"
                      f"{r1['ratio']:>16.3f}{mark(r1)}"
                      f" [{r1['lo']:.2f},{r1['hi']:.2f}]"
                      f"{r2['ratio']:>14.3f}{mark(r2)}"
                      f" [{r2['lo']:.2f},{r2['hi']:.2f}]")
    print("\n  * = the 95% bootstrap interval excludes 1")
    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
