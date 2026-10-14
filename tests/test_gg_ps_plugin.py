"""Tests for the faithful GG plug-in Piyavskii-Shubert implementation."""

from __future__ import annotations

import math

import numpy as np
import pytest

from lipucb.algorithms.gg_ps_plugin import GGPluginPS
from lipucb.experiment.registry import make_algorithm, make_benchmark
from lipucb.experiment.runner import SingleRunConfig, run_single


def _drive(algo, f, rng, horizon, sigma=0.0):
    xs = []
    for t in range(1, horizon + 1):
        x = algo.pull(t)
        xs.append(float(x[0]))
        algo.receive_reward(t, f(x) + (rng.normal(0, sigma) if sigma else 0.0))
    return xs


def test_default_repeats_is_T_to_two_thirds() -> None:
    algo = GGPluginPS(
        bounds=((0.0, 1.0),), rng=np.random.default_rng(0), horizon=10000
    )
    assert algo.repeats == math.ceil(10000 ** (2.0 / 3.0)) == 465


def test_boundaries_sampled_first_K_times_each() -> None:
    K = 7
    algo = GGPluginPS(
        bounds=((0.0, 1.0),), rng=np.random.default_rng(0), horizon=100, repeats=K
    )
    f = lambda x: 1.0 - abs(float(x[0]) - 0.3)
    xs = _drive(algo, f, np.random.default_rng(1), 2 * K)
    assert xs[:K] == [0.0] * K
    assert xs[K : 2 * K] == [1.0] * K


def test_noiseless_K1_behaves_like_classical_ps() -> None:
    """K=1, no noise: candidates are cone intersections; regret is small and
    queries concentrate near the maximizer."""
    algo = GGPluginPS(
        bounds=((0.0, 1.0),), rng=np.random.default_rng(0), horizon=200, repeats=1
    )
    f = lambda x: 1.0 - abs(float(x[0]) - 0.3)
    xs = _drive(algo, f, np.random.default_rng(1), 200)
    late = xs[50:]
    assert np.median([abs(x - 0.3) for x in late]) < 0.05
    regret = sum(1.0 - f(np.array([x])) for x in xs)
    assert regret < 40.0


def test_every_round_consumes_one_observation() -> None:
    algo = GGPluginPS(
        bounds=((0.0, 1.0),), rng=np.random.default_rng(0), horizon=300, repeats=10
    )
    f = lambda x: 1.0 - abs(float(x[0]) - 0.3)
    _drive(algo, f, np.random.default_rng(2), 300, sigma=0.1)
    assert len(algo.observations) == 300
    assert sum(n for n, _ in algo._stats.values()) == 300


def test_commit_loop_reached_and_sticks_to_argmax() -> None:
    """A hugely over-estimated evaluation prunes every remaining candidate
    (their scores cannot beat it), emptying X and triggering the terminal
    commit loop, which then samples that over-estimated point forever."""
    algo = GGPluginPS(
        bounds=((0.0, 1.0),), rng=np.random.default_rng(0), horizon=100, repeats=2
    )
    xs = []
    for t in range(1, 13):
        x = float(algo.pull(t)[0])
        xs.append(x)
        # boundaries observe 0.0; the first interior candidate observes 10.0,
        # far above any possible score (max score is 0 + L/2 = 0.5 afterwards)
        reward = 10.0 if t in (5, 6) else 0.0
        algo.receive_reward(t, reward)
    assert algo._committed
    spurious = xs[4]
    assert xs[-5:] == [spurious] * 5


def test_no_confidence_width_anywhere() -> None:
    """The class must not consume sigma/delta: constructor has no such args."""
    import inspect

    params = inspect.signature(GGPluginPS.__init__).parameters
    assert "sigma" not in params and "delta" not in params


