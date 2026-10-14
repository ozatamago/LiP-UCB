"""Major Issue 4.1, production scope: E1-E5.

The review asks to "re-run all stochastic experiments with noise-calibrated
bonuses for every method", to state every constant and convention, and to add
a sensitivity plot for at least one confidence multiplier and one grid
resolution. What has been run so far is a focused subset: two one-dimensional
instances, Gaussian noise, one horizon. These stages close the gap.

  E1  comparison (1) over the whole suite: every method at the constants its
      own analysis prescribes, on six instances and five noise models.
  E2  the calibration's direction, checked on all five noise models. Each
      stock implementation fixes the constant in sigma sqrt(2 beta / n) and
      thereby assumes an implicit sigma; calibration should improve the
      methods whose implicit sigma is too large and worsen the others. This
      is our check that the calibration is what we say it is, not a request
      of the review.
  E3  comparison (2) in two dimensions: does the matched-beta crossover move
      with the input dimension?
  E4  comparison (3) in two dimensions, at the sample size a percentile needs.
  E5  grid-resolution sensitivity in two dimensions.

The suite spans the three factors that have each been found to change a
conclusion: the input dimension d, the near-optimality dimension d_near, and
whether f* touches the envelope's ceiling of 1 (at f* = 1 the maximum of the
envelope is identically 1 and the selection rule degenerates to tie-breaking).

Usage:
    lipucb/bin/python scripts/probe_calibration_production.py --stage e1
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lipucb.experiment.runner import SingleRunConfig, run_single

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _persist import Store, write_provenance  # noqa: E402

OUT = ROOT / "results/revision_4_1_sigma_corrected"

# d, f*, d_near spread across the suite; see the setup table.
# ridge_2d is the only instance with a large near-optimality dimension
# (d_near = 1 against 0-0.5 elsewhere), so it is the only one on which the
# input-dimension form of the bound is actually exercised.
SUITE = ("triangle_1d", "sine_1d", "triangle_peak08", "sine_peak08",
         "single_peak_2d_mid", "multi_peak_2d", "ridge_2d")
TWO_D = "single_peak_2d_mid"
# Parameters of the observation generators, not necessarily sub-Gaussian bounds.
NOISES = {"gaussian": 0.10, "rademacher": 0.10, "uniform": 0.10,
          "bernoulli": 0.50, "bounded_zero_mean": 0.10}
# For {-tau, +2*tau}, Hoeffding's lemma gives sigma = 3*tau/2.
ALGO_SIGMA = {**NOISES, "bounded_zero_mean": 0.15}
HORIZON, DELTA, TIE_BREAK = 10_000, 0.05, "random"
COEFFICIENTS = (0.002, 0.004, 0.008, 0.0156, 0.0312, 0.0625, 0.125, 0.25,
                0.5, 1.0, 2.0, 4.0, 8.0)

CALIBRATED = [
    ("LiP-UCB",            "lip_ucb_faithful", {}),
    ("GridUCB coarse",     "grid_ucb_cal",     {"grid_rule": "legacy"}),
    ("GridUCB matched",    "grid_ucb_cal",     {"grid_rule": "calibrated"}),
    ("HOO",                "hoo_cal",          {}),
    ("Zooming",            "zooming_cover_cal",      {}),
    ("HCT",                "hct_cal",          {}),
    ("POO",                "poo_cal",          {}),
    ("PCT",                "gpo_hct_cal",          {}),
    ("StoSOO",             "sto_soo_cal",      {"partition": "deterministic"}),
]
# E2 pairs each calibrated method with the stock implementation it replaces.
UNCALIBRATED = {
    "GridUCB matched": ("grid_ucb_rm", {}),
    "HOO": ("hoo_geocal", {}),
    "Zooming": ("zooming_cover_stock", {}),
    "HCT": ("hct_geocal", {}),
    "POO": ("poo_geocal", {}),
    "PCT": ("gpo_hct_geocal", {}),
    "StoSOO": ("sto_soo", {"partition": "deterministic"}),
}
MATCHED = ("LiP-UCB", "GridUCB matched", "HOO")


def make_run_config(spec, output_dir=None):
    """Separate the generated noise scale from the confidence-bound scale."""
    tag, label, algorithm, extra, bench, noise, seed = spec
    return SingleRunConfig(
        benchmark=bench, noise=noise, horizon=HORIZON, seed=seed,
        noise_sigma=NOISES[noise], algo_sigma=ALGO_SIGMA[noise],
        delta=DELTA, output_dir=output_dir,
        algorithm=algorithm, tie_break=TIE_BREAK, **extra)


# E2's calibrated arm is E1's run with the same seed: the configuration is
# identical, so it is stored once, under E1, and E2 reads it by key.
STORE_STAGE = {"e2_after": "e1"}


def run_key(spec):
    """Everything that determines the run.  The label alone does not: the two
    GridUCB settings share an algorithm name and differ only in ``extra``."""
    tag, label, algorithm, extra, bench, noise, seed = spec
    return {"stage": STORE_STAGE.get(tag, tag), "label": label, "algorithm": algorithm,
            "extra": extra, "benchmark": bench, "noise": noise,
            "noise_sigma": NOISES[noise], "algo_sigma": ALGO_SIGMA[noise],
            "horizon": HORIZON, "delta": DELTA, "tie_break": TIE_BREAK,
            "seed": seed}


def job(spec, history_root=None):
    """Run one spec, or return the stored run whose key matches exactly.

    Histories are kept as compressed arrays through ``_persist`` rather than
    per-round CSV (about 90 KB against 1.15 MB), which is what makes keeping
    every history affordable.  The bounded_zero_mean cells re-run earlier on
    09-26 predate this and keep their CSV histories under ``raw/``.
    """
    tag, label, algorithm, extra, bench, noise, seed = spec
    store = (None if history_root is None
             else Store(Path(history_root), STORE_STAGE.get(tag, tag)))
    key = run_key(spec)
    record = None if store is None else store.load(key)
    if record is None:
        result = run_single(make_run_config(spec, None))
        regret = float(result["summary"]["final_cumulative_regret"])
        if store is not None:
            store.save(key, result)
    else:
        regret = float(record["summary"]["final_cumulative_regret"])
    return (tag, label, bench, noise, seed, regret)


def run_jobs(jobs, path, every=1, workers=6, extra=None):
    """Completion is decided by the store, one exact key at a time; the
    ``prod_*.json`` row file is rebuilt from scratch on every call and is a
    convenience index, never the record of what has run."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    todo = []
    for spec in jobs:
        tag = spec[0]
        record = Store(path.parent, STORE_STAGE.get(tag, tag)).load(
            run_key(spec))
        if record is None:
            todo.append(spec)
        else:
            rows.append((tag, spec[1], spec[4], spec[5], spec[6],
                         float(record["summary"]["final_cumulative_regret"])))
    print(f"{len(jobs)} runs ({len(todo)} to run) -> {path}", flush=True)
    write_provenance(path.parent, path.stem,
                     {"runs_total": len(jobs), "runs_to_do": len(todo),
                      **(extra or {})})
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending = {pool.submit(job, spec, str(path.parent)): spec
                   for spec in todo}
        for i, future in enumerate(as_completed(pending), 1):
            row = future.result()
            rows.append(row)
            if i % every == 0:
                temporary = path.with_suffix(".json.tmp")
                temporary.write_text(json.dumps(rows))
                temporary.replace(path)
                print(f"  {i}/{len(todo)} {row[1]} {row[2]} seed={row[4]} "
                      f"regret={row[5]:.6f}", flush=True)
    path.write_text(json.dumps(rows))
    return rows


