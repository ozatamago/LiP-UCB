from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm
from lipucb.algorithms.grid_ucb import GridUCB
from lipucb.algorithms.lip_ucb import SparseMultiscaleLiPUCB
from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.algorithms.deterministic_partition import DeterministicBinaryPartition
from lipucb.algorithms.gg_ps_ucb import GGRepeatedSamplingPSUCB
from lipucb.algorithms.gg_ps_plugin import GGPluginPS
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
from lipucb.benchmarks.functions_1d import Sine1D, Triangle1D, TwoPeak1D
from lipucb.benchmarks.functions_2d import MultiPeak2D, SinglePeak2D, SinglePeak2DMid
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
    "single_peak_2d_mid": SinglePeak2DMid,
    "two_peak_1d": TwoPeak1D,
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
    "lip_ucb_faithful": FaithfulLiPUCB,
    "hoo": PyXABHOO,
    "zooming": PyXABZooming,
    "soo": PyXABSOO,
    "doo": PyXABDOO,
    "sto_soo": PyXABStoSOO,
    "stosoo": PyXABStoSOO,
    "hct": PyXABHCT,
    "pct": PyXABPCT,
    "poo": PyXABPOO,
    # Geometry-calibrated variants: smoothness parameters (nu, rho) derived
    # from the benchmark's true Lipschitz constant, run on the deterministic
    # longest-side partition. Confidence terms remain at library defaults.
    "hoo_geocal": PyXABHOO,
    "zooming_geocal": PyXABZooming,
    "hct_geocal": PyXABHCT,
    "poo_geocal": PyXABPOO,
    "pct_geocal": PyXABPCT,
    # Rate-matched (log-factors-ignored) discretization for GridUCB.
    "grid_ucb_rm": GridUCB,
    # Repeated-sampling PS-UCB (pointwise averaging, no propagation);
    # NOTE: UCB-strengthened variant, NOT the original GG algorithm.
    "gg_ps_ucb": GGRepeatedSamplingPSUCB,
    # Faithful Gokcesu-Gokcesu Algorithm 1 + Lemma 1 + Theorem 7 averaging.
    "gg_ps_plugin": GGPluginPS,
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


def _geocal_smoothness(benchmark: Benchmark) -> tuple[float, float]:
    """Valid HOO-style smoothness parameters for an L-Lipschitz objective on
    the deterministic longest-side binary partition of [0, 1]^d.

    diam(depth h) <= 2 sqrt(d) 2^(-h/d), so L * diam(h) <= nu * rho^h with
    nu = 2 sqrt(d) L and rho = 2^(-1/d); for d = 1 the tree gives
    diam(h) = 2^(-h) exactly, so nu = L and rho = 1/2 suffice.
    """
    d = benchmark.dimension
    L = float(benchmark.lipschitz_constant)
    if d == 1:
        return L, 0.5
    return 2.0 * math.sqrt(d) * L, 2.0 ** (-1.0 / d)


def _rate_matched_grid_size(benchmark: Benchmark, horizon: int) -> int:
    """Per-axis grid size for GridUCB from the rate-matched (log-factors
    ignored) arm count K = (L^d T^(d/2))^(2/(d+2)), i.e. the K balancing
    discretization error L T K^(-1/d) against UCB regret sqrt(K T)."""
    d = benchmark.dimension
    L = float(benchmark.lipschitz_constant)
    arms = max(2.0, (L**d * float(horizon) ** (d / 2.0)) ** (2.0 / (d + 2.0)))
    return max(2, int(round(arms ** (1.0 / d))))


