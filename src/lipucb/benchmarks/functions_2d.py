from __future__ import annotations

from typing import Sequence

import numpy as np

from lipucb.benchmarks.base import Benchmark


class SinglePeak2D(Benchmark):
    """Two-dimensional single peak reward on [0, 1]^2."""

    def __init__(self) -> None:
        super().__init__(
            name="single_peak_2d",
            dimension=2,
            bounds=((0.0, 1.0), (0.0, 1.0)),
            lipschitz_constant=1.0,
        )
        self._optimum = np.array([0.3, 0.7], dtype=float)

    def evaluate(self, x: Sequence[float] | np.ndarray) -> float:
        point = self.check_in_domain(x)
        return float(max(0.0, 1.0 - np.linalg.norm(point - self._optimum)))

    @property
    def optimum(self) -> np.ndarray:
        return self._optimum.copy()

    @property
    def optimum_value(self) -> float:
        return 1.0


class MultiPeak2D(Benchmark):
    """Two-dimensional multimodal reward on [0, 1]^2."""

    def __init__(self) -> None:
        super().__init__(
            name="multi_peak_2d",
            dimension=2,
            bounds=((0.0, 1.0), (0.0, 1.0)),
            lipschitz_constant=1.0,
        )
        self.centers = np.array(
            [
                [0.25, 0.25],
                [0.75, 0.7],
                [0.4, 0.85],
            ],
            dtype=float,
        )

    def evaluate(self, x: Sequence[float] | np.ndarray) -> float:
        point = self.check_in_domain(x)
        distances = np.linalg.norm(self.centers - point, axis=1)
        return float(max(0.0, 1.0 - np.min(distances)))

    @property
    def optimum(self) -> np.ndarray:
        return self.centers[0].copy()

    @property
    def optimum_value(self) -> float:
        return 1.0


class SinglePeak2DMid(Benchmark):
    """Range-compressed single peak for the hard-Bernoulli stress test.

    f(x) = 0.25 + 0.5 * max(0, 1 - ||x - (0.3, 0.7)||), so f maps into
    [0.25, 0.75] with f* = 0.75 and L = 0.5. Under Bernoulli observations
    Y ~ Bernoulli(f(x)) the conditional variance AT THE OPTIMUM is
    0.75 * 0.25 = 0.1875, unlike the original benchmarks whose f* = 1 makes
    the Bernoulli noise vanish near the maximizer. This removes the
    variance-collapse confound from the Bernoulli experiments.
    """

    def __init__(self) -> None:
        super().__init__(
            name="single_peak_2d_mid",
            dimension=2,
            bounds=((0.0, 1.0), (0.0, 1.0)),
            lipschitz_constant=0.5,
        )
        self._optimum = np.array([0.3, 0.7], dtype=float)

    def evaluate(self, x: Sequence[float] | np.ndarray) -> float:
        point = self.check_in_domain(x)
        base = max(0.0, 1.0 - float(np.linalg.norm(point - self._optimum)))
        return 0.25 + 0.5 * base

    @property
    def optimum(self) -> np.ndarray:
        return self._optimum.copy()

    @property
    def optimum_value(self) -> float:
        return 0.75
