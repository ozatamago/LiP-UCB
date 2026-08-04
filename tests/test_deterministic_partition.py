"""Tests for DeterministicBinaryPartition and global-RNG reproducibility."""

from __future__ import annotations

import math

import numpy as np

from lipucb.algorithms.deterministic_partition import DeterministicBinaryPartition
from lipucb.algorithms.pyxab_hoo import PyXABHOO
from lipucb.experiment.runner import SingleRunConfig, run_single


def _expand_all(partition, depth: int) -> None:
    for h in range(depth):
        layer = list(partition.node_list[h])
        for node in layer:
            partition.make_children(node, newlayer=(len(partition.node_list) <= h + 1))


def _diam(node) -> float:
    return math.sqrt(sum((hi - lo) ** 2 for lo, hi in node.get_domain()))


def test_diameter_bound_2d() -> None:
    """Longest-side splitting guarantees diam(h) <= 2 sqrt(d) 2^(-h/d)."""
    p = DeterministicBinaryPartition(domain=[[0.0, 1.0], [0.0, 1.0]])
    _expand_all(p, 8)
    d = 2
    for h, layer in enumerate(p.node_list):
        bound = 2.0 * math.sqrt(d) * 2.0 ** (-h / d)
        for node in layer:
            assert _diam(node) <= bound + 1e-12, (h, node.get_domain())


def test_split_is_deterministic_under_global_rng() -> None:
    """Tree structure must not depend on the global numpy RNG state."""
    domains = []
    for seed in (0, 1, 12345):
        np.random.seed(seed)
        p = DeterministicBinaryPartition(domain=[[0.0, 1.0], [0.0, 1.0]])
        _expand_all(p, 5)
        domains.append([node.get_domain() for layer in p.node_list for node in layer])
    assert domains[0] == domains[1] == domains[2]


def test_hoo_with_deterministic_partition_is_reproducible() -> None:
    f = lambda x: float(1.0 - np.linalg.norm(np.asarray(x) - np.array([0.3, 0.7])))
    trajectories = []
    for seed in (0, 999):
        np.random.seed(seed)  # would change default BinaryPartition trees
        algo = PyXABHOO(
            bounds=((0.0, 1.0), (0.0, 1.0)),
            rng=np.random.default_rng(0),
            horizon=30,
            nu=1.0,
            rho=0.5,
            partition=DeterministicBinaryPartition,
        )
        xs = []
        for t in range(1, 31):
            x = algo.pull(t)
            xs.append(tuple(x))
            algo.receive_reward(t, f(x))
        trajectories.append(xs)
    assert trajectories[0] == trajectories[1]


def test_run_single_hoo_is_now_reproducible() -> None:
    """Regression: before global-RNG seeding, two runs with the same seed
    produced different HOO trajectories (verified on PyXAB 0.3.0)."""
    config = SingleRunConfig(
        algorithm="hoo",
        benchmark="single_peak_2d",
        noise="gaussian",
        horizon=25,
        seed=7,
        output_dir=None,
    )
    r1 = run_single(config)
    r2 = run_single(config)
    assert r1["history"]["x"] == r2["history"]["x"]
    assert r1["history"]["reward"] == r2["history"]["reward"]


def test_run_single_seed_global_rng_recorded() -> None:
    config = SingleRunConfig(
        algorithm="random",
        benchmark="triangle_1d",
        noise="gaussian",
        horizon=5,
        seed=3,
        output_dir=None,
    )
    result = run_single(config)
    assert result["config"]["seed_global_rng"] is True
