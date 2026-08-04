"""UCB-STRENGTHENED repeated-sampling PS baseline (1D) — a variant, NOT the
original Gokcesu–Gokcesu algorithm. The faithful implementation of their
Algorithm 1 + Lemma 1 + Theorem 7 (plug-in averaging, pruning, terminal
commit loop, no confidence widths) is gg_ps_plugin.py; this class adds a
confidence radius gamma_i to each averaged value, which the original does
not have.

This baseline represents the pointwise repeated-sampling strategy analyzed
by Gökcesu and Gökcesu (AAAI 2024) for noisy Piyavskii–Shubert methods:
uncertainty at a candidate point is reduced ONLY by re-evaluating that same
point and averaging, never by borrowing observations from nearby locations.
It is the direct counterpart to LiP-UCB's Lipschitz propagation.

Faithfulness notes (important for the paper text):

- Every re-evaluation consumes one bandit round and its instantaneous
  regret counts toward the cumulative regret; the algorithm receives no
  free extra samples.
- The Gaussian-noise panel corresponds directly to the setting analyzed by
  Gökcesu and Gökcesu (i.i.d. noise, expected regret); panels with other
  noise models should be labeled as GG-inspired extensions.
- This is a reimplementation of the repeated-sampling principle, not a
  line-by-line port of their pseudo-code.

Each selected candidate is evaluated ``repeats`` times. The default repeat
count balances the two terms of the resulting regret decomposition: with
``K`` repeats per point and ``N = T/K`` distinct PS points, the envelope
(geometric) term scales like ``K * L * log N`` (Lemma 6 of the manuscript,
d = 1) while the averaging (statistical) term scales like
``T * sigma * sqrt(2 log T / K)``. Equating the two gives

    K = ceil( (2 T sigma sqrt(2 log T) / (L log T))^(2/3) ),

which recovers the T^(2/3) cumulative-regret scaling of pointwise-averaging
PS methods for d = 1. The value is recorded in the run manifest via the
``repeats`` attribute and can be overridden through ``gg_repeats``.
"""

from __future__ import annotations

import math

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm


class GGRepeatedSamplingPSUCB(BanditAlgorithm):
    """Repeated-sampling PS-UCB: pointwise averaging, no propagation."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        horizon: int,
        lipschitz_constant: float = 1.0,
        sigma: float = 0.1,
        delta: float = 0.05,
        repeats: int | None = None,
        grid_points: int = 4001,
    ) -> None:
        if len(bounds) != 1:
            raise ValueError("GGRepeatedSamplingPSUCB supports d = 1 only")
        if horizon < 2:
            raise ValueError("horizon must be at least 2")
        if lipschitz_constant <= 0:
            raise ValueError("lipschitz_constant must be positive")
        if sigma < 0:
            raise ValueError("sigma must be non-negative")
        if delta <= 0 or delta >= 1:
            raise ValueError("delta must be in (0, 1)")
        if repeats is not None and repeats < 1:
            raise ValueError("repeats must be a positive integer")

        super().__init__(name="gg_ps_ucb", bounds=bounds, rng=rng)
        self.horizon = int(horizon)
        self.lipschitz_constant = float(lipschitz_constant)
        self.sigma = float(sigma)
        self.delta = float(delta)

        if repeats is not None:
            self.repeats = int(repeats)
        elif self.sigma == 0.0:
            self.repeats = 1
        else:
            T = float(self.horizon)
            L = self.lipschitz_constant
            log_t = max(math.log(T), 1.0)
            balance = (2.0 * T * self.sigma * math.sqrt(2.0 * log_t)) / (L * log_t)
            self.repeats = int(min(self.horizon, max(1, math.ceil(balance ** (2.0 / 3.0)))))

        low, high = bounds[0]
        self._grid = np.linspace(low, high, int(grid_points))
        # log(2 T^2 / delta) horizon-uniform confidence level
        self._log_conf = math.log(2.0 * self.horizon**2 / self.delta)
        self._points: list[float] = []
        self._counts: list[int] = []
        self._sums: list[float] = []
        self._current: int | None = None

    def _gamma(self, n: int) -> float:
        if self.sigma == 0.0:
            return 0.0
        return self.sigma * math.sqrt(2.0 * self._log_conf / n)

    def _next_candidate(self) -> float:
        """Maximizer of the PS-UCB envelope min_i (mu_i + gamma_i + L|x-x_i|)."""
        xs = np.asarray(self._points)
        means = np.asarray(self._sums) / np.asarray(self._counts)
        gammas = np.array([self._gamma(n) for n in self._counts])
        upper = means[:, None] + gammas[:, None] + self.lipschitz_constant * np.abs(
            self._grid[None, :] - xs[:, None]
        )
        envelope = upper.min(axis=0)
        return float(self._grid[int(np.argmax(envelope))])

    def ask(self) -> np.ndarray:
        if self._current is None:
            # First candidate: domain center (arbitrary, as in Algorithm 2).
            candidate = float(0.5 * (self._grid[0] + self._grid[-1]))
            self._points.append(candidate)
            self._counts.append(0)
            self._sums.append(0.0)
            self._current = 0
        elif self._counts[self._current] >= self.repeats:
            candidate = self._next_candidate()
            self._points.append(candidate)
            self._counts.append(0)
            self._sums.append(0.0)
            self._current = len(self._points) - 1
        return np.array([self._points[self._current]])

    def receive_reward(self, t: int, reward: float) -> None:
        if self._last_point is None or self._current is None:
            raise RuntimeError("receive_reward called before pull")
        self._counts[self._current] += 1
        self._sums[self._current] += float(reward)
        self.update(self._last_point, reward)
        self._last_point = None
