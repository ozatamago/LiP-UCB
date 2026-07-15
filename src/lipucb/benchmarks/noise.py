from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np


class NoNoise:
    """Deterministic zero observation noise."""

    name = "none"

    def sample(self, rng: np.random.Generator | None = None) -> float:
        return 0.0

    def observe(self, value: float, rng: np.random.Generator | None = None) -> float:
        return float(value)

    def __call__(self, value: float, rng: np.random.Generator | None = None) -> float:
        return self.observe(value, rng)


@dataclass(frozen=True)
class GaussianNoise:
    """Additive Gaussian observation noise."""

    sigma: float = 0.1
    name: str = "gaussian"

    def __post_init__(self) -> None:
        if self.sigma < 0:
            raise ValueError("sigma must be non-negative")

    def sample(self, rng: np.random.Generator | None = None) -> float:
        rng = rng or np.random.default_rng()
        return float(rng.normal(loc=0.0, scale=self.sigma))

    def observe(self, value: float, rng: np.random.Generator | None = None) -> float:
        return float(value + self.sample(rng))

    def __call__(self, value: float, rng: np.random.Generator | None = None) -> float:
        return self.observe(value, rng)


@dataclass(frozen=True)
class RademacherNoise:
    """Additive scaled Rademacher noise with values {-sigma, +sigma}."""

    sigma: float = 0.1
    name: str = "rademacher"

    def __post_init__(self) -> None:
        if self.sigma < 0:
            raise ValueError("sigma must be non-negative")

    def sample(self, rng: np.random.Generator | None = None) -> float:
        rng = rng or np.random.default_rng()
        sign = 1.0 if rng.integers(0, 2) == 1 else -1.0
        return float(self.sigma * sign)

    def observe(self, value: float, rng: np.random.Generator | None = None) -> float:
        return float(value + self.sample(rng))

    def __call__(self, value: float, rng: np.random.Generator | None = None) -> float:
        return self.observe(value, rng)


@dataclass(frozen=True)
class UniformNoise:
    """Additive zero-mean uniform noise with variance sigma^2."""

    sigma: float = 0.1
    name: str = "uniform"

    def __post_init__(self) -> None:
        if self.sigma < 0:
            raise ValueError("sigma must be non-negative")

    @property
    def half_width(self) -> float:
        return math.sqrt(3.0) * self.sigma

    def sample(self, rng: np.random.Generator | None = None) -> float:
        rng = rng or np.random.default_rng()
        return float(rng.uniform(-self.half_width, self.half_width))

    def observe(self, value: float, rng: np.random.Generator | None = None) -> float:
        return float(value + self.sample(rng))

    def __call__(self, value: float, rng: np.random.Generator | None = None) -> float:
        return self.observe(value, rng)


@dataclass(frozen=True)
class BoundedZeroMeanNoise:
    """Additive asymmetric bounded zero-mean noise.

    The distribution is -sigma with probability 2/3 and +2 sigma with
    probability 1/3, so the conditional mean is zero and the support is
    bounded.
    """

    sigma: float = 0.1
    name: str = "bounded_zero_mean"

    def __post_init__(self) -> None:
        if self.sigma < 0:
            raise ValueError("sigma must be non-negative")

    def sample(self, rng: np.random.Generator | None = None) -> float:
        rng = rng or np.random.default_rng()
        return float(2.0 * self.sigma if rng.random() < 1.0 / 3.0 else -self.sigma)

    def observe(self, value: float, rng: np.random.Generator | None = None) -> float:
        return float(value + self.sample(rng))

    def __call__(self, value: float, rng: np.random.Generator | None = None) -> float:
        return self.observe(value, rng)


class BernoulliNoise:
    """Bernoulli observation model for rewards normalized to [0, 1]."""

    name = "bernoulli"

    def sample(self, rng: np.random.Generator | None = None, p: float = 0.5) -> float:
        return self.observe(p, rng)

    def observe(self, value: float, rng: np.random.Generator | None = None) -> float:
        if value < 0.0 or value > 1.0:
            raise ValueError("BernoulliNoise requires value in [0, 1]")
        rng = rng or np.random.default_rng()
        return float(rng.binomial(1, value))

    def __call__(self, value: float, rng: np.random.Generator | None = None) -> float:
        return self.observe(value, rng)
