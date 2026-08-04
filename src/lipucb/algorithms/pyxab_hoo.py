from __future__ import annotations

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm


class PyXABHOO(BanditAlgorithm):
    """Thin wrapper around PyXAB's truncated HOO implementation."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        horizon: int,
        nu: float = 1.0,
        rho: float = 0.5,
        partition: type | None = None,
        fast: bool = False,
    ) -> None:
        try:
            from PyXAB.algos.HOO import T_HOO
        except ImportError as exc:
            raise ImportError("PyXAB is required to use the HOO baseline") from exc

        super().__init__(name="hoo", bounds=bounds, rng=rng)
        domain = [[low, high] for low, high in bounds]
        extra = {} if partition is None else {"partition": partition}
        if fast:
            from lipucb.algorithms.pyxab_fast_hoo import FastTHOO

            self._algo = FastTHOO(nu=nu, rho=rho, rounds=horizon, domain=domain, **extra)
        else:
            self._algo = T_HOO(nu=nu, rho=rho, rounds=horizon, domain=domain, **extra)

    def ask(self) -> np.ndarray:
        t = len(self.observations) + 1
        return np.asarray(self._algo.pull(t), dtype=float)

    def receive_reward(self, t: int, reward: float) -> None:
        if self._last_point is None:
            raise RuntimeError("receive_reward called before pull")
        self._algo.receive_reward(t, float(reward))
        self.update(self._last_point, reward)
        self._last_point = None
