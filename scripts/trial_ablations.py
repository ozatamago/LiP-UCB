"""Trial runs for the Major Issue 4.2 ablations (specification section 9).

NOT the paper's results: two benchmarks, three seeds. The purpose is to check,
before committing to production runs, that

  * variant C (no propagated cone) actually degrades -- the specification's
    pre-registered prediction is that this is the largest degradation of the
    three, and that if it does not appear the paper's central claim fails;
  * variant B's fixed scales go LINEAR in T while LiP-UCB does not, and the
    best fixed scale drifts upward with T as Proposition 1 predicts;
  * variant A's penalty widens with T;
  * variant E behaves as Corollary 13 says on either side of its hypothesis;
  * diagnostic F's cone-attributable count is what it is -- measured, not
    assumed.

Design notes that matter for the comparison:

  * The horizon-scan group (LiP-UCB, A, B) pins the argmax grid across every
    horizon. FaithfulLiPUCB derives M from the horizon and the default grid
    from M, so an unpinned scan would vary the grid resolution together with
    the horizon and confound the scale effect with the grid effect.
  * A run at T = 30,000 cannot be truncated to stand in for a run at
    T = 1,000: the horizon enters M, so those are different algorithms.
  * The grid-sensitivity group (E) is the one group that must NOT be pinned --
    the grid is its factor -- so it carries its own x1 reference.

Usage:
    lipucb/bin/python scripts/trial_ablations.py [--seeds 3] [--jobs 6]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB  # noqa: E402
from lipucb.experiment.registry import make_benchmark  # noqa: E402
from lipucb.experiment.runner import SingleRunConfig, run_single  # noqa: E402

RAW = ROOT / "results/raw/trial_ablations"
# Set by main() from --tie-break; the whole trial runs at one tie-break so
# every comparison within it is like-for-like.
TIE_BREAK = "first"
OUT = ROOT / "paper/manuscript_revision"

BENCHMARKS = ("triangle_1d", "two_peak_1d")
NOISE, SIGMA, DELTA = "gaussian", 0.10, 0.05
HORIZONS = (1_000, 3_000, 10_000, 30_000)
T_MAX = max(HORIZONS)
REFERENCE_T = 10_000  # the single horizon for the C / D / E groups

# The scan's pinned grid: the resolution the LONGEST horizon would pick. Every
# shorter horizon is then strictly finer than its own requirement, so the
# finite-grid condition holds throughout.
PINNED_GRID = FaithfulLiPUCB.default_grid_points_per_axis(1, 1.0, SIGMA, T_MAX)
# The deepest scale Algorithm 2 reaches at the longest horizon; the scan holds
# each of 0..SCAN_M fixed across all horizons.
SCAN_M = FaithfulLiPUCB.scale_family(1, 1.0, SIGMA, T_MAX)["M"]


def _jobs(seeds: int, tie_break: str) -> list[dict]:
    jobs: list[dict] = []
    for bench in BENCHMARKS:
        for seed in range(seeds):
            # --- horizon scan: reference, variant A, variant B -------------
            for horizon in HORIZONS:
                pinned = dict(
                    benchmark=bench, horizon=horizon, seed=seed,
                    grid_points_per_axis=PINNED_GRID, tie_break=tie_break,
                )
                jobs.append(dict(group="reference", algorithm="lip_ucb_faithful",
                                 **pinned))
                jobs.append(dict(group="A", algorithm="lip_ucb_no_recursive",
                                 **pinned))
                # Variant C joins the horizon scan: the trial at tie_break
                # "first" showed C BEATING the reference, so whether that gap
                # closes or widens with T is now the question the section
                # turns on, and a single horizon cannot answer it.
                for local_index in ("cone_truncated", "flat"):
                    jobs.append(dict(
                        group="C", algorithm="lip_ucb_no_propagation",
                        local_index=local_index, **pinned,
                    ))
                for scale in range(SCAN_M + 1):
                    jobs.append(dict(group="B", algorithm="lip_ucb_single_scale",
                                     scale=scale, allow_scale_beyond_M=True,
                                     **pinned))
            # --- variant D: both readings of GG Algorithm 1 ----------------
            for rule in ("algorithm1", "remark4"):
                jobs.append(dict(group="D", algorithm="gg_ps_plugin",
                                 benchmark=bench, horizon=REFERENCE_T, seed=seed,
                                 ps_rule=rule))
            # --- variant E: the grid is the factor, so no pinning ----------
            for name in ("lip_ucb_faithful", "lip_ucb_grid_q025",
                         "lip_ucb_grid_q050", "lip_ucb_grid_q200"):
                jobs.append(dict(group="E", algorithm=name, benchmark=bench,
                                 horizon=REFERENCE_T, seed=seed,
                                 tie_break=tie_break))
            # --- diagnostic F: both tie-breaks, plus C as the cross-check --
            for algorithm, tie in (
                ("lip_ucb_faithful", "first"),
                ("lip_ucb_faithful", "random"),
                ("lip_ucb_no_propagation", "random"),
            ):
                jobs.append(dict(group="F", algorithm=algorithm, benchmark=bench,
                                 horizon=REFERENCE_T, seed=seed, tie_break=tie,
                                 grid_points_per_axis=PINNED_GRID,
                                 diagnostics=True))
    return jobs


def _run(job: dict) -> dict:
    job = dict(job)
    group = job.pop("group")
    raw = Path(job.pop("raw"))
    tie_break = job.get("tie_break")
    started = time.perf_counter()
    cfg = SingleRunConfig(
        noise=NOISE, noise_sigma=SIGMA, algo_sigma=SIGMA, delta=DELTA,
        output_dir=str(raw / group), **job,
    )
    result = run_single(cfg)
    elapsed = time.perf_counter() - started
    row = {
        "group": group,
        "algorithm": job["algorithm"],
        "benchmark": job["benchmark"],
        "horizon": job["horizon"],
        "seed": job["seed"],
        "scale": job.get("scale"),
        "local_index": job.get("local_index"),
        "ps_rule": job.get("ps_rule"),
        "tie_break": tie_break,
        "grid_points_per_axis": job.get("grid_points_per_axis"),
        "final_regret": result["summary"]["final_cumulative_regret"],
        "seconds": elapsed,
        "rounds_per_sec": job["horizon"] / elapsed,
    }
    return row


def _run_diagnostic(job: dict) -> dict:
    from export_propagation_diagnostics import collect, write

    job = dict(job)
    job.pop("group")
    raw = Path(job.pop("raw"))
    job.pop("diagnostics", None)
    started = time.perf_counter()
    summary = collect(sigma=SIGMA, delta=DELTA, noise=NOISE, **job)
    elapsed = time.perf_counter() - started
    write(summary, raw / "F")
    return {
        "group": "F",
        "algorithm": job["algorithm"],
        "benchmark": job["benchmark"],
        "horizon": job["horizon"],
        "seed": job["seed"],
        "scale": None,
        "ps_rule": None,
        "tie_break": job["tie_break"],
        "grid_points_per_axis": summary["config"]["grid_points_per_axis"],
        "final_regret": None,
        "seconds": elapsed,
        "rounds_per_sec": job["horizon"] / elapsed,
        "outside_total": summary["outside_total"],
        "outside_rounds": summary["outside_rounds"],
        "reach_max": summary["reach_max"],
        "outside_reach_max": summary["outside_reach_max"],
        "distant_share_final": summary["level_attribution"][
            str(job["horizon"])
        ]["distant_share"],
        "below_ceiling_final": summary["level_attribution"][
            str(job["horizon"])
        ]["below_ceiling"],
    }


def _dispatch(job: dict) -> dict:
    return _run_diagnostic(job) if job["group"] == "F" else _run(job)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--tie-break", default="first", choices=["first", "random"])
    args = ap.parse_args()

    global RAW
    if args.tie_break != "first":
        RAW = RAW.parent / f"trial_ablations_tb{args.tie_break}"
    jobs = _jobs(args.seeds, args.tie_break)
    for job in jobs:
        job["raw"] = str(RAW)
    rounds = sum(j["horizon"] for j in jobs)
    by_group: dict[str, int] = {}
    for j in jobs:
        by_group[j["group"]] = by_group.get(j["group"], 0) + 1
    print(f"tie-break {args.tie_break}; pinned argmax grid q = {PINNED_GRID}; "
          f"scan scales 0..{SCAN_M}")
    print(f"{len(jobs)} runs, {rounds:,} rounds total")
    for group in sorted(by_group):
        print(f"  {group}: {by_group[group]} runs")
    if args.dry_run:
        return 0

    RAW.mkdir(parents=True, exist_ok=True)
    print(f"writing to {RAW}")
    started = time.perf_counter()
    rows: list[dict] = []
    # Longest runs first so the tail of the pool is not one 30,000-round job.
    jobs.sort(key=lambda j: -j["horizon"])
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for i, row in enumerate(pool.map(_dispatch, jobs), start=1):
            rows.append(row)
            if i % 20 == 0 or i == len(jobs):
                done = time.perf_counter() - started
                print(
                    f"  [{i}/{len(jobs)}] {done/60:.1f} min elapsed, "
                    f"~{done/i*(len(jobs)-i)/60:.1f} min left",
                    flush=True,
                )

    fields = sorted({k for row in rows for k in row})
    path = RAW / "summary.csv"
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nwrote {path}  ({time.perf_counter()-started:.0f} s wall clock)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
