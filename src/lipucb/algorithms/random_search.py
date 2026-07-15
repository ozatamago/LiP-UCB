from __future__ import annotations

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm


class RandomSearch(BanditAlgorithm):
    """Uniform random search over the benchmark box domain."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
    ) -> None:
        super().__init__(name="random", bounds=bounds, rng=rng)

    def ask(self) -> np.ndarray:
        lows = np.array([low for low, _ in self.bounds], dtype=float)
        highs = np.array([high for _, high in self.bounds], dtype=float)
        return self.rng.uniform(lows, highs)