def stage_e1(seeds, noises=None, workers=6):
    noises = tuple(NOISES) if noises is None else tuple(noises)
    jobs = [("e1", label, algorithm, extra, bench, noise, s)
            for s in range(seeds) for bench in SUITE for noise in noises
            for label, algorithm, extra in CALIBRATED]
    # A subset must not overwrite the full row index, which is rebuilt from
    # the jobs passed in.
    stem = ("prod_e1.json" if set(noises) == set(NOISES)
            else "prod_e1_" + "_".join(noises) + ".json")
    run_jobs(jobs, OUT / stem, workers=workers)


def stage_e2(seeds, workers=6):
    jobs = []
    for bench in SUITE:
        for noise in NOISES:
            for label, (algorithm, extra) in UNCALIBRATED.items():
                jobs += [("e2_before", label, algorithm, extra, bench, noise, s)
                         for s in range(seeds)]
            for label, algorithm, extra in CALIBRATED:
                if label in UNCALIBRATED:
                    jobs += [("e2_after", label, algorithm, extra, bench,
                              noise, s) for s in range(seeds)]
    run_jobs(jobs, OUT / "prod_e2.json", workers=workers)


def matched_config(method, coefficient):
    if method == "LiP-UCB":
        return ("lip_ucb_tight_confidence",
                dict(confidence_rule="tuned",
                     confidence_coefficient=coefficient))
    if method == "GridUCB matched":
        return ("grid_ucb_cal",
                dict(confidence_coefficient_grid=coefficient))
    return ("hoo_cal", dict(confidence_coefficient_hoo=coefficient))


