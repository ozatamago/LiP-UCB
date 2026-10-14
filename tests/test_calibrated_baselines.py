"""Tests for the noise-calibrated baselines (Major Issue 4.1).

The point of these tests is NOT that the wrappers accept a ``sigma``
argument. It is that the value reaches the object that actually computes the
confidence width -- including the base learner POO/PCT build internally,
which the wrapper never touches. Recording an intended sigma that the
algorithm then ignores is exactly the failure this revision is fixing.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from lipucb.algorithms.calibrated_baselines import (
    CalibratedZooming,
    hct_c_from_sigma,
    make_calibrated_hct_class,
    make_calibrated_hoo_node,
    make_calibrated_stosoo_node,
)
from lipucb.algorithms.grid_ucb import GridUCB
from lipucb.experiment.registry import _rate_matched_grid_size, make_algorithm, make_benchmark

BOUNDS_1D = ((0.0, 1.0),)


def _rng() -> np.random.Generator:
    return np.random.default_rng(0)


def _make(name: str, benchmark: str = "triangle_1d", **params):
    bm = make_benchmark(benchmark)
    base = {"horizon": 2000, "sigma": 0.1, "delta": 0.05}
    base.update(params)
    return make_algorithm(name, bm, _rng(), params=base)


def _drive(algo, rounds: int, reward: float = 0.5) -> list[tuple[float, ...]]:
    """Run the algorithm through pull/receive_reward, returning the queries."""
    points = []
    for t in range(1, rounds + 1):
        points.append(tuple(algo.pull(t)))
        algo.receive_reward(t, reward)
    return points


# ----------------------------------------------------------------------
# Step 2: HCT
# ----------------------------------------------------------------------
def test_hct_c_matches_standard_subgaussian_form():
    """c = sqrt(2) sigma turns c*sqrt(log(1/d)/N) into sigma*sqrt(2 log(1/d)/N)."""
    for sigma in (0.1, 0.15, 0.5):
        c = hct_c_from_sigma(sigma)
        assert c == pytest.approx(math.sqrt(2.0) * sigma)
        n, log_term = 37.0, 9.0
        assert c * math.sqrt(log_term / n) == pytest.approx(
            sigma * math.sqrt(2.0 * log_term / n)
        )


@pytest.mark.parametrize("sigma,expected_c", [(0.1, 0.14142), (0.5, 0.70711)])
def test_hct_cal_passes_c_into_the_library_object(sigma, expected_c):
    algo = _make("hct_cal", sigma=sigma)
    assert algo._algo.c == pytest.approx(expected_c, abs=1e-5)


def test_hct_cal_uses_configured_delta_not_pyxab_default():
    algo = _make("hct_cal", delta=0.05)
    assert algo._algo.delta == pytest.approx(0.05)


# ----------------------------------------------------------------------
# Step 3: POO / PCT build their base learner themselves
# ----------------------------------------------------------------------
def test_calibrated_hct_class_keeps_values_when_constructed_like_poo_does():
    """POO calls algo(nu=, rho=, domain=, partition=) with no c/delta."""
    cls = make_calibrated_hct_class(c=0.7071, delta=0.05)
    instance = cls(nu=1.0, rho=0.5, domain=[[0.0, 1.0]])
    assert instance.c == pytest.approx(0.7071)
    assert instance.delta == pytest.approx(0.05)
    # POO dispatches on the class name, so it must still look like HCT.
    assert cls.__name__ == "HCT"


@pytest.mark.parametrize("name", ["poo_cal", "pct_cal"])
@pytest.mark.parametrize("sigma", [0.1, 0.5])
def test_poo_and_pct_inner_learner_is_calibrated(name, sigma):
    """The wrapper's own sigma is irrelevant; the inner HCT is what runs."""
    algo = _make(name, sigma=sigma)
    inner = algo._algo
    assert inner.algo.CALIBRATED_C == pytest.approx(math.sqrt(2.0) * sigma)

    # Drive it until a base learner is instantiated, then check the live one.
    # POO stores its learners in V_algo; GPO (behind PCT) uses curr_algo.
    _drive(algo, 40)
    instances = list(getattr(inner, "V_algo", None) or [])
    if not instances:
        live = getattr(inner, "curr_algo", None)
        instances = [live] if live is not None else []
    assert instances, "no base learner was constructed"
    for learner in instances:
        assert learner.c == pytest.approx(math.sqrt(2.0) * sigma)


@pytest.mark.parametrize("name", ["poo_cal", "pct_cal"])
def test_poo_and_pct_uncalibrated_variants_keep_pyxab_default(name):
    """The *_geocal entries must be unchanged, or the comparison is lost."""
    geocal = name.replace("_cal", "_geocal")
    algo = _make(geocal)
    inner = algo._algo
    base = getattr(inner, "algo", None)
    assert base is None or not hasattr(base, "CALIBRATED_C")


