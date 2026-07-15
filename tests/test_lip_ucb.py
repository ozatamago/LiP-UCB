import math

import numpy as np
import pytest

from lipucb.algorithms import SparseMultiscaleLiPUCB
from lipucb.experiment.registry import make_algorithm, make_benchmark
from lipucb.runner import SingleRunConfig, run_single


def make_lip_ucb(**kwargs) -> SparseMultiscaleLiPUCB:
    params = {
        "bounds": ((0.0, 1.0),),
        "rng": np.random.default_rng(0),
        "lipschitz_constant": 1.0,
        "sigma": 0.1,
        "delta": 0.05,
        "max_depth": 3,
        "split_threshold": 1.0,
        "min_samples_split": 2,
        "lazy_tolerance": 1.0e-10,
        "split_margin": 1.0,
    }
    params.update(kwargs)
    return SparseMultiscaleLiPUCB(**params)


def test_path_update_updates_only_selected_root_to_leaf_path() -> None:
    algorithm = make_lip_ucb(max_depth=0)

    x = algorithm.pull(1)
    algorithm.receive_reward(1, 0.7)

    np.testing.assert_allclose(x, [0.5])
    assert algorithm.root.n == 1
    assert algorithm.root.reward_sum == pytest.approx(0.7)
    assert algorithm.root.mean == pytest.approx(0.7)
    assert algorithm.active_nodes == [algorithm.root]
    assert len(algorithm.observations) == 1


def test_cell_split_uses_longest_side_binary_split() -> None:
    algorithm = make_lip_ucb(sigma=0.0, max_depth=3)

    algorithm.pull(1)
    algorithm.receive_reward(1, 1.0)

    assert not algorithm.root.is_leaf
    assert len(algorithm.root.children) == 2
    left, right = algorithm.root.children
    np.testing.assert_allclose(left.lower, [0.0])
    np.testing.assert_allclose(left.upper, [0.5])
    np.testing.assert_allclose(left.center, [0.25])
    np.testing.assert_allclose(right.lower, [0.5])
    np.testing.assert_allclose(right.upper, [1.0])
    np.testing.assert_allclose(right.center, [0.75])
    assert left.n == 0
    assert right.n == 0


def test_confidence_radius_matches_active_cell_schedule() -> None:
    algorithm = make_lip_ucb(sigma=0.1, delta=0.05)
    node = algorithm.root
    node.n = 4
    algorithm.active_nodes = [node]

    gamma = algorithm._confidence_radius(node, t=3)
    expected = 0.1 * math.sqrt(2.0 * math.log(2.0 * 1 * (3 + 1) ** 2 / 0.05) / 4)

    assert gamma == pytest.approx(expected)


def test_priority_queue_selects_best_lazy_recomputed_leaf() -> None:
    algorithm = make_lip_ucb(sigma=0.0, max_depth=3)

    algorithm.pull(1)
    algorithm.receive_reward(1, 1.0)
    x = algorithm.pull(2)

    np.testing.assert_allclose(x, [0.25])


def test_lip_ucb_is_deterministic_with_fixed_rewards() -> None:
    def rollout() -> list[list[float]]:
        algorithm = make_lip_ucb(sigma=0.0, max_depth=4)
        points = []
        for t in range(1, 8):
            x = algorithm.pull(t)
            reward = 1.0 - abs(float(x[0]) - 0.3)
            algorithm.receive_reward(t, reward)
            points.append(x.tolist())
        return points

    assert rollout() == rollout()


def test_lip_ucb_can_randomize_first_point_with_seed() -> None:
    algorithm = make_lip_ucb(random_initialization=True, max_depth=0)

    x = algorithm.pull(1)

    np.testing.assert_allclose(x, [0.6369616873214543])


def test_registry_creates_lip_ucb_with_benchmark_lipschitz_constant() -> None:
    benchmark = make_benchmark("triangle_1d")
    algorithm = make_algorithm(
        "lip_ucb",
        benchmark,
        np.random.default_rng(0),
        params={"sigma": 0.1},
    )

    assert isinstance(algorithm, SparseMultiscaleLiPUCB)
    assert algorithm.lipschitz_constant == pytest.approx(benchmark.lipschitz_constant)


def test_runner_smoke_test_for_lip_ucb() -> None:
    result = run_single(
        SingleRunConfig(
            algorithm="lip_ucb",
            benchmark="triangle_1d",
            noise="none",
            horizon=10,
            seed=0,
            output_dir=None,
            max_depth=4,
            min_samples_split=1,
        )
    )

    assert len(result["history"]["x"]) == 10
    assert result["summary"]["final_cumulative_regret"] >= 0.0