def test_stored_candidate_is_not_revalidated_against_later_best() -> None:
    """Algorithm 1 keeps a candidate in X until it is selected.

    The stored score may become worse than a later empirical best, but the
    printed algorithm contains no global revalidation step.
    """

    algo = GGPluginPS(
        bounds=((0.0, 1.0),), rng=np.random.default_rng(0), horizon=100, repeats=1
    )
    algo._stats = {
        0.0: [1, 0.0],
        0.5: [1, 10.0],
        1.0: [1, 0.0],
    }
    algo._candidates = [(-0.5, 0.25, 0.0, 0.5)]

    next_x = algo._next_location()

    assert next_x == pytest.approx(0.25)
    assert algo._interval == (0.0, 0.5)
    assert not algo._committed


def test_registry_and_runner_integration(tmp_path) -> None:
    bench = make_benchmark("triangle_1d")
    algo = make_algorithm(
        "gg_ps_plugin", bench, np.random.default_rng(0), params={"horizon": 1000}
    )
    assert algo.repeats == 100
    with pytest.raises(ValueError):
        make_algorithm(
            "gg_ps_plugin",
            make_benchmark("single_peak_2d"),
            np.random.default_rng(0),
            params={"horizon": 100},
        )
    result = run_single(
        SingleRunConfig(
            algorithm="gg_ps_plugin",
            benchmark="triangle_1d",
            noise="gaussian",
            horizon=120,
            seed=0,
            gg_repeats=8,
            output_dir=str(tmp_path),
        )
    )
    assert result["summary"]["final_cumulative_regret"] > 0
    import json
    from pathlib import Path

    manifest = json.loads(Path(result["summary"]["manifest_path"]).read_text())
    assert manifest["algorithm"]["resolved"]["repeats"] == 8


def test_two_peak_benchmark() -> None:
    bench = make_benchmark("two_peak_1d")
    assert bench.evaluate([0.3]) == pytest.approx(1.0)
    assert bench.evaluate([0.7]) == pytest.approx(0.85)
    assert bench.evaluate([0.575]) == pytest.approx(0.725)
    assert bench.optimum_value == 1.0
    rng = np.random.default_rng(0)
    xs = rng.uniform(0, 1, 200)
    ys = rng.uniform(0, 1, 200)
    for a, b in zip(xs, ys):
        gap = abs(bench.evaluate([a]) - bench.evaluate([b]))
        assert gap <= abs(a - b) + 1e-12


def test_remark4_rule_discards_stale_candidates() -> None:
    """Remark 4 read as a selection-time filter, the baseline-favouring case.

    The printed Algorithm 1 keeps the candidate (checked above); Remark 4's
    optional elimination drops it and moves on. Both readings are run and
    reported, so the comparison does not depend on the choice.
    """

    algo = GGPluginPS(
        bounds=((0.0, 1.0),),
        rng=np.random.default_rng(0),
        horizon=100,
        repeats=1,
        ps_rule="remark4",
    )
    algo._stats = {0.0: [1, 0.0], 0.5: [1, 10.0], 1.0: [1, 0.0]}
    algo._candidates = [(-0.5, 0.25, 0.0, 0.5)]

    next_x = algo._next_location()

    assert next_x == pytest.approx(0.5)  # the terminal incumbent, not 0.25
    assert algo._committed


def test_terminal_loop_reselects_the_incumbent_each_round() -> None:
    """Steps 10-12 read the argmin of Y afresh, so averaging self-corrects.

    An incumbent that was lucky on its first sample loses the terminal loop to
    a genuinely better point once its running average comes down.
    """

    algo = GGPluginPS(
        bounds=((0.0, 1.0),), rng=np.random.default_rng(0), horizon=100, repeats=1
    )
    algo._stats = {0.2: [1, 9.0], 0.8: [1, 8.0]}
    algo._candidates = []
    assert algo._next_location() == pytest.approx(0.2)
    algo._stats[0.2] = [2, 9.0]  # running average drops to 4.5
    assert algo._next_location() == pytest.approx(0.8)


def test_unknown_ps_rule_is_rejected() -> None:
    with pytest.raises(ValueError, match="ps_rule must be"):
        GGPluginPS(
            bounds=((0.0, 1.0),),
            rng=np.random.default_rng(0),
            horizon=100,
            ps_rule="favourable",
        )
