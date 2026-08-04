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


class TwoPeak1D(Benchmark):
    """Two-peak separation benchmark for the pruning/commit failure study.

    f(x) = max(1.0 - |x - 0.3|, 0.85 - |x - 0.7|): a global peak of height
    1.0 at x = 0.3 and a decoy peak of height 0.85 at x = 0.7 (gap 0.15),
    both with slope 1, so L = 1 and f maps into [0.55, 1]. Plug-in
    repeated-sampling PS can prune the global peak's interval (or commit to
    the decoy) after an unlucky averaged evaluation, which is irreversible
    in GG's Algorithm 1; LiP-UCB's validity-preserving envelopes exclude the
    optimum with probability at most delta.
    """

    def __init__(self) -> None:
        super().__init__(
            name="two_peak_1d",
            dimension=1,
            bounds=((0.0, 1.0),),
            lipschitz_constant=1.0,
        )

    def evaluate(self, x: Sequence[float] | np.ndarray) -> float:
        point = self.check_in_domain(x)
        v = float(point[0])
        return max(1.0 - abs(v - 0.3), 0.85 - abs(v - 0.7))

    @property
    def optimum(self) -> np.ndarray:
        return np.array([0.3], dtype=float)

    @property
    def optimum_value(self) -> float:
        return 1.0