def stage_e3(seeds, workers=6):
    jobs = []
    for method in MATCHED:
        for c in COEFFICIENTS:
            algorithm, extra = matched_config(method, c)
            jobs += [("e3", f"{method}@{c}", algorithm, extra, TWO_D,
                      "gaussian", s) for s in range(seeds)]
    run_jobs(jobs, OUT / "prod_e3.json", workers=workers)


def stage_e4(seeds, tuning_seeds, workers=6):
    """C* is chosen on E3's first block, then evaluated on a disjoint one.

    E3's seeds start at 0 and E4's at 10,000, so the tuning and evaluation
    blocks cannot overlap.  E3 must be complete: a C* chosen on a partial
    sweep would not be the one reported."""
    rows = json.loads((OUT / "prod_e3.json").read_text())
    expected = len(MATCHED) * len(COEFFICIENTS) * tuning_seeds
    if len(rows) < expected:
        raise SystemExit(f"E3 has {len(rows)} of {expected} runs; run it first")
    table = {}
    for tag, label, bench, noise, seed, regret in rows:
        table.setdefault(label, {})[seed] = regret
    jobs, selection = [], {}
    for method in MATCHED:
        best, best_c = None, None
        for c in COEFFICIENTS:
            vals = table.get(f"{method}@{c}")
            if not vals:
                continue
            keep = [v for _, v in sorted(vals.items())][:tuning_seeds]
            med = statistics.median(keep)
            if best is None or med < best:
                best, best_c = med, c
        print(f"  C* {method} = {best_c} (median {best:.1f})", flush=True)
        selection[method] = {"coefficient": best_c, "tuning_median": best,
                             "tuning_seeds": tuning_seeds}
        algorithm, extra = matched_config(method, best_c)
        jobs += [("e4", f"{method}@{best_c}", algorithm, extra, TWO_D,
                  "gaussian", 10_000 + s) for s in range(seeds)]
    (OUT / "prod_e4_selection.json").write_text(json.dumps(selection, indent=1))
    run_jobs(jobs, OUT / "prod_e4.json", workers=workers,
             extra={"selection": selection})


def stage_e5(seeds, workers=6):
    """Grid-resolution sensitivity in two dimensions.

    The one-dimensional sweep is in the approximate-maximization experiment;
    this checks that the same insensitivity holds when the candidate set is a
    two-dimensional tensor grid, where halving the resolution removes three
    quarters of the points rather than half.
    """
    from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
    from lipucb.experiment.registry import make_benchmark
    b = make_benchmark(TWO_D)
    default = FaithfulLiPUCB.default_grid_points_per_axis(
        b.dimension, float(b.lipschitz_constant), NOISES["gaussian"], HORIZON)
    jobs = []
    for factor in (1.0, 0.5, 0.25):
        points = int(round((default - 1) * factor)) + 1
        jobs += [("e5", f"grid x{factor}", "lip_ucb_faithful",
                  dict(grid_points_per_axis=points,
                       require_grid_condition=False),
                  TWO_D, "gaussian", s) for s in range(seeds)]
        print(f"  grid x{factor}: {points} per axis "
              f"({points ** b.dimension:,} points)", flush=True)
    run_jobs(jobs, OUT / "prod_e5.json", workers=workers)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True,
                    choices=("e1", "e2", "e3", "e4", "e5"))
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--tuning-seeds", type=int, default=40)
    ap.add_argument("--noise", choices=tuple(NOISES), action="append",
                    help="Restrict E1 to the selected observation models.")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.noise and args.stage != "e1":
        ap.error("--noise currently applies to E1 only")
    if args.seeds < 1 or args.workers < 1:
        ap.error("--seeds and --workers must be positive")
    if args.stage == "e1":
        stage_e1(args.seeds, args.noise, args.workers)
    elif args.stage == "e2":
        stage_e2(args.seeds, args.workers)
    elif args.stage == "e3":
        stage_e3(args.seeds, args.workers)
    elif args.stage == "e4":
        stage_e4(args.seeds, args.tuning_seeds, args.workers)
    else:
        stage_e5(args.seeds, args.workers)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
