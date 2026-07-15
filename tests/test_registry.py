import pytest

from lipucb.experiment.registry import ALGORITHMS, make_benchmark, make_noise


def test_registry_creates_known_benchmarks_and_noises() -> None:
    assert make_benchmark("triangle_1d").name == "triangle_1d"
    assert make_benchmark("sine_1d").name == "sine_1d"
    assert make_benchmark("single_peak_2d").name == "single_peak_2d"
    assert make_benchmark("multi_peak_2d").name == "multi_peak_2d"
    assert make_noise("none").name == "none"
    assert make_noise("gaussian").name == "gaussian"
    assert make_noise("bernoulli").name == "bernoulli"


def test_registry_rejects_unknown_names() -> None:
    with pytest.raises(ValueError):
        make_benchmark("missing")

    with pytest.raises(ValueError):
        make_noise("missing")


def test_registry_lists_extra_pyxab_baselines() -> None:
    for name in ["soo", "doo", "sto_soo", "stosoo", "hct", "pct", "poo"]:
        assert name in ALGORITHMS
