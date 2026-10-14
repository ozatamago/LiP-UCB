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


class Ridge2D(Benchmark):
    """Two-dimensional ridge: the first instance with a large near-optimality
    dimension.

    ``f(x, y) = 0.8 - |x - 1/2|``, constant in ``y``. The 2eps-optimal set is
    a strip of width ``4 eps`` across the whole square, so its
    ``eps/(8L)``-packing number grows like ``1/eps`` and
    ``d_near = 1`` -- against ``0`` to ``0.5`` for every other instance in the
    suite, and ``0.04`` to ``0.20`` for the other two-dimensional ones.

    Why it is needed: the theorem's rate is
    ``T^((d_near + 1)/(d_near + 2))``, which is ``T^(1/2)`` at
    ``d_near = 0`` and ``T^(2/3)`` here. Every instance run so far sits at the
    easy end, so the input-dimension form of the bound has never been
    exercised. A large input dimension does not by itself make a problem
    hard; a large near-optimality dimension does.

    The maximum is attained along the whole segment ``x = 1/2``, and ``f* =
    0.8`` keeps it off the envelope's ceiling of 1, where the selection rule
    would degenerate to tie-breaking.
    """

    def __init__(self) -> None:
        super().__init__(
            name="ridge_2d",
            dimension=2,
            bounds=((0.0, 1.0), (0.0, 1.0)),
            lipschitz_constant=1.0,
        )

    def evaluate(self, x: Sequence[float] | np.ndarray) -> float:
        point = self.check_in_domain(x)
        return float(0.8 - abs(point[0] - 0.5))

    @property
    def optimum(self) -> np.ndarray:
        return np.array([0.5, 0.5], dtype=float)

    @property
    def optimum_value(self) -> float:
        return 0.8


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
