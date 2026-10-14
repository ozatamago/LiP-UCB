"""Protect the separation between generated noise and confidence bounds."""

import importlib.util
import math
from pathlib import Path

import pytest


def _load_experiment():
    path = Path(__file__).resolve().parents[1] / "scripts/probe_calibration_production.py"
    spec = importlib.util.spec_from_file_location("production_calibration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_bounded_noise_uses_valid_bound_for_every_comparator():
    experiment = _load_experiment()
    for label, algorithm, extra in experiment.CALIBRATED:
        cfg = experiment.make_run_config(
            ("e1", label, algorithm, extra, "triangle_1d", "bounded_zero_mean", 0))
        assert cfg.noise_sigma == 0.1
        assert cfg.algo_sigma == 0.15
        tau = cfg.noise_sigma
        assert cfg.algo_sigma**2 >= 2 * tau**2
        for lam in (-10, -1, 1, 10):
            mgf = (2 * math.exp(-lam * tau) + math.exp(2 * lam * tau)) / 3
            assert mgf <= math.exp(lam**2 * cfg.algo_sigma**2 / 2)


@pytest.mark.parametrize("noise,sigma", [
    ("gaussian", 0.1), ("rademacher", 0.1), ("uniform", 0.1), ("bernoulli", 0.5),
])
def test_other_observation_models_keep_their_settings(noise, sigma):
    experiment = _load_experiment()
    cfg = experiment.make_run_config(
        ("e1", "LiP-UCB", "lip_ucb_faithful", {}, "triangle_1d", noise, 0))
    assert cfg.noise_sigma == sigma
    assert cfg.algo_sigma == sigma
    assert cfg.beta_coefficient is None
    assert cfg.confidence_rule is None
