"""Short trial runs comparing each baseline before and after 4.1 calibration.

These are NOT the paper's results. The horizon and seed count are small; the
purpose is to confirm, before committing to ~4,800 production runs, that

  * each calibration actually changes the trajectory (no silent no-ops),
  * the direction of change matches what the implicit-sigma analysis predicts
    (HCT/POO/PCT explore too little and should improve; GridUCB/HOO/Zooming
    explore too much), and
  * nothing blows up -- in particular that Zooming's deeper tree stays
    tractable in time and memory.

Usage:
    lipucb/bin/python scripts/trial_calibration.py --horizon 2000 --seeds 3
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import csv  # noqa: E402

from lipucb.experiment.runner import SingleRunConfig, run_single  # noqa: E402

# (label, algorithm, extra config) pairs; each tuple is (before, after).
PAIRS = [
    ("HCT",     "hct_geocal",     "hct_cal",     {}),
    ("POO",     "poo_geocal",     "poo_cal",     {}),
    ("PCT",     "pct_geocal",     "pct_cal",     {}),
    ("HOO",     "hoo_geocal",     "hoo_cal",     {}),
    ("StoSOO",  "sto_soo",        "sto_soo_cal", {"partition": "deterministic"}),
    ("Zooming", "zooming_geocal", "zooming_cal", {}),
]

# GridUCB gets the 5a/5b split: width only, then width + grid.
GRID_VARIANTS = [
    ("GridUCB before",     "grid_ucb_rm",  {}),
    ("GridUCB width only", "grid_ucb_cal", {"grid_rule": "legacy"}),
    ("GridUCB width+grid", "grid_ucb_cal", {"grid_rule": "calibrated"}),
]

# Bernoulli is where the HCT family is most badly miscalibrated (implicit
# sigma 0.071 against a true 0.50), so it is the sharpest test of direction.
SETTINGS = [
    ("triangle_1d", "gaussian", 0.10),
    ("triangle_1d", "bernoulli", 0.50),
]


def run(algorithm, benchmark, noise, sigma, horizon, seed, outdir, extra):
    cfg = SingleRunConfig(
        algorithm=algorithm, benchmark=benchmark, noise=noise, horizon=horizon,
        seed=seed, noise_sigma=0.1 if noise != "gaussian" else sigma,
        algo_sigma=sigma, delta=0.05, output_dir=outdir,
        **extra,
    )
    start = time.perf_counter()
    run_single(cfg)
    elapsed = time.perf_counter() - start
    tag = ""
    if cfg.algo_sigma is not None:
        tag += f"_asig{str(cfg.algo_sigma).replace('.', 'p')}"
    if cfg.partition is not None:
        tag += f"_{cfg.partition[:4]}part"
    stem = f"{algorithm}_{benchmark}_{noise}{tag}_T{horizon}_seed{seed}"
    rows = list(csv.DictReader((Path(outdir) / f"{stem}.csv").open()))
    manifest = json.loads((Path(outdir) / f"{stem}.manifest.json").read_text())
    return float(rows[-1]["cumulative_regret"]), elapsed, manifest


def summarize(label, algorithm, benchmark, noise, sigma, horizon, seeds, outdir, extra):
    regrets, times = [], []
    manifest = None
    for seed in range(seeds):
        r, t, manifest = run(
            algorithm, benchmark, noise, sigma, horizon, seed, outdir, extra
        )
        regrets.append(r)
        times.append(t)
    return {
        "label": label,
        "algorithm": algorithm,
        "regret_mean": statistics.mean(regrets),
        "regret_sd": statistics.stdev(regrets) if len(regrets) > 1 else 0.0,
        "time_mean": statistics.mean(times),
        "manifest": manifest,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--horizon", type=int, default=2000)
    ap.add_argument("--seeds", type=int, default=3)
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        for benchmark, noise, sigma in SETTINGS:
            print(f"\n{'='*78}\n{benchmark} / {noise} (sigma={sigma}), "
                  f"T={args.horizon}, {args.seeds} seeds\n{'='*78}")
            print(f"{'method':10s} {'before':>20s} {'after':>20s} {'change':>12s}  time b/a")
            for label, before, after, extra in PAIRS:
                b = summarize(label, before, benchmark, noise, sigma,
                              args.horizon, args.seeds, tmp, extra)
                a = summarize(label, after, benchmark, noise, sigma,
                              args.horizon, args.seeds, tmp, {})
                delta = (a["regret_mean"] - b["regret_mean"]) / b["regret_mean"] * 100
                arrow = "better" if delta < 0 else "worse"
                print(f"{label:10s} {b['regret_mean']:11.1f}+-{b['regret_sd']:<7.1f}"
                      f" {a['regret_mean']:11.1f}+-{a['regret_sd']:<7.1f}"
                      f" {delta:+8.1f}% {arrow:6s}"
                      f"  {b['time_mean']:.1f}s/{a['time_mean']:.1f}s")

            print()
            base = None
            for label, algo, extra in GRID_VARIANTS:
                r = summarize(label, algo, benchmark, noise, sigma,
                              args.horizon, args.seeds, tmp, extra)
                k = r["manifest"]["algorithm"]["resolved"].get("grid_size")
                if base is None:
                    base = r["regret_mean"]
                    delta_s = ""
                else:
                    delta_s = f"{(r['regret_mean']-base)/base*100:+8.1f}%"
                print(f"{label:22s} K={k:<5} regret={r['regret_mean']:9.1f}"
                      f"+-{r['regret_sd']:<7.1f} {delta_s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
