"""Verify that the committed source tree reproduces previously saved runs.

Runs recorded before the provenance fix carry a commit id that does not tell
whether the executed tree was clean. Rather than re-running all of them, this
script re-executes a sample with the CURRENT tree, reconstructing each run's
configuration from its own manifest, and compares the full cumulative-regret
series point by point.

A run reproduces iff every one of the T recorded values matches exactly.

Usage:
    python scripts/verify_reproduction.py --seeds 0 --workers 2
    python scripts/verify_reproduction.py --dirs e4_calibrated --seeds 0 1
"""

from __future__ import annotations

import argparse
import json
import shutil
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import fields
from pathlib import Path

import numpy as np
import pandas as pd

from lipucb.experiment.runner import SingleRunConfig, _output_path, run_single

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results/raw/paper"
SCRATCH = ROOT / "results/raw/_reproduction_check"

# One representative benchmark per algorithm family keeps the check cheap; the
# 2D LiP-UCB runs are excluded here because the provenance re-run re-executes
# them in full anyway.
DEFAULT_DIRS = ("e1_faithful", "e4_calibrated", "e6_hard_bernoulli")


def _config_from_manifest(manifest_path: Path, out_dir: str) -> SingleRunConfig:
    cfg = json.loads(manifest_path.read_text())["config"]
    valid = {f.name for f in fields(SingleRunConfig)}
    kwargs = {k: v for k, v in cfg.items() if k in valid}
    kwargs["output_dir"] = out_dir
    return SingleRunConfig(**kwargs)


def _series(path: Path) -> np.ndarray:
    return pd.read_csv(path, usecols=["cumulative_regret"])["cumulative_regret"].to_numpy()


def _check(args: tuple[str, str]) -> tuple[str, bool, str]:
    src_str, out_dir = args
    src = Path(src_str)
    config = _config_from_manifest(src.with_suffix(".manifest.json"), out_dir)
    run_single(config)
    new = _output_path(config)
    old_series, new_series = _series(src), _series(new)
    if old_series.shape != new_series.shape:
        return src.name, False, f"length {old_series.shape} vs {new_series.shape}"
    if np.array_equal(old_series, new_series):
        return src.name, True, f"exact over {len(old_series)} rounds"
    diff = np.abs(old_series - new_series)
    first = int(np.flatnonzero(diff > 0)[0]) + 1
    return src.name, False, f"first mismatch at t={first}, max|diff|={diff.max():.3e}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dirs", nargs="+", default=list(DEFAULT_DIRS))
    parser.add_argument("--seeds", nargs="+", type=int, default=[0])
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument(
        "--benchmarks",
        nargs="+",
        default=["triangle_1d", "single_peak_2d_mid"],
        help="benchmarks to sample (1D and the hard-Bernoulli instance are cheap)",
    )
    parser.add_argument("--keep", action="store_true", help="keep the scratch outputs")
    args = parser.parse_args()

    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)

    # One run per (algorithm identity, benchmark, seed) present in the sampled dirs.
    targets: dict[tuple[str, str, int], Path] = {}
    for name in args.dirs:
        d = RAW / name
        for csv in sorted(d.glob("*.csv")):
            if not csv.with_suffix(".manifest.json").exists():
                continue
            cfg = json.loads(csv.with_suffix(".manifest.json").read_text())["config"]
            if cfg["benchmark"] not in args.benchmarks or cfg["seed"] not in args.seeds:
                continue
            key = (csv.name.rsplit("_seed", 1)[0], cfg["benchmark"], cfg["seed"])
            targets.setdefault(key, csv)

    jobs = [(str(p), str(SCRATCH)) for p in targets.values()]
    print(f"{len(jobs)} sampled runs to re-execute (workers={args.workers})", flush=True)

    ok, bad = 0, []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(_check, j) for j in jobs]
        for i, fut in enumerate(as_completed(futures), 1):
            name, passed, note = fut.result()
            ok += passed
            if not passed:
                bad.append((name, note))
            print(f"[{i}/{len(jobs)}] {'OK  ' if passed else 'FAIL'} {name}: {note}",
                  flush=True)

    print(f"\nreproduced exactly: {ok}/{len(jobs)}")
    for name, note in bad:
        print(f"  MISMATCH {name}: {note}")
    if not args.keep:
        shutil.rmtree(SCRATCH, ignore_errors=True)


if __name__ == "__main__":
    main()
