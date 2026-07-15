import numpy as np
import pytest

from lipucb.benchmarks import MultiPeak2D, Sine1D, SinglePeak2D, Triangle1D


def test_triangle_1d_matches_specification() -> None:
    benchmark = Triangle1D()

    assert benchmark.name == "triangle_1d"
    assert benchmark.dimension == 1
    assert benchmark.bounds == ((0.0, 1.0),)
    assert benchmark.lipschitz_constant == 1.0
    np.testing.assert_allclose(benchmark.optimum, np.array([0.3]))
    assert benchmark.optimum_value == 1.0
    assert benchmark.evaluate([0.3]) == 1.0
    assert benchmark.evaluate([0.0]) == pytest.approx(0.7)
    assert benchmark.evaluate([1.0]) == pytest.approx(0.3)


def test_triangle_1d_rejects_out_of_domain_points() -> None:
    benchmark = Triangle1D()

    with pytest.raises(ValueError):
        benchmark.evaluate([1.1])


def test_sine_1d_values_and_optimum() -> None:
    benchmark = Sine1D()

    np.testing.assert_allclose(benchmark.optimum, np.array([0.125]))
    assert benchmark.optimum_value == 1.0
    assert benchmark.evaluate([0.125]) == pytest.approx(1.0)
    assert benchmark.evaluate([0.0]) == pytest.approx(0.5)


def test_single_peak_2d_values_and_optimum() -> None:
    benchmark = SinglePeak2D()

    np.testing.assert_allclose(benchmark.optimum, np.array([0.3, 0.7]))
    assert benchmark.evaluate([0.3, 0.7]) == pytest.approx(1.0)
    assert 0.0 <= benchmark.evaluate([0.0, 0.0]) <= 1.0


def test_multi_peak_2d_values_and_optimum() -> None:
    benchmark = MultiPeak2D()

    assert benchmark.evaluate(benchmark.optimum) == pytest.approx(1.0)
    assert 0.0 <= benchmark.evaluate([1.0, 1.0]) <= 1.0