def _resolve_partition(params: Mapping[str, Any]) -> type | None:
    """Map the config-level partition name to a PyXAB partition class."""
    name = params.get("partition")
    if name is None:
        return None
    if name == "deterministic":
        return DeterministicBinaryPartition
    raise ValueError(f"unknown partition: {name}")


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
    if name == "lip_ucb_faithful":
        return FaithfulLiPUCB(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            lipschitz_constant=float(
                params.get("lipschitz_constant") or benchmark.lipschitz_constant
            ),
            sigma=float(params.get("sigma", params.get("noise_sigma", 0.1))),
            delta=float(params.get("delta", 0.05)),
            tie_break=str(params.get("tie_break", "first")),
        )
    if name == "hoo":
        return PyXABHOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            nu=float(params.get("nu", 1.0)),
            rho=float(params.get("rho", 0.5)),
            partition=_resolve_partition(params),
        )
    if name == "zooming":
        return PyXABZooming(
            bounds=benchmark.bounds,
            rng=rng,
            nu=float(params.get("nu", 1.0)),
            rho=float(params.get("rho", 0.9)),
            random_initialization=bool(params.get("random_initialization", False)),
            partition=_resolve_partition(params),
        )
    if name == "soo":
        return PyXABSOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            h_max=int(params.get("h_max", 100)),
            partition=_resolve_partition(params),
        )
    if name == "doo":
        return PyXABDOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            partition=_resolve_partition(params),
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
            partition=_resolve_partition(params),
        )
    if name == "hct":
        return PyXABHCT(
            bounds=benchmark.bounds,
            rng=rng,
            nu=float(params.get("nu", 1.0)),
            rho=float(params.get("rho", 0.5)),
            c=float(params.get("hct_c", 0.1)),
            delta=float(params.get("delta", 0.01)),
            partition=_resolve_partition(params),
        )
    if name == "pct":
        return PyXABPCT(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            numax=float(params.get("numax", 1.0)),
            rhomax=float(params.get("rhomax", 0.9)),
            partition=_resolve_partition(params),
        )
    if name == "poo":
        return PyXABPOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            numax=float(params.get("numax", 1.0)),
            rhomax=float(params.get("rhomax", 0.9)),
            partition=_resolve_partition(params),
        )
    if name == "hoo_geocal":
        nu, rho = _geocal_smoothness(benchmark)
        return PyXABHOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            nu=nu,
            rho=rho,
            partition=DeterministicBinaryPartition,
            fast=True,
        )
    if name == "zooming_geocal":
        nu, rho = _geocal_smoothness(benchmark)
        return PyXABZooming(
            bounds=benchmark.bounds,
            rng=rng,
            nu=nu,
            rho=rho,
            random_initialization=bool(params.get("random_initialization", False)),
            partition=DeterministicBinaryPartition,
        )
    if name == "hct_geocal":
        nu, rho = _geocal_smoothness(benchmark)
        return PyXABHCT(
            bounds=benchmark.bounds,
            rng=rng,
            nu=nu,
            rho=rho,
            c=float(params.get("hct_c", 0.1)),
            delta=float(params.get("delta", 0.01)),
            partition=DeterministicBinaryPartition,
        )
    if name == "poo_geocal":
        nu, rho = _geocal_smoothness(benchmark)
        return PyXABPOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            numax=nu,
            rhomax=max(float(params.get("rhomax", 0.9)), rho),
            partition=DeterministicBinaryPartition,
        )
    if name == "pct_geocal":
        nu, rho = _geocal_smoothness(benchmark)
        return PyXABPCT(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            numax=nu,
            rhomax=max(float(params.get("rhomax", 0.9)), rho),
            partition=DeterministicBinaryPartition,
        )
    if name == "gg_ps_ucb":
        if benchmark.dimension != 1:
            raise ValueError("gg_ps_ucb supports one-dimensional benchmarks only")
        repeats = params.get("gg_repeats")
        return GGRepeatedSamplingPSUCB(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            lipschitz_constant=float(
                params.get("lipschitz_constant") or benchmark.lipschitz_constant
            ),
            sigma=float(params.get("sigma", params.get("noise_sigma", 0.1))),
            delta=float(params.get("delta", 0.05)),
            repeats=None if repeats is None else int(repeats),
        )
    if name == "gg_ps_plugin":
        if benchmark.dimension != 1:
            raise ValueError("gg_ps_plugin supports one-dimensional benchmarks only")
        repeats = params.get("gg_repeats")
        return GGPluginPS(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            lipschitz_constant=float(
                params.get("lipschitz_constant") or benchmark.lipschitz_constant
            ),
            repeats=None if repeats is None else int(repeats),
        )
    if name == "grid_ucb_rm":
        return GridUCB(
            bounds=benchmark.bounds,
            rng=rng,
            grid_size=_rate_matched_grid_size(benchmark, int(params["horizon"])),
            exploration=float(params.get("exploration", 2.0)),
            random_initialization=bool(params.get("random_initialization", False)),
        )
    raise ValueError(f"unknown algorithm: {name}")
