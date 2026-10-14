"""Diagnostic F: how far does a round's information actually travel?

The review asks for evidence that the mechanism fires -- that bounds tighten
at locations which are not resampled. Counting "grid points whose bound came
down because of an observation elsewhere" naively is useless: the cone reaches
every grid point, so the count is ~100% and proves nothing. Two decompositions
make it evidence.

1. ``outside_count`` -- grid points whose bound came down at round t while
   lying OUTSIDE every cell visited at round t. Only the cone ``L ||x - z||``
   can lower those, so this is identically zero for the no-propagation
   ablation and positive exactly when the claimed mechanism fires. This is
   the primary number.

2. Distance bands at ``2 r_m``. A scale-m cell containing ``x_t`` has its
   center within ``r_m`` of ``x_t`` and covers points within ``r_m`` of that
   center, so purely local information reaches at most ``2 r_m``. The bands
   say which scale's reach a decrease crossed.

Also reported: ``distant_share``, the fraction of grid points whose envelope
LEVEL (not just its last decrease) is attained by a cell that does not contain
them.

The run-record CSV schema is deliberately untouched -- provenance depends on
it -- so this writes its own file.

Usage:
    lipucb/bin/python scripts/export_propagation_diagnostics.py \
        --algorithm lip_ucb_faithful --benchmark triangle_1d \
        --horizon 10000 --seed 0 --tie-break first
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402

from lipucb.experiment.registry import (  # noqa: E402
    make_algorithm,
    make_benchmark,
    make_noise,
)

CHECKPOINT_FRACTIONS = (0.01, 0.05, 0.10, 0.25, 0.50, 1.00)


def collect(
    algorithm: str,
    benchmark: str,
    horizon: int,
    seed: int,
    sigma: float = 0.10,
    delta: float = 0.05,
    noise: str = "gaussian",
    tie_break: str = "first",
    grid_points_per_axis: int | None = None,
    **extra,
) -> dict:
    """Run one trajectory with diagnostics on and summarise the reach."""
    bench = make_benchmark(benchmark)
    noise_model = make_noise(noise, sigma=sigma)
    # Same seed derivation as the runner, so a diagnostic run reproduces the
    # trajectory of the corresponding recorded run exactly.
    algo_seed, noise_seed = np.random.SeedSequence(seed).spawn(2)
    params = {
        "horizon": horizon,
        "sigma": sigma,
        "delta": delta,
        "lipschitz_constant": bench.lipschitz_constant,
        "tie_break": tie_break,
        "diagnostics": True,
        **extra,
    }
    if grid_points_per_axis is not None:
        params["grid_points_per_axis"] = grid_points_per_axis
    algo = make_algorithm(
        algorithm, bench, np.random.default_rng(algo_seed), params=params
    )
    noise_rng = np.random.default_rng(noise_seed)

    checkpoints = {max(1, int(f * horizon)): None for f in CHECKPOINT_FRACTIONS}
    for t in range(1, horizon + 1):
        x = algo.pull(t)
        algo.receive_reward(t, noise_model.observe(bench.evaluate(x), noise_rng))
        if t in checkpoints:
            checkpoints[t] = algo.envelope_attribution()

    log = algo.propagation_log
    counts = np.asarray(log["counts"])
    outside = np.asarray(log["outside_count"])
    reach = np.asarray(log["max_distance"])
    outside_reach = np.asarray(log["outside_reach"])
    return {
        "config": {
            "algorithm": algorithm, "benchmark": benchmark, "horizon": horizon,
            "seed": seed, "sigma": sigma, "delta": delta, "noise": noise,
            "tie_break": tie_break,
            "grid_points_per_axis": algo.grid_points_per_axis,
            "M": algo.M,
            "radii": algo.radii,
        },
        "bands": log["bands"],
        "band_edges": log["band_edges"],
        "band_totals": counts.sum(axis=0).tolist(),
        "band_decrease": np.asarray(log["decrease"]).sum(axis=0).tolist(),
        "outside_total": int(outside.sum()),
        "outside_rounds": int((outside > 0).sum()),
        "outside_reach_max": float(outside_reach.max()),
        "reach_max": float(reach.max()),
        "reach_mean": float(reach.mean()),
        "reach_quantiles": {
            str(q): float(np.quantile(reach, q)) for q in (0.5, 0.9, 0.99, 1.0)
        },
        "best_point_attribution": algo.best_point_attribution(),
        "level_attribution": {str(t): v for t, v in checkpoints.items()},
        "per_round": {
            "counts": counts.tolist(),
            "outside_count": outside.tolist(),
            "max_distance": reach.tolist(),
        },
    }


def write(summary: dict, outdir: Path) -> tuple[Path, Path]:
    cfg = summary["config"]
    stem = (
        f"{cfg['algorithm']}_{cfg['benchmark']}_T{cfg['horizon']}"
        f"_seed{cfg['seed']}_tb{cfg['tie_break']}"
    )
    outdir.mkdir(parents=True, exist_ok=True)
    per_round = summary.pop("per_round")
    json_path = outdir / f"{stem}.json"
    json_path.write_text(json.dumps(summary, indent=2, sort_keys=True))

    csv_path = outdir / f"{stem}.csv"
    with csv_path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["t", *summary["bands"], "outside_count", "max_distance"])
        for i, (row, out, dist) in enumerate(
            zip(per_round["counts"], per_round["outside_count"],
                per_round["max_distance"]),
            start=1,
        ):
            writer.writerow([i, *row, out, dist])
    return json_path, csv_path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--algorithm", default="lip_ucb_faithful")
    ap.add_argument("--benchmark", default="triangle_1d")
    ap.add_argument("--horizon", type=int, default=10_000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--sigma", type=float, default=0.10)
    ap.add_argument("--tie-break", default="first", choices=["first", "random"])
    ap.add_argument("--grid-points-per-axis", type=int, default=None)
    ap.add_argument(
        "--outdir", default=str(ROOT / "results/raw/trial_ablations/F")
    )
    args = ap.parse_args()

    summary = collect(
        algorithm=args.algorithm, benchmark=args.benchmark,
        horizon=args.horizon, seed=args.seed, sigma=args.sigma,
        tie_break=args.tie_break,
        grid_points_per_axis=args.grid_points_per_axis,
    )
    json_path, csv_path = write(summary, Path(args.outdir))
    print(f"wrote {json_path}")
    print(f"wrote {csv_path}")
    print(
        f"  outside-cell decreases: {summary['outside_total']} over "
        f"{summary['outside_rounds']} rounds; max reach "
        f"{summary['reach_max']:.4g} (outside: "
        f"{summary['outside_reach_max']:.4g})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
