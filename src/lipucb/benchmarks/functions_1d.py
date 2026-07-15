from __future__ import annotations

from typing import Sequence

import numpy as np

from lipucb.benchmarks.base import Benchmark


class Triangle1D(Benchmark):
    """One-dimensional triangular reward with peak at x*=0.3."""

    def __init__(self) -> None:
        super().__init__(
            name="triangle_1d",
            dimension=1,
            bounds=((0.0, 1.0),),
            lipschitz_constant=1.0,
        )

    def evaluate(self, x: Sequence[float] | np.ndarray) -> float:
        point = self.check_in_domain(x)
        return float(1.0 - abs(point[0] - 0.3))

    @property
    def optimum(self) -> np.ndarray:
        return np.array([0.3], dtype=float)

    @property
    def optimum_value(self) -> float:
        return 1.0


class Sine1D(Benchmark):
    """Smooth multimodal one-dimensional reward on [0, 1]."""

    def __init__(self) -> None:
        super().__init__(
            name="sine_1d",
            dimension=1,
            bounds=((0.0, 1.0),),
            lipschitz_constant=2.0 * np.pi,
        )

    def evaluate(self, x: Sequence[float] | np.ndarray) -> float:
        point = self.check_in_domain(x)
        return float(0.5 + 0.5 * np.sin(4.0 * np.pi * point[0]))

    @property
    def optimum(self) -> np.ndarray:
        return np.array([0.125], dtype=float)

    @property
    def optimum_value(self) -> float:
        return 1.0
