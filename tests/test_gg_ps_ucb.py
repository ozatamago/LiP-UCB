"""Tests for the GG-style repeated-sampling PS-UCB baseline."""

from __future__ import annotations

import numpy as np
import pytest

from lipucb.algorithms.gg_ps_ucb import GGRepeatedSamplingPSUCB
from lipucb.experiment.registry import make_algorithm, make_benchmark
from lipucb.experiment.runner import SingleRunConfig, run_single


def _make(horizon=300, sigma=0.1, repeats=None) -> GGRepeatedSamplingPSUCB:
    return GGRepeatedSamplingPSUCB(
        bounds=((0.0, 1.0),),
        rng=np.random.default_rng(0),
        horizon=horizon,
        lipschitz_constant=1.0,
        sigma=sigma,
        repeats=repeats,
    )


def test_rejects_multidimensional_domains() -> None:
    with pytest.raises(ValueError):
        GGRepeatedSamplingPSUCB(
            bounds=((0.0, 1.0), (0.0, 1.0)),
            rng=np.random.default_rng(0),
            horizon=10,
        )


def test_noiseless_uses_single_evaluation_per_point() -> None:
    assert _make(sigma=0.0).repeats == 1


def test_default_repeats_in_sane_range() -> None:
    algo = GGRepeatedSamplingPSUCB(
        bounds=((0.0, 1.0),),
        rng=np.random.default_rng(0),
        horizon=10000,
        lipschitz_constant=1.0,
        sigma=0.1,
    )
    assert 10 <= algo.repeats <= 500


def test_every_observation_consumes_one_round() -> None:
    """No free samples: T pulls -> T observations, each repeat is a round."""
    horizon = 200
    algo = _make(horizon=horizon, repeats=8)
    f = lambda x: 1.0 - abs(float(x[0]) - 0.3)
    rng = np.random.default_rng(1)
    for t in range(1, horizon + 1):
        x = algo.pull(t)
        algo.receive_reward(t, f(x) + rng.normal(0, 0.1))
    assert len(algo.observations) == horizon
    # points are revisited in blocks of `repeats`
    assert sum(algo._counts) == horizon
    assert all(c <= 8 for c in algo._counts)
    completed = [c for c in algo._counts[:-1]]
    assert all(c == 8 for c in completed)
    # far fewer distinct points than rounds
    assert len(algo._points) <= horizon // 8 + 1


def test_registry_and_runner_integration(tmp_path) -> None:
    benchmark = make_benchmark("triangle_1d")
    algo = make_algorithm(
        "gg_ps_ucb", benchmark, np.random.default_rng(0), params={"horizon": 100}
    )
    assert algo.repeats >= 1
    with pytest.raises(ValueError):
        make_algorithm(
            "gg_ps_ucb",
            make_benchmark("single_peak_2d"),
            np.random.default_rng(0),
            params={"horizon": 100},
        )
    result = run_single(
        SingleRunConfig(
            algorithm="gg_ps_ucb",
            benchmark="triangle_1d",
            noise="gaussian",
            horizon=60,
            seed=0,
            gg_repeats=6,
            output_dir=str(tmp_path),
        )
    )
    assert result["summary"]["final_cumulative_regret"] > 0
    import json
    from pathlib import Path

    manifest = json.loads(Path(result["summary"]["manifest_path"]).read_text())
    assert manifest["algorithm"]["resolved"]["repeats"] == 6
