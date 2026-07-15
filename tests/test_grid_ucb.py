import numpy as np

from lipucb.algorithms import GridUCB


def test_grid_ucb_tracks_updates_for_pulled_grid_arm() -> None:
    algorithm = GridUCB(
        bounds=((0.0, 1.0),),
        rng=np.random.default_rng(0),
        grid_size=3,
        exploration=1.0,
    )

    x = algorithm.pull(1)
    np.testing.assert_allclose(x, [0.0])
    algorithm.receive_reward(1, 0.7)

    assert algorithm.counts.tolist() == [1, 0, 0]
    np.testing.assert_allclose(algorithm.sums, [0.7, 0.0, 0.0])
    assert len(algorithm.observations) == 1


def test_grid_ucb_pulls_each_grid_point_once_initially() -> None:
    algorithm = GridUCB(
        bounds=((0.0, 1.0),),
        rng=np.random.default_rng(0),
        grid_size=3,
        exploration=1.0,
    )

    pulled = []
    for t in range(1, 4):
        x = algorithm.pull(t)
        pulled.append(x.tolist())
        algorithm.receive_reward(t, 0.0)

    assert pulled == [[0.0], [0.5], [1.0]]


def test_grid_ucb_can_randomize_initial_grid_order_with_seed() -> None:
    algorithm = GridUCB(
        bounds=((0.0, 1.0),),
        rng=np.random.default_rng(0),
        grid_size=3,
        exploration=1.0,
        random_initialization=True,
    )

    x = algorithm.pull(1)

    np.testing.assert_allclose(x, [1.0])
