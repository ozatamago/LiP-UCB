"""Driver for the provenance re-run (E8).

The paper's figures currently draw some curves from runs that predate the
manifest mechanism, so their sigma, delta, L, global NumPy seed, software
versions and source commit are not recorded anywhere. This driver re-runs
exactly those figure slots with the current source tree and the fixed
provenance recorder, so every curve in every main-text and appendix figure
has a runtime manifest.

Targets (1,040 runs), determined by mirroring plot_corrected_results.py's slot
resolution rather than by estimate (see scratchpad/enumerate_rerun.py):

    random            4 benchmarks x 5 noise models x 20 seeds  = 400
    lip_ucb_faithful  2D Gaussian: 2 benchmarks x 20 seeds      =  40
    soo/doo/sto_soo   1D: 3 x 2 benchmarks x 5 noise x 20 seeds = 600

The 1D SOO/DOO/StoSOO runs use partition="deterministic", matching what the
2D runs in e4_calibrated already do and what the manuscript claims for every
benchmark; their identity therefore carries the [detepart] tag, so
plot_corrected_results.slot_identity must tag these three methods for 1D as
well (it previously tagged only 2D and fell back to the legacy 1D runs).

Resume-safe: existing output CSVs are skipped.

Usage:
    python scripts/run_provenance_rerun.py --workers 6
    python scripts/run_provenance_rerun.py --only random --seeds 2   # smoke test
"""

from __future__ import annotations

import argparse
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from lipucb.experiment.runner import SingleRunConfig, _output_path

# Reuse the corrected-suite driver's conventions verbatim (horizon, noise
# scale, benchmark groups, config builder, worker body) so a re-run differs
# from the original only in provenance, never in settings.
from run_corrected_experiments import (
    BENCH_1D,
    BENCH_2D,
    BENCH_ALL,
    DETPART_RERUN,
    NOISES,
    _cfg,
    _run_one,
)

OUT = "results/raw/paper/e8_provenance"


def jobs_random(seeds: range) -> list[SingleRunConfig]:
    """Random Search: every benchmark and noise model (400 runs).

    Random Search consumes no sigma, so no algo_sigma tag is passed; the
    identity stays plain `random` and matches the figure slot.
    """
    return [
        _cfg("random", bench, noise, seed, OUT)
        for seed in seeds
        for noise in NOISES
        for bench in BENCH_ALL
    ]


def jobs_lip_2d_gaussian(seeds: range) -> list[SingleRunConfig]:
    """Faithful LiP-UCB, 2D Gaussian (40 runs).

    ALGO_SIGMA has no Gaussian entry, so algo_sigma stays None and the
    algorithm receives noise_sigma = 0.1; the identity stays
    `lip_ucb_faithful`, matching FAITHFUL["gaussian"].
    """
    return [
        _cfg("lip_ucb_faithful", bench, "gaussian", seed, OUT)
        for seed in seeds
        for bench in BENCH_2D
    ]


def jobs_detpart_1d(seeds: range) -> list[SingleRunConfig]:
    """SOO / DOO / StoSOO on the 1D benchmarks (600 runs).

    These are the last figure slots served by pre-manifest runs, which also
    predate global-RNG seeding. Re-running them with partition="deterministic"
    both records provenance and makes the partition uniform across dimensions.
    """
    return [
        _cfg(algo, bench, noise, seed, OUT, partition="deterministic")
        for seed in seeds
        for noise in NOISES
        for algo in DETPART_RERUN
        for bench in BENCH_1D
    ]


GROUPS = {
    "random": jobs_random,
    "lip2d": jobs_lip_2d_gaussian,
    "detpart1d": jobs_detpart_1d,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument(
        "--only",
        nargs="+",
        choices=sorted(GROUPS),
        default=sorted(GROUPS),
        help="run only these job groups (default: all three)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the job counts and exit without running anything",
    )
    args = parser.parse_args()

    jobs: list[SingleRunConfig] = []
    for name in args.only:
        group = GROUPS[name](range(args.seeds))
        print(f"{name}: {len(group)} jobs")
        jobs.extend(group)

    todo = [c for c in jobs if not _output_path(c).exists()]
    print(
        f"total {len(jobs)} jobs; {len(todo)} to run, "
        f"{len(jobs) - len(todo)} already present; workers={args.workers}",
        flush=True,
    )
    if args.dry_run:
        for c in todo[:5]:
            print("  e.g.", _output_path(c).name)
        return

    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(_run_one, c): c for c in todo}
        for done, fut in enumerate(as_completed(futures), 1):
            algo, bench, noise, seed, final, elapsed = fut.result()
            print(
                f"[{done}/{len(todo)}] {algo}/{bench}/{noise}/seed{seed}: "
                f"regret={final:.1f} ({elapsed:.0f}s) "
                f"[{(time.perf_counter() - started) / 60:.1f} min elapsed]",
                flush=True,
            )
    print("all done", flush=True)


if __name__ == "__main__":
    main()
