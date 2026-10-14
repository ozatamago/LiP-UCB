from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from lipucb.runner import SingleRunConfig, run_single  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a Lipschitz bandit experiment sweep.")
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-runs", type=int, default=None)
    return parser.parse_args()


def load_config(path: str) -> dict[str, Any]:
    with Path(path).open() as f:
        return yaml.safe_load(f) or {}


def expand_seeds(value: int | list[int]) -> list[int]:
    if isinstance(value, int):
        return list(range(value))
    return [int(seed) for seed in value]


def as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "y", "on"}
    return bool(value)


def build_run_configs(config: dict[str, Any]) -> list[SingleRunConfig]:
    seeds = expand_seeds(config.get("seeds", 1))
    algorithms = config.get("algorithms", ["random"])
    benchmarks = config.get("benchmarks", ["triangle_1d"])
    noises = config.get("noises", ["none"])

    run_configs = []
    for algorithm, benchmark, noise, seed in itertools.product(
        algorithms,
        benchmarks,
        noises,
        seeds,
    ):
        run_configs.append(
            SingleRunConfig(
                algorithm=algorithm,
                benchmark=benchmark,
                noise=noise,
                horizon=int(config.get("horizon", 100)),
                seed=int(seed),
                noise_sigma=float(config.get("noise_sigma", 0.1)),
                grid_size=int(config.get("grid_size", 101)),
                exploration=float(config.get("exploration", 2.0)),
                nu=float(config.get("nu", 1.0)),
                rho=config.get("rho"),
                lipschitz_constant=config.get("lipschitz_constant"),
                delta=float(config.get("delta", 0.05)),
                max_depth=config.get("max_depth"),
                split_threshold=float(config.get("split_threshold", 1.0)),
                min_samples_split=int(config.get("min_samples_split", 2)),
                lazy_tolerance=float(config.get("lazy_tolerance", 1.0e-10)),
                split_margin=float(config.get("split_margin", 1.0)),
                random_initialization=as_bool(config.get("random_initialization", False)),
                h_max=int(config.get("h_max", 100)),
                k=None if config.get("k") is None else int(config["k"]),
                hct_c=float(config.get("hct_c", 0.1)),
                numax=float(config.get("numax", 1.0)),
                rhomax=float(config.get("rhomax", 0.9)),
                algo_sigma=(
                    None
                    if config.get("algo_sigma") is None
                    else float(config["algo_sigma"])
                ),
                partition=config.get("partition"),
                seed_global_rng=as_bool(config.get("seed_global_rng", True)),
                gg_repeats=(
                    None if config.get("gg_repeats") is None else int(config["gg_repeats"])
                ),
                grid_rule=str(config.get("grid_rule", "calibrated")),
                output_dir=config.get("output_dir", "results/raw"),
            )
        )
    return run_configs


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    run_configs = build_run_configs(config)
    if args.max_runs is not None:
        run_configs = run_configs[: args.max_runs]

    print(f"planned_runs={len(run_configs)}")
    for run_config in run_configs:
        if args.dry_run:
            print(json.dumps(run_config.__dict__, sort_keys=True))
            continue
        result = run_single(run_config)
        print(json.dumps(result["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
