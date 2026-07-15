from __future__ import annotations

import numpy as np
import pytest

from lipucb.benchmarks.visualization import GaussianBump2D


def test_gaussian_bump_2d_has_known_optimum() -> None:
    benchmark = GaussianBump2D(center=(0.4, 0.6), width=0.1)

    np.testing.assert_allclose(benchmark.optimum, np.array([0.4, 0.6]))
    assert benchmark.optimum_value == pytest.approx(1.0)
    assert benchmark.evaluate(benchmark.optimum) == pytest.approx(1.0)


def test_gaussian_bump_2d_decreases_away_from_optimum() -> None:
    benchmark = GaussianBump2D(center=(0.5, 0.5), width=0.1)

    near = benchmark.evaluate([0.55, 0.5])
    far = benchmark.evaluate([0.8, 0.5])

    assert 0.0 < far < near < benchmark.optimum_value


def test_gaussian_bump_2d_rejects_invalid_parameters() -> None:
    with pytest.raises(ValueError, match="width"):
        GaussianBump2D(width=0.0)

    with pytest.raises(ValueError, match="center"):
        GaussianBump2D(center=(1.2, 0.5))
