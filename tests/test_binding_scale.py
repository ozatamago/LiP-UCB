"""The binding-scale diagnostic must observe the run, not alter it."""

from __future__ import annotations

import numpy as np
import pytest

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.experiment.registry import make_benchmark, make_noise


def _run(binding: bool, seed: int = 7, horizon: int = 300, every: int = 25):
    benchmark = make_benchmark("triangle_peak08")
    noise = make_noise("gaussian", 0.1)
    algo = FaithfulLiPUCB(
        bounds=benchmark.bounds, horizon=horizon,
        lipschitz_constant=float(benchmark.lipschitz_constant),
        sigma=0.1, delta=0.05, tie_break="random",
        rng=np.random.default_rng(seed), binding_scale=binding,
        binding_scale_every=every)
    rng = np.random.default_rng(seed + 1)
    points = []
    for t in range(1, horizon + 1):
        x = algo.pull(t)
        points.append(x.copy())
        algo.receive_reward(t, noise.observe(benchmark.evaluate(x), rng))
    return algo, np.array(points)


def test_diagnostic_does_not_change_the_trajectory():
    """Otherwise the measured binding scale describes a different run."""
    _, plain = _run(False)
    _, logged = _run(True)
    assert np.array_equal(plain, logged)


def test_report_is_none_without_the_flag():
    algo, _ = _run(False)
    assert algo.binding_scale_report() is None


def test_binding_scale_matches_a_direct_recomputation():
    """Recompute gbar at the selected point from the stored statistics.

    The replay compares against the statistics as they stand at the END of
    the run, so it is only valid for a log entry from the final round. Stride
    1 with any horizon guarantees the last entry is that round.
    """
    algo, points = _run(True, horizon=120, every=1)
    report = algo.binding_scale_report()
    assert report["rounds"] == len(algo._binding_log)
    shares = report["share_by_scale"]
    assert abs(sum(shares.values()) + report["ceiling_share"] - 1.0) < 1e-9

    # Replay the last logged decision against a brute-force minimisation.
    t, logged_scale, _ = algo._binding_log[-1]
    x = points[len(algo._binding_log) - 1]
    L = algo.lipschitz_constant
    best, best_m = float("inf"), -1
    for m in range(len(algo._stats)):
        for flat, (n, total) in algo._stats[m].items():
            z = algo._center_from_flat(m, flat)
            value = (total / n + algo._gamma(int(n), t, m) + L * algo.radii[m]
                     + L * float(np.linalg.norm(x - z)))
            if value < best - 1e-12:
                best, best_m = value, m
    expected = -1 if best >= 1.0 - 1e-12 else best_m
    assert logged_scale == expected


def test_ceiling_is_not_attributed_to_a_scale():
    """At f* = 1 the envelope stays at its ceiling; that is not a binding
    cone, and counting it as one would manufacture fine-scale activity."""
    algo, _ = _run(True, horizon=60)
    report = algo.binding_scale_report()
    assert 0.0 <= report["ceiling_share"] <= 1.0
    if report["ceiling_share"] == 1.0:
        assert report["distinct_binding_scales"] == 0
