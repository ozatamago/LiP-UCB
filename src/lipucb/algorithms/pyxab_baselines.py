from __future__ import annotations

from typing import Any

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm


class _PyXABAlgorithm(BanditAlgorithm):
    """Common adapter for PyXAB algorithms with pull/receive_reward methods."""

    def _set_algo(self, algo: Any) -> None:
        self._algo = algo

    def ask(self) -> np.ndarray:
        t = len(self.observations) + 1
        return np.asarray(self._algo.pull(t), dtype=float)

    def receive_reward(self, t: int, reward: float) -> None:
        if self._last_point is None:
            raise RuntimeError("receive_reward called before pull")
        self._algo.receive_reward(t, float(reward))
        self.update(self._last_point, reward)
        self._last_point = None


class PyXABSOO(_PyXABAlgorithm):
    """Thin wrapper around PyXAB's SOO implementation."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        horizon: int,
        h_max: int = 100,
        partition: type | None = None,
    ) -> None:
        try:
            from PyXAB.algos.SOO import SOO
        except ImportError as exc:
            raise ImportError("PyXAB is required to use the SOO baseline") from exc

        super().__init__(name="soo", bounds=bounds, rng=rng)
        domain = [[low, high] for low, high in bounds]
        extra = {} if partition is None else {"partition": partition}
        self._set_algo(SOO(n=horizon, h_max=h_max, domain=domain, **extra))


class PyXABDOO(_PyXABAlgorithm):
    """Thin wrapper around PyXAB's DOO implementation."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        horizon: int,
        partition: type | None = None,
    ) -> None:
        try:
            from PyXAB.algos.DOO import DOO
        except ImportError as exc:
            raise ImportError("PyXAB is required to use the DOO baseline") from exc

        super().__init__(name="doo", bounds=bounds, rng=rng)
        domain = [[low, high] for low, high in bounds]
        extra = {} if partition is None else {"partition": partition}
        self._set_algo(DOO(n=horizon, domain=domain, **extra))


class PyXABStoSOO(_PyXABAlgorithm):
    """Thin wrapper around PyXAB's StoSOO implementation."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        horizon: int,
        k: int | None = None,
        h_max: int = 100,
        delta: float | None = None,
        partition: type | None = None,
    ) -> None:
        try:
            from PyXAB.algos.StoSOO import StoSOO
        except ImportError as exc:
            raise ImportError("PyXAB is required to use the StoSOO baseline") from exc

        super().__init__(name="stosoo", bounds=bounds, rng=rng)
        domain = [[low, high] for low, high in bounds]
        extra = {} if partition is None else {"partition": partition}
        self._set_algo(
            StoSOO(n=horizon, k=k, h_max=h_max, delta=delta, domain=domain, **extra)
        )


class PyXABHCT(_PyXABAlgorithm):
    """Thin wrapper around PyXAB's HCT implementation."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        nu: float = 1.0,
        rho: float = 0.5,
        c: float = 0.1,
        delta: float = 0.01,
        partition: type | None = None,
    ) -> None:
        try:
            from PyXAB.algos.HCT import HCT
        except ImportError as exc:
            raise ImportError("PyXAB is required to use the HCT baseline") from exc

        super().__init__(name="hct", bounds=bounds, rng=rng)
        domain = [[low, high] for low, high in bounds]
        extra = {} if partition is None else {"partition": partition}
        self._set_algo(HCT(nu=nu, rho=rho, c=c, delta=delta, domain=domain, **extra))


class PyXABPCT(_PyXABAlgorithm):
    """Thin wrapper around PyXAB's PCT implementation."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        horizon: int,
        numax: float = 1.0,
        rhomax: float = 0.9,
        partition: type | None = None,
    ) -> None:
        try:
            from PyXAB.algos.PCT import PCT
        except ImportError as exc:
            raise ImportError("PyXAB is required to use the PCT baseline") from exc

        super().__init__(name="pct", bounds=bounds, rng=rng)
        domain = [[low, high] for low, high in bounds]
        extra = {} if partition is None else {"partition": partition}
        self._set_algo(
            PCT(numax=numax, rhomax=rhomax, rounds=horizon, domain=domain, **extra)
        )


class PyXABPOO(_PyXABAlgorithm):
    """Thin wrapper around PyXAB's POO implementation using HCT as base algo."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        horizon: int,
        numax: float = 1.0,
        rhomax: float = 0.9,
        partition: type | None = None,
    ) -> None:
        try:
            from PyXAB.algos.HCT import HCT
            from PyXAB.algos.POO import POO
        except ImportError as exc:
            raise ImportError("PyXAB is required to use the POO baseline") from exc

        super().__init__(name="poo", bounds=bounds, rng=rng)
        domain = [[low, high] for low, high in bounds]
        self._set_algo(
            POO(
                numax=numax,
                rhomax=rhomax,
                rounds=horizon,
                domain=domain,
                algo=HCT,
                **({} if partition is None else {"partition": partition}),
            )
        )