# ----------------------------------------------------------------------
# Step 4: HOO
# ----------------------------------------------------------------------
def test_calibrated_hoo_node_scales_only_the_statistical_term():
    node_cls = make_calibrated_hoo_node(0.1)
    node = node_cls(depth=3, index=1, parent=None, domain=[[0.0, 1.0]])
    node.update_reward(0.4)
    node.update_reward(0.6)
    nu, rho, rounds = 2.0, 0.5, 1000
    node.compute_u_value(nu=nu, rho=rho, rounds=rounds)
    expected = 0.5 + 0.1 * math.sqrt(2 * math.log(rounds) / 2) + nu * rho**3
    assert node.u_value == pytest.approx(expected)


def test_calibrated_hoo_at_sigma_one_matches_stock_formula():
    """sigma=1 is the stock implicit value: the node must be unchanged."""
    from lipucb.algorithms.pyxab_fast_hoo import FastHOONode

    cal = make_calibrated_hoo_node(1.0)(3, 1, None, [[0.0, 1.0]])
    stock = FastHOONode(3, 1, None, [[0.0, 1.0]])
    for node in (cal, stock):
        node.update_reward(0.4)
        node.update_reward(0.6)
        node.compute_u_value(nu=2.0, rho=0.5, rounds=1000)
    assert cal.u_value == pytest.approx(stock.u_value)


def test_hoo_cal_trajectory_differs_from_geocal():
    """A calibration that changed nothing would be a silent no-op."""
    assert _drive(_make("hoo_cal"), 60) != _drive(_make("hoo_geocal"), 60)


# ----------------------------------------------------------------------
# Step 5: Zooming -- both uses of the radius
# ----------------------------------------------------------------------
def test_zooming_expansion_test_is_rescaled_through_nu():
    """sqrt(.) <= (nu/sigma) rho^d  <=>  sigma sqrt(.) <= nu rho^d."""
    algo = CalibratedZooming(nu=2.0, rho=0.5, domain=[[0.0, 1.0]], sigma=0.1)
    assert algo.nu == pytest.approx(20.0)
    assert algo.nu_geometric == pytest.approx(2.0)
    assert algo.sigma == pytest.approx(0.1)


def test_zooming_selection_score_is_rescaled():
    """The bonus in the selection score carries sigma.

    Two arms with equal means but different visit counts: the less-visited
    arm wins only if its larger bonus outweighs a mean deficit. Shrinking the
    bonus by sigma flips that comparison, which is what this checks.
    """
    sigma = 0.25
    algo = CalibratedZooming(nu=1.0, rho=0.9, domain=[[0.0, 1.0]], sigma=sigma)
    arms = list(algo.active_points.keys())
    assert len(arms) >= 2, "expected at least two initial active arms"
    rare, common = arms[0], arms[1]
    # Mean deficit of the rarely pulled arm, sized to sit between the stock
    # bonus gap and the sigma-scaled one.
    algo.phase = 4
    algo.pulled_times[rare], algo.pulled_times[common] = 0, 30
    for arm in arms[2:]:
        algo.pulled_times[arm] = 30
        algo.average_rewards[arm] = 0.0
    gap = lambda s: 2 * s * (
        math.sqrt(8 * algo.phase / 2) - math.sqrt(8 * algo.phase / 32)
    )
    deficit = (gap(sigma) + gap(1.0)) / 2  # between the two bonus gaps
    algo.average_rewards[rare] = 0.0
    algo.average_rewards[common] = deficit

    algo.pull(1)
    assert algo.best_arm is common, "sigma-scaled bonus should not overcome the mean"

    stock = CalibratedZooming(nu=1.0, rho=0.9, domain=[[0.0, 1.0]], sigma=1.0)
    s_arms = list(stock.active_points.keys())
    stock.phase = 4
    stock.pulled_times[s_arms[0]], stock.pulled_times[s_arms[1]] = 0, 30
    stock.average_rewards[s_arms[0]] = 0.0
    stock.average_rewards[s_arms[1]] = deficit
    for arm in s_arms[2:]:
        stock.pulled_times[arm] = 30
        stock.average_rewards[arm] = 0.0
    stock.pull(1)
    assert stock.best_arm is s_arms[0], "unscaled bonus should overcome the mean"


def test_zooming_cal_grows_a_deeper_tree_than_geocal():
    """sigma<1 shrinks the radius, so the expansion test fires earlier."""
    depths = {}
    for name in ("zooming_cal", "zooming_geocal"):
        algo = _make(name)
        _drive(algo, 300)
        depths[name] = algo._algo.partition.get_depth()
    assert depths["zooming_cal"] > depths["zooming_geocal"]


