from __future__ import annotations

import csv
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from lipucb.experiment.metrics import (
    best_found_value,
    cumulative_regret,
    instantaneous_regret,
    simple_regret,
)
from lipucb.experiment.registry import make_algorithm, make_benchmark, make_noise


@dataclass(frozen=True)
class SingleRunConfig:
    algorithm: str
    benchmark: str
    noise: str
    horizon: int
    seed: int
    noise_sigma: float = 0.1
    grid_size: int = 101
    exploration: float = 2.0
    nu: float = 1.0
    rho: float | None = None
    lipschitz_constant: float | None = None
    delta: float = 0.05
    max_depth: int | None = None
    split_threshold: float = 1.0
    min_samples_split: int = 2
    lazy_tolerance: float = 1.0e-10
    split_margin: float = 1.0
    random_initialization: bool = False
    h_max: int = 100
    k: int | None = None
    hct_c: float = 0.1
    numax: float = 1.0
    rhomax: float = 0.9
    output_dir: str | None = "results/raw"


def _output_path(config: SingleRunConfig) -> Path | None:
    if config.output_dir is None:
        return None
    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = (
        f"{config.algorithm}_{config.benchmark}_{config.noise}_"
        f"T{config.horizon}_seed{config.seed}.csv"
    )
    return output_dir / filename


def _write_history_csv(path: Path, history: list[dict[str, Any]]) -> None:
    fieldnames = [
        "t",
        "x",
        "reward",
        "true_reward",
        "cumulative_regret",
        "simple_regret",
        "best_value",
        "runtime_sec",
    ]
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in history:
            writer.writerow(
                {
                    "t": row["t"],
                    "x": json.dumps(row["x"]),
                    "reward": row["reward"],
                    "true_reward": row["true_reward"],
                    "cumulative_regret": row["cumulative_regret"],
                    "simple_regret": row["simple_regret"],
                    "best_value": row["best_value"],
                    "runtime_sec": row["runtime_sec"],
                }
            )


def run_single(config: SingleRunConfig) -> dict[str, Any]:
    if config.horizon <= 0:
        raise ValueError("horizon must be positive")

    algorithm_seed, noise_seed = np.random.SeedSequence(config.seed).spawn(2)
    algorithm_rng = np.random.default_rng(algorithm_seed)
    noise_rng = np.random.default_rng(noise_seed)
    benchmark = make_benchmark(config.benchmark)
    noise = make_noise(config.noise, sigma=config.noise_sigma)
    algorithm = make_algorithm(
        config.algorithm,
        benchmark,
        algorithm_rng,
        params={
            "exploration": config.exploration,
            "grid_size": config.grid_size,
            "horizon": config.horizon,
            "lipschitz_constant": config.lipschitz_constant,
            "noise_sigma": config.noise_sigma,
            "sigma": config.noise_sigma,
            "nu": config.nu,
            "rho": config.rho
            if config.rho is not None
            else (0.9 if config.algorithm == "zooming" else 0.5),
            "delta": config.delta,
            "max_depth": config.max_depth,
            "split_threshold": config.split_threshold,
            "min_samples_split": config.min_samples_split,
            "lazy_tolerance": config.lazy_tolerance,
            "split_margin": config.split_margin,
            "random_initialization": config.random_initialization,
            "h_max": config.h_max,
            "k": config.k,
            "hct_c": config.hct_c,
            "numax": config.numax,
            "rhomax": config.rhomax,
        },
    )

    points: list[list[float]] = []
    true_values: list[float] = []
    observed_rewards: list[float] = []
    regrets: list[float] = []
    runtime_sec: list[float] = []

    start = time.perf_counter()
    for t in range(1, config.horizon + 1):
        x = algorithm.pull(t)
        true_value = benchmark.evaluate(x)
        observed_reward = noise.observe(true_value, noise_rng)
        algorithm.receive_reward(t, observed_reward)

        points.append(x.tolist())
        true_values.append(true_value)
        observed_rewards.append(float(observed_reward))
        regrets.append(instantaneous_regret(benchmark.optimum_value, true_value))
        runtime_sec.append(time.perf_counter() - start)

    cumulative = cumulative_regret(regrets)
    simple = simple_regret(benchmark.optimum_value, true_values)
    best_values = best_found_value(true_values)
    best_index = int(np.argmax(np.asarray(true_values, dtype=float)))
    history_rows = [
        {
            "t": t,
            "x": points[t - 1],
            "reward": observed_rewards[t - 1],
            "true_reward": true_values[t - 1],
            "cumulative_regret": float(cumulative[t - 1]),
            "simple_regret": float(simple[t - 1]),
            "best_value": float(best_values[t - 1]),
            "runtime_sec": runtime_sec[t - 1],
        }
        for t in range(1, config.horizon + 1)
    ]
    output_path = _output_path(config)
    if output_path is not None:
        _write_history_csv(output_path, history_rows)

    return {
        "config": {
            "algorithm": config.algorithm,
            "benchmark": config.benchmark,
            "noise": config.noise,
            "horizon": config.horizon,
            "seed": config.seed,
            "noise_sigma": config.noise_sigma,
            "grid_size": config.grid_size,
            "exploration": config.exploration,
            "nu": config.nu,
            "rho": config.rho,
            "lipschitz_constant": config.lipschitz_constant,
            "delta": config.delta,
            "max_depth": config.max_depth,
            "split_threshold": config.split_threshold,
            "min_samples_split": config.min_samples_split,
            "lazy_tolerance": config.lazy_tolerance,
            "split_margin": config.split_margin,
            "random_initialization": config.random_initialization,
            "h_max": config.h_max,
            "k": config.k,
            "hct_c": config.hct_c,
            "numax": config.numax,
            "rhomax": config.rhomax,
            "output_dir": config.output_dir,
        },
        "benchmark": {
            "name": benchmark.name,
            "dimension": benchmark.dimension,
            "bounds": benchmark.bounds,
            "lipschitz_constant": benchmark.lipschitz_constant,
            "optimum": benchmark.optimum.tolist(),
            "optimum_value": benchmark.optimum_value,
        },
        "summary": {
            "best_x": points[best_index],
            "best_true_value": true_values[best_index],
            "final_simple_regret": float(simple[-1]),
            "final_cumulative_regret": float(cumulative[-1]),
            "output_path": str(output_path) if output_path is not None else None,
        },
        "history": {
            "x": points,
            "reward": observed_rewards,
            "true_reward": true_values,
            "instantaneous_regret": regrets,
            "cumulative_regret": cumulative.tolist(),
            "simple_regret": simple.tolist(),
            "best_value": best_values.tolist(),
            "runtime_sec": runtime_sec,
        },
    }
