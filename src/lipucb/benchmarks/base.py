from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class Benchmark(ABC):
    """Base class for deterministic reward functions on a box domain."""

    name: str
    dimension: int
    bounds: tuple[tuple[float, float], ...]
    lipschitz_constant: float

    def __post_init__(self) -> None:
        if self.dimension <= 0:
            raise ValueError("dimension must be positive")
        if len(self.bounds) != self.dimension:
            raise ValueError("bounds length must match dimension")
        for low, high in self.bounds:
            if low >= high:
                raise ValueError("each bound must satisfy low < high")

    @abstractmethod
    def evaluate(self, x: Sequence[float] | np.ndarray) -> float:
        """Return the noiseless reward at x."""

    def __call__(self, x: Sequence[float] | np.ndarray) -> float:
        return self.evaluate(x)

    @property
    @abstractmethod
    def optimum(self) -> np.ndarray:
        """A maximizer of the benchmark reward."""

    @property
    @abstractmethod
    def optimum_value(self) -> float:
        """The maximum noiseless reward."""

    @property
    def domain(self) -> tuple[tuple[float, float], ...]:
        return self.bounds

    def as_array(self, x: Sequence[float] | np.ndarray) -> np.ndarray:
        point = np.asarray(x, dtype=float)
        if point.shape == ():
            point = point.reshape(1)
        if point.shape != (self.dimension,):
            raise ValueError(f"expected point with shape ({self.dimension},), got {point.shape}")
        return point

    def check_in_domain(self, x: Sequence[float] | np.ndarray) -> np.ndarray:
        point = self.as_array(x)
        for value, (low, high) in zip(point, self.bounds):
            if value < low or value > high:
                raise ValueError(f"point {point.tolist()} is outside bounds {self.bounds}")
        return point
