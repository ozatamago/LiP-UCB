from __future__ import annotations

from itertools import product

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm


class GridUCB(BanditAlgorithm):
    """UCB over an evenly spaced finite grid."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        grid_size: int = 101,
        exploration: float = 2.0,
        random_initialization: bool = False,
    ) -> None:
        if grid_size <= 0:
            raise ValueError("grid_size must be positive")
        if exploration < 0:
            raise ValueError("exploration must be non-negative")
        super().__init__(name="grid_ucb", bounds=bounds, rng=rng)
        self.grid_size = grid_size
        self.exploration = exploration
        self.random_initialization = bool(random_initialization)
        self.grid = self._make_grid()
        self.counts = np.zeros(len(self.grid), dtype=int)
        self.sums = np.zeros(len(self.grid), dtype=float)
        self._last_index: int | None = None

    def _make_grid(self) -> np.ndarray:
        axes = [np.linspace(low, high, self.grid_size) for low, high in self.bounds]
        return np.array(list(product(*axes)), dtype=float)

    def ask(self) -> np.ndarray:
        untried = np.flatnonzero(self.counts == 0)
        if len(untried) > 0:
            if self.random_initialization:
                index = int(self.rng.choice(untried))
            else:
                index = int(untried[0])
        else:
            total = int(self.counts.sum())
            means = self.sums / self.counts
            bonuses = self.exploration * np.sqrt(np.log(total + 1.0) / self.counts)
            scores = means + bonuses
            best = np.flatnonzero(np.isclose(scores, np.max(scores)))
            if self.random_initialization and len(best) > 1:
                index = int(self.rng.choice(best))
            else:
                index = int(best[0])
        self._last_index = index
        return self.grid[index].copy()

    def update(self, x: np.ndarray, reward: float) -> None:
        super().update(x, reward)
        if self._last_index is None:
            distances = np.linalg.norm(self.grid - np.asarray(x, dtype=float), axis=1)
            index = int(np.argmin(distances))
        else:
            index = self._last_index
        self.counts[index] += 1
        self.sums[index] += float(reward)
        self._last_index = None
