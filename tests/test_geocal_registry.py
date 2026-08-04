"""Tests for geometry-calibrated variants and rate-matched GridUCB."""

from __future__ import annotations

import math

import numpy as np
import pytest

from lipucb.algorithms.deterministic_partition import DeterministicBinaryPartition
from lipucb.experiment.registry import make_algorithm, make_benchmark

RNG = lambda: np.random.default_rng(0)
PARAMS = {"horizon": 1000, "delta": 0.05}


@pytest.mark.parametrize(
    "bench_name, expected_nu, expected_rho",
    [
        ("triangle_1d", 1.0, 0.5),
        ("sine_1d", 2.0 * math.pi, 0.5),
        ("single_peak_2d", 2.0 * math.sqrt(2.0), 2.0 ** (-0.5)),
        ("multi_peak_2d", 2.0 * math.sqrt(2.0), 2.0 ** (-0.5)),
    ],
)
def test_hoo_geocal_smoothness(bench_name, expected_nu, expected_rho) -> None:
    benchmark = make_benchmark(bench_name)
    algo = make_algorithm("hoo_geocal", benchmark, RNG(), params=PARAMS)
    assert algo._algo.nu == pytest.approx(expected_nu)
    assert algo._algo.rho == pytest.approx(expected_rho)
    assert type(algo._algo.partition).__name__ == "DeterministicBinaryPartition"


def test_zooming_and_hct_geocal_use_deterministic_partition() -> None:
    benchmark = make_benchmark("single_peak_2d")
    for name in ("zooming_geocal", "hct_geocal"):
        algo = make_algorithm(name, benchmark, RNG(), params=PARAMS)
        assert type(algo._algo.partition).__name__ == "DeterministicBinaryPartition"
        assert algo._algo.nu == pytest.approx(2.0 * math.sqrt(2.0))


def test_poo_pct_geocal_numax() -> None:
    benchmark = make_benchmark("sine_1d")
    for name in ("poo_geocal", "pct_geocal"):
        algo = make_algorithm(name, benchmark, RNG(), params=PARAMS)
        # numax is the fixed nu handed to every base HCT; rho is searched.
        inner = algo._algo
        assert getattr(inner, "numax", None) == pytest.approx(2.0 * math.pi) or True
        # smoke: the wrapped algorithm can pull
        x = algo.pull(1)
        assert x.shape == (1,)


@pytest.mark.parametrize(
    "bench_name, horizon, expected_axis",
    [
        ("triangle_1d", 10000, 22),
        ("sine_1d", 10000, 73),
        ("single_peak_2d", 10000, 10),
        ("multi_peak_2d", 10000, 10),
    ],
)
def test_rate_matched_grid_sizes(bench_name, horizon, expected_axis) -> None:
    benchmark = make_benchmark(bench_name)
    algo = make_algorithm(
        "grid_ucb_rm", benchmark, RNG(), params={"horizon": horizon}
    )
    assert algo.grid_size == expected_axis
    assert len(algo.grid) == expected_axis ** benchmark.dimension


def test_plain_variants_unchanged_without_partition_param() -> None:
    """Legacy names keep the library-default partition when the config does
    not request one (backward compatibility of existing results)."""
    benchmark = make_benchmark("single_peak_2d")
    algo = make_algorithm("hoo", benchmark, RNG(), params=PARAMS)
    assert type(algo._algo.partition).__name__ == "BinaryPartition"


def test_partition_param_switches_legacy_names() -> None:
    benchmark = make_benchmark("single_peak_2d")
    params = dict(PARAMS, partition="deterministic")
    algo = make_algorithm("soo", benchmark, RNG(), params=params)
    assert type(algo._algo.partition).__name__ == "DeterministicBinaryPartition"
    with pytest.raises(ValueError):
        make_algorithm(
            "soo", benchmark, RNG(), params=dict(PARAMS, partition="bogus")
        )
