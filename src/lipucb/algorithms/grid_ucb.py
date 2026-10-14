from __future__ import annotations

import math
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
        sigma: float | None = None,
        delta: float = 0.05,
        beta_coefficient: float | None = None,
    ) -> None:
        if grid_size <= 0:
            raise ValueError("grid_size must be positive")
        if exploration < 0:
            raise ValueError("exploration must be non-negative")
        if delta <= 0 or delta >= 1:
            raise ValueError("delta must be in (0, 1)")
        super().__init__(name="grid_ucb", bounds=bounds, rng=rng)
        self.grid_size = grid_size
        self.exploration = exploration
        self.random_initialization = bool(random_initialization)
        # sigma=None keeps the uncalibrated bonus 2*sqrt(log(t)/N), whose
        # implicit sub-Gaussian parameter is sqrt(2) ~ 1.41 regardless of the
        # observation model. With sigma set, the bonus becomes
        #   sigma * sqrt( (2/n) log( pi^2 K n^2 / (3 delta) ) ),
        # a union bound over all K arms and all visit counts, matching the
        # sum-1/n^2 allocation LiP-UCB uses for delta_{t,m,z}.
        self.sigma = None if sigma is None else float(sigma)
        if self.sigma is not None and self.sigma < 0:
            raise ValueError("sigma must be non-negative")
        self.delta = float(delta)
        # beta_t = C log(t+1), the form used in practice for GP-UCB
        # (Srinivas et al. 2010 scale their theoretical beta_t down by 5 via
        # cross-validation). Set to compare methods at matched exploration
        # rather than at whichever constants their analyses happened to give.
        # Takes precedence over the theoretical width when set.
        self.beta_coefficient = (
            None if beta_coefficient is None else float(beta_coefficient))
        if self.beta_coefficient is not None and self.beta_coefficient <= 0:
            raise ValueError("beta_coefficient must be positive")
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
            means = self.sums / self.counts
            if self.beta_coefficient is not None:
                if self.sigma is None:
                    raise RuntimeError(
                        "beta_coefficient needs an explicit sigma: the tuned "
                        "width is sigma * sqrt(2 C log(t+1) / n)")
                total = int(self.counts.sum())
                beta = self.beta_coefficient * math.log(total + 1.0)
                bonuses = self.sigma * np.sqrt(
                    2.0 * beta / self.counts.astype(float))
            elif self.sigma is None:
                total = int(self.counts.sum())
                bonuses = self.exploration * np.sqrt(
                    np.log(total + 1.0) / self.counts
                )
            elif self.sigma == 0.0:
                # A calibrated width vanishes without noise: the empirical
                # means are exact, so the rule degenerates to "sweep the grid
                # once, then commit". Kept explicit rather than accidental.
                bonuses = np.zeros_like(means)
            else:
                n = self.counts.astype(float)
                log_term = np.log(
                    math.pi**2 * len(self.grid) * n**2 / (3.0 * self.delta)
                )
                bonuses = self.sigma * np.sqrt(2.0 * log_term / n)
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
