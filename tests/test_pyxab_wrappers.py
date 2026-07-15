import pytest


pytest.importorskip("PyXAB")

import numpy as np  # noqa: E402

from lipucb.algorithms import (  # noqa: E402
    PyXABDOO,
    PyXABHCT,
    PyXABHOO,
    PyXABPCT,
    PyXABPOO,
    PyXABSOO,
    PyXABStoSOO,
    PyXABZooming,
)
from lipucb.runner import SingleRunConfig, run_single  # noqa: E402


def test_pyxab_hoo_wrapper_uses_common_interface() -> None:
    algorithm = PyXABHOO(
        bounds=((0.0, 1.0),),
        rng=np.random.default_rng(0),
        horizon=10,
    )

    x = algorithm.pull(1)
    algorithm.receive_reward(1, 0.5)

    assert x.shape == (1,)
    assert len(algorithm.observations) == 1


def test_pyxab_zooming_wrapper_uses_common_interface() -> None:
    algorithm = PyXABZooming(
        bounds=((0.0, 1.0),),
        rng=np.random.default_rng(0),
    )

    x = algorithm.pull(1)
    algorithm.receive_reward(1, 0.5)

    assert x.shape == (1,)
    assert len(algorithm.observations) == 1


@pytest.mark.parametrize(
    ("wrapper", "kwargs"),
    [
        (PyXABSOO, {"horizon": 10}),
        (PyXABDOO, {"horizon": 10}),
        (PyXABStoSOO, {"horizon": 10}),
        (PyXABHCT, {}),
        (PyXABPCT, {"horizon": 10}),
        (PyXABPOO, {"horizon": 10}),
    ],
)
def test_extra_pyxab_wrappers_use_common_interface(wrapper, kwargs) -> None:
    algorithm = wrapper(
        bounds=((0.0, 1.0),),
        rng=np.random.default_rng(0),
        **kwargs,
    )

    x = algorithm.pull(1)
    algorithm.receive_reward(1, 0.5)

    assert x.shape == (1,)
    assert len(algorithm.observations) == 1


@pytest.mark.parametrize("algorithm", ["soo", "doo", "sto_soo", "stosoo", "hct", "pct", "poo"])
def test_extra_pyxab_baselines_run_through_runner(algorithm: str) -> None:
    result = run_single(
        SingleRunConfig(
            algorithm=algorithm,
            benchmark="triangle_1d",
            noise="none",
            horizon=10,
            seed=0,
            output_dir=None,
        )
    )

    assert len(result["history"]["x"]) == 10
    assert result["summary"]["final_cumulative_regret"] >= 0.0
