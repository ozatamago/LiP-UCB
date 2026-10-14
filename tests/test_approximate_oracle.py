"""The approximate-maximization oracle of Issue 4.3.

The manuscript's finite-grid corollary covers one way of maximizing the
envelope inexactly: a grid whose covering radius satisfies
rho <= eps_M / (4 L). The review asks for the general statement, in which any
selection with fbar_t(x_t) >= sup fbar_t - zeta_t costs at most an additive
sum_t zeta_t. These tests pin the two mechanisms so the experiment compares
them at a matched zeta rather than by name.
"""

from __future__ import annotations

import numpy as np
import pytest

from lipucb.algorithms.lip_ucb_ablations import ExactMax1DLiPUCB


def _driven(algo, benchmark_peak=0.8, rounds=120, seed=1):
    rng = np.random.default_rng(seed)
    for t in range(1, rounds + 1):
        x = algo.pull(t)
        value = benchmark_peak - abs(float(x[0]) - 0.3)
        algo.receive_reward(t, value + 0.1 * rng.normal())
    return algo


def _make(tolerance, seed=0, **kwargs):
    return ExactMax1DLiPUCB(
        bounds=((0.0, 1.0),), rng=np.random.default_rng(seed), horizon=2000,
        lipschitz_constant=1.0, sigma=0.1, delta=0.05, tie_break="random",
        tolerance=tolerance, **kwargs)


def test_superlevel_set_is_exactly_where_the_envelope_clears_the_level() -> None:
    """The intervals are computed in closed form; check them against a scan."""
    algo = _driven(_make(0.0))
    best, _ = algo._exact_maximum()
    for zeta in (0.0, 0.01, 0.05, 0.2):
        level = min(best, 1.0) - zeta
        spans = algo._superlevel_intervals(level)
        grid = np.linspace(0.0, 1.0, 200_001)
        values = algo.exact_envelope(grid)
        inside = np.zeros(grid.size, dtype=bool)
        for lo, hi in spans:
            inside |= (grid >= lo) & (grid <= hi)
        # Away from the boundaries of the intervals the two must agree.
        clears = values >= level + 1e-9
        assert not np.any(clears & ~inside), f"missed points at zeta={zeta}"
        strictly_below = values <= level - 1e-9
        assert not np.any(strictly_below & inside), f"spurious at zeta={zeta}"


def test_zero_tolerance_reproduces_the_exact_maximizer() -> None:
    a = _driven(_make(0.0, seed=3))
    b = _driven(_make(0.0, seed=3))
    assert [x.tolist() for x, _ in a.observations] == [
        x.tolist() for x, _ in b.observations]


def test_every_selection_is_within_the_tolerance_of_the_maximum() -> None:
    """The defining property of a zeta-approximate oracle."""
    zeta = 0.05
    algo = _make(zeta, seed=5)
    rng = np.random.default_rng(7)
    for t in range(1, 200):
        x = algo.pull(t)
        if algo.observations:
            best, _ = algo._exact_maximum()
            assert algo.exact_envelope(x)[0] >= min(best, 1.0) - zeta - 1e-9
        value = 0.8 - abs(float(x[0]) - 0.3)
        algo.receive_reward(t, value + 0.1 * rng.normal())


def test_a_larger_tolerance_actually_changes_the_trajectory() -> None:
    """A silent no-op would make the whole gradation vacuous."""
    paths = []
    for zeta in (0.0, 0.1):
        algo = _driven(_make(zeta, seed=11))
        paths.append([float(x[0]) for x, _ in algo.observations])
    assert paths[0] != paths[1]


def test_tolerance_must_be_non_negative() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        _make(-0.1)


def test_anchored_grid_contains_the_anchor_and_keeps_the_spacing() -> None:
    """The control that separates reachability from candidate count.

    An unanchored grid misses x* and pays f(x*) - max_G f on every round for
    the whole run; an anchored grid of the same spacing pays none. Anything
    left over is the effect of having fewer candidates.
    """
    from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB

    def build(anchor):
        return FaithfulLiPUCB(
            bounds=((0.0, 1.0),), rng=np.random.default_rng(0), horizon=10_000,
            lipschitz_constant=1.0, sigma=0.1, delta=0.05,
            grid_points_per_axis=33, grid_anchor=anchor,
            require_grid_condition=False)

    plain, anchored = build(None)._grid.ravel(), build(0.3)._grid.ravel()
    assert not np.any(np.isclose(plain, 0.3))
    assert np.any(np.isclose(anchored, 0.3))
    # Same resolution: the covering radius must not improve, or the control
    # would confound reachability with a finer grid.
    assert np.max(np.diff(np.sort(anchored))) <= np.max(np.diff(np.sort(plain))) + 1e-12
    assert 0.0 in anchored and 1.0 in anchored


def test_local_envelope_is_never_tighter_than_the_propagated_one() -> None:
    """The diagnostic's sign is not a convention: the propagated envelope is a
    minimum over MORE cells, so it can only be lower. A negative gap would
    mean the counterfactual is not the counterfactual."""
    from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB

    algo = FaithfulLiPUCB(
        bounds=((0.0, 1.0),), rng=np.random.default_rng(0), horizon=2_000,
        lipschitz_constant=1.0, sigma=0.1, delta=0.05, tie_break="random",
        propagation_gap=True)
    rng = np.random.default_rng(2)
    for t in range(1, 300):
        x = algo.pull(t)
        algo.receive_reward(t, 0.8 - abs(float(x[0]) - 0.3) + 0.1 * rng.normal())
        assert np.all(algo._envelope_local >= algo._envelope - 1e-12)

    report = algo.propagation_report()
    assert 0.0 <= report["fraction_rounds_query_tightened"] <= 1.0
    assert report["mean_gap_at_query"] >= 0.0
    assert report["rounds"] == 299


def test_the_diagnostic_does_not_change_the_trajectory() -> None:
    """Instrumentation must observe, not perturb."""
    from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB

    paths = []
    for flag in (False, True):
        algo = FaithfulLiPUCB(
            bounds=((0.0, 1.0),), rng=np.random.default_rng(0), horizon=2_000,
            lipschitz_constant=1.0, sigma=0.1, delta=0.05,
            tie_break="random", propagation_gap=flag)
        rng = np.random.default_rng(2)
        pts = []
        for t in range(1, 200):
            x = algo.pull(t)
            pts.append(float(x[0]))
            algo.receive_reward(t, 0.8 - abs(float(x[0]) - 0.3) + 0.1 * rng.normal())
        paths.append(pts)
    assert paths[0] == paths[1]


def test_superlevel_intervals_are_sorted() -> None:
    """``tie_break="first"`` takes ``spans[0][0]`` as the infimum of the
    argmax, so the list has to be in increasing order. The earlier version
    appended the two boundary spans before the interior ones, which put the
    right-hand boundary span second and could return a point that is not the
    infimum."""
    algo = _driven(_make(0.0, seed=13), rounds=200)
    best, _ = algo._exact_maximum()
    for zeta in (0.002, 0.02, 0.2):
        spans = algo._superlevel_intervals(min(best, 1.0) - zeta)
        assert spans == sorted(spans)
        assert all(lo < hi for lo, hi in spans)