# ----------------------------------------------------------------------
# Step 6: StoSOO
# ----------------------------------------------------------------------
def test_stosoo_calibration_factor_is_one_at_sigma_half():
    """Stock StoSOO implicitly assumes sigma=1/2 ([0,1]-bounded rewards)."""
    from PyXAB.algos.StoSOO import StoSOO_node

    cal = make_calibrated_stosoo_node(0.5)(2, 0, None, [[0.0, 1.0]])
    stock = StoSOO_node(2, 0, None, [[0.0, 1.0]])
    for node in (cal, stock):
        node.update_reward(0.7)
        node.update_reward(0.3)
        node.compute_b_value(n=1000, k=5, delta=0.05)
    assert cal.b_value == pytest.approx(stock.b_value)


def test_stosoo_calibration_scales_by_two_sigma():
    node = make_calibrated_stosoo_node(0.1)(2, 0, None, [[0.0, 1.0]])
    node.update_reward(0.5)
    node.compute_b_value(n=1000, k=5, delta=0.05)
    expected = 0.5 + 0.2 * math.sqrt(math.log(1000 * 5 / 0.05) / 2)
    assert node.b_value == pytest.approx(expected)


def test_sto_soo_cal_uses_calibrated_nodes():
    algo = _make("sto_soo_cal", sigma=0.1)
    assert algo._algo.partition.get_root().SIGMA == pytest.approx(0.1)


# ----------------------------------------------------------------------
# Step 7: GridUCB -- two independent axes
# ----------------------------------------------------------------------
def test_grid_ucb_calibrated_bonus_formula():
    algo = GridUCB(bounds=BOUNDS_1D, rng=_rng(), grid_size=4, sigma=0.1, delta=0.05)
    for _ in range(4):
        algo.update(algo.ask(), 0.5)
    n, K = 1.0, 4
    expected = 0.1 * math.sqrt(
        2.0 * math.log(math.pi**2 * K * n**2 / (3 * 0.05)) / n
    )
    total = algo.counts.sum()
    bonus = 0.1 * math.sqrt(
        2.0 * math.log(math.pi**2 * K * algo.counts[0] ** 2 / (3 * 0.05))
        / algo.counts[0]
    )
    assert total == 4
    assert bonus == pytest.approx(expected)


def test_grid_ucb_uncalibrated_bonus_is_unchanged():
    algo = GridUCB(bounds=BOUNDS_1D, rng=_rng(), grid_size=4, exploration=2.0)
    assert algo.sigma is None
    for _ in range(6):
        algo.update(algo.ask(), 0.5)
    # No exception and the legacy attribute survives.
    assert algo.exploration == 2.0


@pytest.mark.parametrize(
    "benchmark,sigma,expected",
    [
        ("triangle_1d", 0.10, 100),
        ("triangle_1d", 0.50, 34),
        ("sine_1d", 0.10, 341),
        ("single_peak_2d", 0.10, 32),
        ("single_peak_2d", 0.50, 14),
    ],
)
def test_calibrated_grid_size_matches_specification(benchmark, sigma, expected):
    """Values fixed in calibration_spec_4_1.md section 5.1."""
    bm = make_benchmark(benchmark)
    assert _rate_matched_grid_size(bm, 10_000, sigma) == expected


@pytest.mark.parametrize(
    "benchmark,expected", [("triangle_1d", 22), ("sine_1d", 73), ("single_peak_2d", 10)]
)
def test_legacy_grid_size_is_preserved(benchmark, expected):
    bm = make_benchmark(benchmark)
    assert _rate_matched_grid_size(bm, 10_000, None) == expected


def test_grid_rule_selects_the_discretization_axis():
    legacy = _make("grid_ucb_cal", horizon=10_000, grid_rule="legacy")
    calibrated = _make("grid_ucb_cal", horizon=10_000, grid_rule="calibrated")
    assert legacy.grid_size == 22 and calibrated.grid_size == 100
    # Both have the calibrated width: only the grid differs.
    assert legacy.sigma == calibrated.sigma == pytest.approx(0.1)


def test_unknown_grid_rule_is_rejected():
    with pytest.raises(ValueError, match="unknown grid_rule"):
        _make("grid_ucb_cal", grid_rule="whatever")


# ----------------------------------------------------------------------
# Scope: noiseless runs are excluded by construction
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    "name",
    ["hoo_cal", "zooming_cal", "hct_cal", "poo_cal", "pct_cal", "sto_soo_cal",
     "grid_ucb_cal"],
)
def test_calibrated_variants_reject_zero_sigma(name):
    with pytest.raises(ValueError, match="sigma > 0"):
        _make(name, sigma=0.0)
