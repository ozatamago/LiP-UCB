from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm
from lipucb.algorithms.grid_ucb import GridUCB
from lipucb.algorithms.lip_ucb import SparseMultiscaleLiPUCB
from lipucb.algorithms.pyxab_baselines import (
    PyXABDOO,
    PyXABHCT,
    PyXABPCT,
    PyXABPOO,
    PyXABSOO,
    PyXABStoSOO,
)
from lipucb.algorithms.pyxab_hoo import PyXABHOO
from lipucb.algorithms.pyxab_zooming import PyXABZooming
from lipucb.algorithms.random_search import RandomSearch
from lipucb.benchmarks.base import Benchmark
from lipucb.benchmarks.functions_1d import Sine1D, Triangle1D
from lipucb.benchmarks.functions_2d import MultiPeak2D, SinglePeak2D
from lipucb.benchmarks.noise import (
    BernoulliNoise,
    BoundedZeroMeanNoise,
    GaussianNoise,
    NoNoise,
    RademacherNoise,
    UniformNoise,
)


BENCHMARKS = {
    "triangle_1d": Triangle1D,
    "sine_1d": Sine1D,
    "single_peak_2d": SinglePeak2D,
    "multi_peak_2d": MultiPeak2D,
}

NOISES = {
    "none": NoNoise,
    "no_noise": NoNoise,
    "noiseless": NoNoise,
    "gaussian": GaussianNoise,
    "rademacher": RademacherNoise,
    "uniform": UniformNoise,
    "bernoulli": BernoulliNoise,
    "bounded": BoundedZeroMeanNoise,
    "bounded_zero_mean": BoundedZeroMeanNoise,
}

ALGORITHMS = {
    "random": RandomSearch,
    "grid_ucb": GridUCB,
    "lip_ucb": SparseMultiscaleLiPUCB,
    "hoo": PyXABHOO,
    "zooming": PyXABZooming,
    "soo": PyXABSOO,
    "doo": PyXABDOO,
    "sto_soo": PyXABStoSOO,
    "stosoo": PyXABStoSOO,
    "hct": PyXABHCT,
    "pct": PyXABPCT,
    "poo": PyXABPOO,
}


def make_benchmark(name: str) -> Benchmark:
    try:
        return BENCHMARKS[name]()
    except KeyError as exc:
        raise ValueError(f"unknown benchmark: {name}") from exc


def make_noise(
    name: str,
    sigma: float = 0.1,
) -> (
    NoNoise
    | GaussianNoise
    | RademacherNoise
    | UniformNoise
    | BernoulliNoise
    | BoundedZeroMeanNoise
):
    if name in {"gaussian", "rademacher", "uniform", "bounded", "bounded_zero_mean"}:
        noise_cls = NOISES[name]
        return noise_cls(sigma=sigma)
    if name == "bernoulli":
        return BernoulliNoise()
    try:
        return NOISES[name]()
    except KeyError as exc:
        raise ValueError(f"unknown noise: {name}") from exc


def make_algorithm(
    name: str,
    benchmark: Benchmark,
    rng: np.random.Generator,
    params: Mapping[str, Any] | None = None,
) -> BanditAlgorithm:
    params = dict(params or {})
    if name == "random":
        return RandomSearch(bounds=benchmark.bounds, rng=rng)
    if name == "grid_ucb":
        return GridUCB(
            bounds=benchmark.bounds,
            rng=rng,
            grid_size=int(params.get("grid_size", 101)),
            exploration=float(params.get("exploration", 2.0)),
            random_initialization=bool(params.get("random_initialization", False)),
        )
    if name == "lip_ucb":
        max_depth = params.get("max_depth")
        return SparseMultiscaleLiPUCB(
            bounds=benchmark.bounds,
            rng=rng,
            lipschitz_constant=float(
                params.get("lipschitz_constant") or benchmark.lipschitz_constant
            ),
            sigma=float(params.get("sigma", params.get("noise_sigma", 0.1))),
            delta=float(params.get("delta", 0.05)),
            max_depth=None if max_depth is None else int(max_depth),
            split_threshold=float(params.get("split_threshold", 1.0)),
            min_samples_split=int(params.get("min_samples_split", 2)),
            lazy_tolerance=float(params.get("lazy_tolerance", 1.0e-10)),
            split_margin=float(params.get("split_margin", 1.0)),
            random_initialization=bool(params.get("random_initialization", False)),
        )
    if name == "hoo":
        return PyXABHOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            nu=float(params.get("nu", 1.0)),
            rho=float(params.get("rho", 0.5)),
        )
    if name == "zooming":
        return PyXABZooming(
            bounds=benchmark.bounds,
            rng=rng,
            nu=float(params.get("nu", 1.0)),
            rho=float(params.get("rho", 0.9)),
            random_initialization=bool(params.get("random_initialization", False)),
        )
    if name == "soo":
        return PyXABSOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            h_max=int(params.get("h_max", 100)),
        )
    if name == "doo":
        return PyXABDOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
        )
    if name in {"sto_soo", "stosoo"}:
        k = params.get("k")
        return PyXABStoSOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            k=None if k is None else int(k),
            h_max=int(params.get("h_max", 100)),
            delta=float(params["delta"]) if params.get("delta") is not None else None,
        )
    if name == "hct":
        return PyXABHCT(
            bounds=benchmark.bounds,
            rng=rng,
            nu=float(params.get("nu", 1.0)),
            rho=float(params.get("rho", 0.5)),
            c=float(params.get("hct_c", 0.1)),
            delta=float(params.get("delta", 0.01)),
        )
    if name == "pct":
        return PyXABPCT(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            numax=float(params.get("numax", 1.0)),
            rhomax=float(params.get("rhomax", 0.9)),
        )
    if name == "poo":
        return PyXABPOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            numax=float(params.get("numax", 1.0)),
            rhomax=float(params.get("rhomax", 0.9)),
        )
    raise ValueError(f"unknown algorithm: {name}")
