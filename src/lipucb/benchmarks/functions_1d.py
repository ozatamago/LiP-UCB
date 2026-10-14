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


class TrianglePeak08(Benchmark):
    """Triangle with the maximum strictly below the envelope's ceiling.

    Every other benchmark has f* = 1, which coincides with the clipping in
    fbar_t = min{1, ...}. Validity then forces fbar_t(x*) = 1 for all t, so
    max fbar_t is identically 1 and the argmax never discriminates on value:
    the selection rule degenerates to tie-breaking. Any experiment about HOW
    the envelope is maximized -- exactly, on a grid, or to a tolerance --
    measures nothing on such an instance. Here f* = 0.8, so the maximum
    leaves the ceiling after a few rounds and the maximization is real.
    """

    def __init__(self) -> None:
        super().__init__(
            name="triangle_peak08",
            dimension=1,
            bounds=((0.0, 1.0),),
            lipschitz_constant=1.0,
        )

    def evaluate(self, x: Sequence[float] | np.ndarray) -> float:
        point = self.check_in_domain(x)
        return float(0.8 - abs(point[0] - 0.3))

    @property
    def optimum(self) -> np.ndarray:
        return np.array([0.3], dtype=float)

    @property
    def optimum_value(self) -> float:
        return 0.8


class SinePeak08(Benchmark):
    """Smooth multimodal reward with the maximum below the envelope ceiling.

    The pair to TrianglePeak08: f* = 0.8 < 1 for the same reason, but with a
    smooth maximum, so the 2eps-optimal set has width proportional to
    sqrt(eps) and the near-optimality dimension is 1/2 rather than 0. The two
    together span the factor that governs what an adaptive multiscale cover
    can buy, while neither degenerates the selection rule.
    """

    def __init__(self) -> None:
        super().__init__(
            name="sine_peak08",
            dimension=1,
            bounds=((0.0, 1.0),),
            lipschitz_constant=1.6 * np.pi,
        )

    def evaluate(self, x: Sequence[float] | np.ndarray) -> float:
        point = self.check_in_domain(x)
        return float(0.4 + 0.4 * np.sin(4.0 * np.pi * point[0]))

    @property
    def optimum(self) -> np.ndarray:
        return np.array([0.125], dtype=float)

    @property
    def optimum_value(self) -> float:
        return 0.8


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
