from __future__ import annotations

from typing import Sequence

import numpy as np

from lipucb.benchmarks.base import Benchmark


class GaussianBump2D(Benchmark):
    """Smooth two-dimensional bump for visualization-only experiments."""

    def __init__(
        self,
        center: Sequence[float] | np.ndarray = (0.5, 0.5),
        width: float = 0.12,
    ) -> None:
        if width <= 0:
            raise ValueError("width must be positive")

        self._optimum = np.asarray(center, dtype=float)
        if self._optimum.shape != (2,):
            raise ValueError("center must have shape (2,)")
        if np.any(self._optimum < 0.0) or np.any(self._optimum > 1.0):
            raise ValueError("center must lie inside [0, 1]^2")

        self.width = float(width)
        super().__init__(
            name="gaussian_bump_2d",
            dimension=2,
            bounds=((0.0, 1.0), (0.0, 1.0)),
            lipschitz_constant=float(np.exp(-0.5) / self.width),
        )

    def evaluate(self, x: Sequence[float] | np.ndarray) -> float:
        point = self.check_in_domain(x)
        squared_distance = float(np.sum((point - self._optimum) ** 2))
        return float(np.exp(-squared_distance / (2.0 * self.width**2)))

    @property
    def optimum(self) -> np.ndarray:
        return self._optimum.copy()

    @property
    def optimum_value(self) -> float:
        return 1.0
