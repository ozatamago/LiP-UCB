"""Run the faithful Algorithm 2 implementation (lip_ucb_faithful) on the 2D
benchmarks under Gaussian noise, matching the paper's main experiment grid
(T = 10,000, sigma = 0.1, seeds 0..19, shared per-seed noise streams).

Existing result CSVs in the output directory are skipped, so the script is
resume-safe. Results are written next to the other paper runs under
results/raw/paper/faithful_algorithm2_t10000_seeds0_19_gaussian/.
"""

from __future__ import annotations

import argparse
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from lipucb.experiment.runner import SingleRunConfig, run_single

OUTPUT_DIR = "results/raw/paper/faithful_algorithm2_t10000_seeds0_19_gaussian"
BENCHMARKS = ("single_peak_2d", "multi_peak_2d")
HORIZON = 10_000
NOISE = "gaussian"
NOISE_SIGMA = 0.1
SEEDS = range(20)


def _config(benchmark: str, seed: int) -> SingleRunConfig:
    return SingleRunConfig(
        algorithm="lip_ucb_faithful",
        benchmark=benchmark,
        noise=NOISE,
        horizon=HORIZON,
        seed=seed,
        noise_sigma=NOISE_SIGMA,
        output_dir=OUTPUT_DIR,
    )


def _csv_path(benchmark: str, seed: int) -> Path:
    return Path(OUTPUT_DIR) / (
        f"lip_ucb_faithful_{benchmark}_{NOISE}_T{HORIZON}_seed{seed}.csv"
    )


def _run_one(benchmark: str, seed: int) -> tuple[str, int, float, float]:
    start = time.perf_counter()
    result = run_single(_config(benchmark, seed))
    elapsed = time.perf_counter() - start
    final = float(result["summary"]["final_cumulative_regret"])
    return benchmark, seed, final, elapsed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    jobs = [
        (bench, seed)
        for bench in BENCHMARKS
        for seed in SEEDS
        if not _csv_path(bench, seed).exists()
    ]
    skipped = len(BENCHMARKS) * len(SEEDS) - len(jobs)
    print(f"{len(jobs)} runs to do ({skipped} already present), workers={args.workers}", flush=True)

    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(_run_one, b, s): (b, s) for b, s in jobs}
        done = 0
        for fut in as_completed(futures):
            bench, seed, final, elapsed = fut.result()
            done += 1
            print(
                f"[{done}/{len(jobs)}] {bench} seed{seed}: "
                f"final_cum_regret={final:.1f} ({elapsed:.0f}s)",
                flush=True,
            )
    print("all done", flush=True)


if __name__ == "__main__":
    main()
