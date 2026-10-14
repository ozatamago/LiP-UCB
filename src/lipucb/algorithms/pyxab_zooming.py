from __future__ import annotations

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm


class PyXABZooming(BanditAlgorithm):
    """Thin wrapper around PyXAB's Zooming implementation."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        nu: float = 1.0,
        rho: float = 0.9,
        random_initialization: bool = False,
        partition: type | None = None,
        sigma: float | None = None,
    ) -> None:
        try:
            from PyXAB.algos.Zooming import Zooming, point
        except ImportError as exc:
            raise ImportError("PyXAB is required to use the Zooming baseline") from exc

        super().__init__(name="zooming", bounds=bounds, rng=rng)
        domain = [[low, high] for low, high in bounds]
        extra = {} if partition is None else {"partition": partition}
        if sigma is None:
            self._algo = Zooming(nu=nu, rho=rho, domain=domain, **extra)
        else:
            # Rescales BOTH uses of the confidence radius: the selection score
            # (overridden pull) and the expansion test (via nu / sigma).
            from lipucb.algorithms.calibrated_baselines import CalibratedZooming

            self.sigma = float(sigma)
            self.nu_geometric = float(nu)
            self._algo = CalibratedZooming(
                nu=nu, rho=rho, domain=domain, sigma=self.sigma, **extra
            )
        if random_initialization:
            self._randomize_initial_active_points(point)

    def _randomize_initial_active_points(self, point_class) -> None:
        nodes = list(self._algo.active_points.values())
        self._algo.active_points = {}
        self._algo.pulled_times = {}
        self._algo.average_rewards = {}
        for node in nodes:
            domain = node.get_domain()
            lower = np.array([low for low, _ in domain], dtype=float)
            upper = np.array([high for _, high in domain], dtype=float)
            arm = point_class(self.rng.uniform(lower, upper).tolist())
            self._algo.active_points[arm] = node
            self._algo.pulled_times[arm] = 0
            self._algo.average_rewards[arm] = 0

    def ask(self) -> np.ndarray:
        t = len(self.observations) + 1
        return np.asarray(self._algo.pull(t), dtype=float)

    def receive_reward(self, t: int, reward: float) -> None:
        if self._last_point is None:
            raise RuntimeError("receive_reward called before pull")
        self._algo.receive_reward(t, float(reward))
        self.update(self._last_point, reward)
        self._last_point = None
