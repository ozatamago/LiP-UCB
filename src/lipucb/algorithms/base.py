from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Sequence

import numpy as np


@dataclass
class BanditAlgorithm(ABC):
    """Minimal ask/update interface for bandit algorithms."""

    name: str
    bounds: tuple[tuple[float, float], ...]
    rng: np.random.Generator
    observations: list[tuple[np.ndarray, float]] = field(default_factory=list)
    _last_point: np.ndarray | None = field(default=None, init=False, repr=False)

    @abstractmethod
    def ask(self) -> np.ndarray:
        """Choose the next point to evaluate."""

    def pull(self, t: int) -> np.ndarray:
        point = self.ask()
        self._last_point = np.asarray(point, dtype=float)
        return self._last_point.copy()

    def update(self, x: Sequence[float] | np.ndarray, reward: float) -> None:
        self.observations.append((np.asarray(x, dtype=float), float(reward)))

    def receive_reward(self, t: int, reward: float) -> None:
        if self._last_point is None:
            raise RuntimeError("receive_reward called before pull")
        self.update(self._last_point, reward)
        self._last_point = None

    @property
    def dimension(self) -> int:
        return len(self.bounds)
