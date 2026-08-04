"""Driver for the corrected experiment suite (E1 / E4 / E5 / E6).

Resume-safe: existing output CSVs are skipped, so running first with
--seeds 5 and later with --seeds 20 executes only the missing seeds.

Usage:
    python scripts/run_corrected_experiments.py e5 --seeds 5 --workers 6
    python scripts/run_corrected_experiments.py e1 e4 e6 --seeds 5
"""

from __future__ import annotations

import argparse
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from lipucb.experiment.runner import SingleRunConfig, run_single, _output_path

HORIZON = 10_000
NOISE_SIGMA = 0.1
BENCH_1D = ("triangle_1d", "sine_1d")
BENCH_2D = ("single_peak_2d", "multi_peak_2d")
BENCH_ALL = BENCH_1D + BENCH_2D
NOISES = ("gaussian", "rademacher", "uniform", "bernoulli", "bounded_zero_mean")
# Theorem-calibrated algorithm sigmas per observation model (None -> 0.1).
ALGO_SIGMA = {"bernoulli": 0.5, "bounded_zero_mean": 0.15}

GEOCAL = ("hoo_geocal", "hct_geocal", "zooming_geocal", "poo_geocal", "pct_geocal")
DETPART_RERUN = ("soo", "doo", "sto_soo")


def _cfg(algorithm: str, benchmark: str, noise: str, seed: int, out: str, **kw):
    return SingleRunConfig(
        algorithm=algorithm,
        benchmark=benchmark,
        noise=noise,
        horizon=HORIZON,
        seed=seed,
        noise_sigma=NOISE_SIGMA,
        output_dir=out,
        **kw,
    )


def jobs_e1(seeds: range) -> list[SingleRunConfig]:
    out = "results/raw/paper/e1_faithful"
    jobs = []
    for seed in seeds:
        # Gaussian 1D (2D Gaussian is reused from the verified earlier sweep)
        for bench in BENCH_1D:
            jobs.append(_cfg("lip_ucb_faithful", bench, "gaussian", seed, out))
        for noise in ("rademacher", "uniform", "bernoulli", "bounded_zero_mean"):
            for bench in BENCH_ALL:
                jobs.append(
                    _cfg(
                        "lip_ucb_faithful",
                        bench,
                        noise,
                        seed,
                        out,
                        algo_sigma=ALGO_SIGMA.get(noise),
                    )
                )
    return jobs


def jobs_e4(seeds: range) -> list[SingleRunConfig]:
    out = "results/raw/paper/e4_calibrated"
    jobs = []
    for seed in seeds:
        for noise in NOISES:
            for algo in GEOCAL:
                for bench in BENCH_ALL:
                    jobs.append(_cfg(algo, bench, noise, seed, out))
            for bench in BENCH_ALL:
                jobs.append(_cfg("grid_ucb_rm", bench, noise, seed, out))
            for algo in DETPART_RERUN:
                for bench in BENCH_2D:
                    jobs.append(
                        _cfg(algo, bench, noise, seed, out, partition="deterministic")
                    )
    return jobs


def jobs_e5(seeds: range) -> list[SingleRunConfig]:
    out = "results/raw/paper/e5_gg"
    jobs = []
    for seed in seeds:
        for noise in NOISES:
            for bench in BENCH_1D:
                # Faithful GG (Algorithm 1 + Theorem 7 plug-in averaging);
                # consumes no sigma, K = ceil(T^(2/3)).
                jobs.append(_cfg("gg_ps_plugin", bench, noise, seed, out))
                # UCB-strengthened variant (kept as a secondary baseline).
                jobs.append(
                    _cfg(
                        "gg_ps_ucb",
                        bench,
                        noise,
                        seed,
                        out,
                        algo_sigma=ALGO_SIGMA.get(noise),
                    )
                )
    return jobs


def jobs_e6(seeds: range) -> list[SingleRunConfig]:
    out = "results/raw/paper/e6_hard_bernoulli"
    bench = "single_peak_2d_mid"
    jobs = []
    for seed in seeds:
        jobs.append(_cfg("lip_ucb_faithful", bench, "bernoulli", seed, out, algo_sigma=0.5))
        for algo in GEOCAL:
            jobs.append(_cfg(algo, bench, "bernoulli", seed, out))
        jobs.append(_cfg("grid_ucb_rm", bench, "bernoulli", seed, out))
        for algo in DETPART_RERUN:
            jobs.append(
                _cfg(algo, bench, "bernoulli", seed, out, partition="deterministic")
            )
        jobs.append(_cfg("random", bench, "bernoulli", seed, out))
    return jobs


EXPERIMENTS = {"e1": jobs_e1, "e4": jobs_e4, "e5": jobs_e5, "e6": jobs_e6}


def _run_one(config: SingleRunConfig):
    start = time.perf_counter()
    result = run_single(config)
    return (
        config.algorithm,
        config.benchmark,
        config.noise,
        config.seed,
        float(result["summary"]["final_cumulative_regret"]),
        time.perf_counter() - start,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiments", nargs="+", choices=sorted(EXPERIMENTS))
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    jobs: list[SingleRunConfig] = []
    for name in args.experiments:
        jobs.extend(EXPERIMENTS[name](range(args.seeds)))
    todo = [c for c in jobs if not _output_path(c).exists()]
    print(
        f"{len(todo)} runs to do ({len(jobs) - len(todo)} already present), "
        f"workers={args.workers}",
        flush=True,
    )
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(_run_one, c): c for c in todo}
        for done, fut in enumerate(as_completed(futures), 1):
            algo, bench, noise, seed, final, elapsed = fut.result()
            print(
                f"[{done}/{len(todo)}] {algo}/{bench}/{noise}/seed{seed}: "
                f"regret={final:.1f} ({elapsed:.0f}s)",
                flush=True,
            )
    print("all done", flush=True)


if __name__ == "__main__":
    main()
