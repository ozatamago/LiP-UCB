"""Tests for the hard-Bernoulli benchmark single_peak_2d_mid."""

from __future__ import annotations

import numpy as np
import pytest

from lipucb.benchmarks.functions_2d import SinglePeak2DMid
from lipucb.experiment.registry import make_algorithm, make_benchmark


def test_registry_entry() -> None:
    bench = make_benchmark("single_peak_2d_mid")
    assert isinstance(bench, SinglePeak2DMid)


def test_range_and_optimum() -> None:
    bench = SinglePeak2DMid()
    assert bench.lipschitz_constant == 0.5
    assert bench.optimum_value == 0.75
    assert bench.evaluate([0.3, 0.7]) == pytest.approx(0.75)
    rng = np.random.default_rng(0)
    values = [bench.evaluate(x) for x in rng.uniform(0, 1, size=(500, 2))]
    assert all(0.25 <= v <= 0.75 for v in values)
    # variance at optimum under Bernoulli observations is 0.75 * 0.25
    p = bench.evaluate(bench.optimum)
    assert p * (1 - p) == pytest.approx(0.1875)


def test_lipschitz_constant_is_valid() -> None:
    bench = SinglePeak2DMid()
    rng = np.random.default_rng(1)
    xs = rng.uniform(0, 1, size=(300, 2))
    ys = rng.uniform(0, 1, size=(300, 2))
    for a, b in zip(xs, ys):
        gap = abs(bench.evaluate(a) - bench.evaluate(b))
        assert gap <= 0.5 * np.linalg.norm(a - b) + 1e-12


def test_rate_matched_grid_is_7x7() -> None:
    bench = make_benchmark("single_peak_2d_mid")
    algo = make_algorithm(
        "grid_ucb_rm", bench, np.random.default_rng(0), params={"horizon": 10000}
    )
    assert algo.grid_size == 7
    assert len(algo.grid) == 49
