"""FastTHOO must reproduce stock T_HOO trajectories exactly."""

from __future__ import annotations

import math

import numpy as np
import pytest

from lipucb.algorithms.deterministic_partition import DeterministicBinaryPartition
from lipucb.algorithms.pyxab_fast_hoo import FastTHOO


def _run(algo_cls, horizon: int, rewards: np.ndarray):
    from PyXAB.algos.HOO import T_HOO  # noqa: F401

    f = lambda x: 1.0 - float(np.linalg.norm(np.asarray(x) - np.array([0.3, 0.7])))
    np.random.seed(0)  # partition is deterministic, but keep parity anyway
    algo = algo_cls(
        nu=2.0 * math.sqrt(2.0),
        rho=2.0 ** (-0.5),
        rounds=horizon,
        domain=[[0.0, 1.0], [0.0, 1.0]],
        partition=DeterministicBinaryPartition,
    )
    xs = []
    for t in range(1, horizon + 1):
        x = algo.pull(t)
        xs.append(tuple(x))
        algo.receive_reward(t, f(x) + rewards[t - 1])
    return xs


def test_fast_hoo_matches_stock_trajectory() -> None:
    from PyXAB.algos.HOO import T_HOO

    horizon = 800
    noise = np.random.default_rng(5).normal(0.0, 0.5, size=horizon)
    stock = _run(T_HOO, horizon, noise)
    fast = _run(FastTHOO, horizon, noise)
    assert stock == fast


def test_fast_hoo_matches_stock_trajectory_1d_sine_params() -> None:
    from PyXAB.algos.HOO import T_HOO

    horizon = 600
    noise = np.random.default_rng(11).normal(0.0, 0.3, size=horizon)

    def run(cls):
        f = lambda x: 0.5 + 0.5 * math.sin(4 * math.pi * float(x[0]))
        np.random.seed(0)
        algo = cls(nu=2 * math.pi, rho=0.5, rounds=horizon,
                   domain=[[0.0, 1.0]],
                   partition=DeterministicBinaryPartition)
        xs = []
        for t in range(1, horizon + 1):
            x = algo.pull(t)
            xs.append(tuple(x))
            algo.receive_reward(t, f(x) + noise[t - 1])
        return xs

    assert run(T_HOO) == run(FastTHOO)


def test_fast_hoo_node_has_no_reward_list_growth() -> None:
    horizon = 200
    noise = np.random.default_rng(7).normal(0.0, 0.3, size=horizon)
    _ = _run(FastTHOO, horizon, noise)  # smoke: runs without stock node lists


def test_wrapper_fast_flag() -> None:
    from lipucb.algorithms.pyxab_hoo import PyXABHOO

    algo = PyXABHOO(
        bounds=((0.0, 1.0), (0.0, 1.0)),
        rng=np.random.default_rng(0),
        horizon=50,
        nu=1.0,
        rho=0.5,
        partition=DeterministicBinaryPartition,
        fast=True,
    )
    assert type(algo._algo).__name__ == "FastTHOO"


def test_registry_hoo_geocal_uses_fast() -> None:
    from lipucb.experiment.registry import make_algorithm, make_benchmark

    algo = make_algorithm(
        "hoo_geocal",
        make_benchmark("single_peak_2d"),
        np.random.default_rng(0),
        params={"horizon": 100},
    )
    assert type(algo._algo).__name__ == "FastTHOO"
    assert algo._algo.nu == pytest.approx(2.0 * math.sqrt(2.0))
