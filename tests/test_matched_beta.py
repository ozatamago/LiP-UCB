"""The matched-beta protocol: every method at the same exploration level.

Comparing methods at their own theoretical constants compares the
conservativeness of their analyses as much as the algorithms. Srinivas et al.
(2010) run GP-UCB at ``beta_t = C log(t+1)`` with ``C`` from cross-validation,
noting they "did not optimize constants" in the bound. These tests pin the
properties that make such a comparison meaningful here.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from lipucb.experiment.registry import make_algorithm, make_benchmark
from lipucb.experiment.runner import SingleRunConfig, run_single


def _params(**extra):
    base = dict(horizon=200, sigma=0.1, delta=0.05)
    base.update(extra)
    return base


def test_hoo_default_width_is_unchanged_by_the_new_parameter() -> None:
    """Omitting the coefficient must reproduce HOO's own sigma sqrt(2 log T/n)."""
    benchmark = make_benchmark("triangle_1d")
    trajectories = []
    for params in (_params(), _params(confidence_coefficient_hoo=None)):
        rng = np.random.default_rng(0)
        algo = make_algorithm("hoo_cal", benchmark, rng, params)
        noise = np.random.default_rng(1)
        points = []
        for t in range(1, 60):
            x = algo.pull(t)
            points.append(float(x[0]))
            algo.receive_reward(t, benchmark.evaluate(x) + 0.1 * noise.normal())
        trajectories.append(points)
    assert trajectories[0] == trajectories[1]


def test_hoo_matched_beta_changes_the_trajectory() -> None:
    """A silent no-op would make the whole protocol vacuous."""
    benchmark = make_benchmark("triangle_1d")
    trajectories = []
    for coefficient in (None, 0.05):
        rng = np.random.default_rng(0)
        algo = make_algorithm(
            "hoo_cal", benchmark, rng,
            _params(confidence_coefficient_hoo=coefficient))
        noise = np.random.default_rng(1)
        points = []
        for t in range(1, 60):
            x = algo.pull(t)
            points.append(float(x[0]))
            algo.receive_reward(t, benchmark.evaluate(x) + 0.1 * noise.normal())
        trajectories.append(points)
    assert trajectories[0] != trajectories[1]


def test_hoo_beta_is_exactly_c_log_t_plus_one() -> None:
    """The width must be sigma sqrt(2 C log(t+1) / n), not C times HOO's own."""
    from lipucb.algorithms.calibrated_baselines import _hoo_beta

    state = {"coefficient": 2.5, "t": 99}
    assert _hoo_beta(state, rounds=10_000) == pytest.approx(
        2.5 * math.log(100.0))
    assert _hoo_beta({"coefficient": None, "t": 99}, rounds=10_000) == (
        pytest.approx(math.log(10_000)))


def test_tree_methods_refuse_a_matched_beta() -> None:
    """Zooming/HCT/StoSOO compare the width against nu rho^depth to split, so
    a matched beta would also change their partition. Refuse rather than
    silently run a different experiment."""
    benchmark = make_benchmark("triangle_1d")
    for name in ("zooming_cal", "hct_cal", "sto_soo_cal"):
        with pytest.raises(ValueError, match="matched beta"):
            make_algorithm(name, benchmark, np.random.default_rng(0),
                           _params(confidence_coefficient_hoo=0.5))


def test_matched_beta_is_recorded_in_the_manifest(tmp_path) -> None:
    result = run_single(SingleRunConfig(
        benchmark="triangle_1d", noise="gaussian", horizon=50, seed=0,
        noise_sigma=0.1, algo_sigma=0.1, delta=0.05, output_dir=str(tmp_path),
        algorithm="hoo_cal", confidence_coefficient_hoo=0.5))
    assert result["config"]["confidence_coefficient_hoo"] == 0.5
    manifest = json.loads(
        Path(result["summary"]["manifest_path"]).read_text())
    assert manifest["algorithm"]["resolved"]["beta_coefficient"] == 0.5
    # The filename must distinguish a matched-beta run from an "as analysed"
    # one, or two different experiments land on the same path.
    assert "_Ch0p5" in Path(result["summary"]["output_path"]).name


def test_base_class_tuned_beta_matches_the_tight_confidence_variant() -> None:
    """The same rule, now available to every ablation.

    beta_t = C log(t+1) lived only in the confidence-budget variant, so the
    multiscale and propagation ablations could only be run at their own
    theoretical constants -- which differ between variants, because removing
    a scale changes S_M. Moving the rule to the base class is what makes a
    matched-exploration comparison possible across the family; this checks
    the move did not change the rule.
    """
    benchmark = make_benchmark("triangle_peak08")
    paths = []
    for params in (dict(beta_coefficient=0.5),
                   dict(confidence_rule="tuned", confidence_coefficient=0.5)):
        name = ("lip_ucb_faithful" if "beta_coefficient" in params
                else "lip_ucb_tight_confidence")
        algo = make_algorithm(name, benchmark, np.random.default_rng(0),
                              _params(tie_break="random", **params))
        rng = np.random.default_rng(3)
        pts = []
        for t in range(1, 80):
            x = algo.pull(t)
            pts.append(float(x[0]))
            algo.receive_reward(t, benchmark.evaluate(x) + 0.1 * rng.normal())
        paths.append(pts)
    assert paths[0] == paths[1]


def test_base_class_beta_coefficient_must_be_positive() -> None:
    with pytest.raises(ValueError, match="beta_coefficient must be positive"):
        make_algorithm("lip_ucb_faithful", make_benchmark("triangle_peak08"),
                       np.random.default_rng(0), _params(beta_coefficient=0.0))
