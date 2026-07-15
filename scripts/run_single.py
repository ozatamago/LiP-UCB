from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from lipucb.runner import SingleRunConfig, run_single  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run one Lipschitz bandit experiment.")
    parser.add_argument(
        "--algorithm",
        choices=[
            "random",
            "grid_ucb",
            "lip_ucb",
            "hoo",
            "zooming",
            "soo",
            "doo",
            "sto_soo",
            "stosoo",
            "hct",
            "pct",
            "poo",
        ],
        required=True,
    )
    parser.add_argument(
        "--benchmark",
        choices=["triangle_1d", "sine_1d", "single_peak_2d", "multi_peak_2d"],
        required=True,
    )
    parser.add_argument(
        "--noise",
        choices=[
            "none",
            "gaussian",
            "rademacher",
            "uniform",
            "bernoulli",
            "bounded",
            "bounded_zero_mean",
        ],
        required=True,
    )
    parser.add_argument("--horizon", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--noise-sigma", type=float, default=0.1)
    parser.add_argument("--grid-size", type=int, default=101)
    parser.add_argument("--exploration", type=float, default=2.0)
    parser.add_argument("--nu", type=float, default=1.0)
    parser.add_argument("--rho", type=float, default=None)
    parser.add_argument("--lipschitz-constant", type=float, default=None)
    parser.add_argument("--delta", type=float, default=0.05)
    parser.add_argument("--max-depth", type=int, default=None)
    parser.add_argument("--split-threshold", type=float, default=1.0)
    parser.add_argument("--min-samples-split", type=int, default=2)
    parser.add_argument("--lazy-tolerance", type=float, default=1.0e-10)
    parser.add_argument("--split-margin", type=float, default=1.0)
    parser.add_argument("--random-initialization", action="store_true")
    parser.add_argument("--h-max", type=int, default=100)
    parser.add_argument("--k", type=int, default=None)
    parser.add_argument("--hct-c", type=float, default=0.1)
    parser.add_argument("--numax", type=float, default=1.0)
    parser.add_argument("--rhomax", type=float, default=0.9)
    parser.add_argument("--output-dir", default="results/raw")
    parser.add_argument("--no-save", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = SingleRunConfig(
        algorithm=args.algorithm,
        benchmark=args.benchmark,
        noise=args.noise,
        horizon=args.horizon,
        seed=args.seed,
        noise_sigma=args.noise_sigma,
        grid_size=args.grid_size,
        exploration=args.exploration,
        nu=args.nu,
        rho=args.rho,
        lipschitz_constant=args.lipschitz_constant,
        delta=args.delta,
        max_depth=args.max_depth,
        split_threshold=args.split_threshold,
        min_samples_split=args.min_samples_split,
        lazy_tolerance=args.lazy_tolerance,
        split_margin=args.split_margin,
        random_initialization=args.random_initialization,
        h_max=args.h_max,
        k=args.k,
        hct_c=args.hct_c,
        numax=args.numax,
        rhomax=args.rhomax,
        output_dir=None if args.no_save else args.output_dir,
    )
    result = run_single(config)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
