"""Faithful grid implementation of Algorithm 2 (LiP-UCB) from the paper.

Unlike :class:`~lipucb.algorithms.lip_ucb.SparseMultiscaleLiPUCB`, this class
follows the paper exactly:

- Fixed multiscale ball covers ``C_m(z) = X ∩ B(z, r_m)`` with the minimal
  admissible depth ``M`` from Assumption 9 (``eps*_T``) and lattice center
  sets ``Z_m`` satisfying the covering condition of Assumption 10.
- Confidence allocation ``delta_{t,m,z} = 6 delta / (pi^2 t^2 S_M)`` and cell
  radius ``gamma_t(z,m) = sigma sqrt(2 log(2/delta_{t,m,z}) / N_t(z,m))``.
- Recursively tightened upper envelope
  ``fbar_t = min{1, fbar_{t-1}, gbar_t}`` maintained on a uniform grid, with
  the query rule ``x_{t+1} in argmax_grid fbar_t``.

The only deviation from Algorithm 2 is that the argmax over the continuous
domain is taken over a uniform grid whose spacing ``h`` satisfies
``L h sqrt(d) <= eps_M / 4``, so the induced per-round optimization error is
at most a quarter of the finest retained dyadic width and is absorbed into
the constants of Theorem 11.

Computationally, the class uses the *exact* incremental update: on round
``t`` only the cells containing ``x_t`` can lower the running-min envelope.
For every other active cell the statistics are unchanged while
``delta_{t,m,z}`` decreases in ``t``, so ``gamma_t(z,m) > gamma_{t-1}(z,m)``
and ``U_{t,z,m}(x) > U_{t-1,z,m}(x) >= gbar_{t-1}(x) >= fbar_{t-1}(x)``
pointwise; such terms can never change the running min. The resulting
envelope values are bit-identical to a naive recomputation over all active
cells (see ``tests/test_lip_ucb_faithful.py``).
"""

from __future__ import annotations

import itertools
import math

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm


class FaithfulLiPUCB(BanditAlgorithm):
    """Algorithm 2 of the paper, run faithfully on a uniform argmax grid."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        horizon: int,
        lipschitz_constant: float = 1.0,
        sigma: float = 0.1,
        delta: float = 0.05,
        grid_points_per_axis: int | None = None,
        tie_break: str = "first",
    ) -> None:
        if horizon < 2:
            raise ValueError("horizon must be at least 2")
        if lipschitz_constant <= 0:
            raise ValueError("lipschitz_constant must be positive")
        if sigma < 0:
            raise ValueError("sigma must be non-negative")
        if delta <= 0 or delta >= 1:
            raise ValueError("delta must be in (0, 1)")
        for low, high in bounds:
            if not (abs(low) < 1e-12 and abs(high - 1.0) < 1e-12):
                raise ValueError("FaithfulLiPUCB assumes the unit cube [0, 1]^d")
        if tie_break not in {"first", "random"}:
            raise ValueError("tie_break must be 'first' or 'random'")

        super().__init__(name="lip_ucb_faithful", bounds=bounds, rng=rng)
        self.horizon = int(horizon)
        self.lipschitz_constant = float(lipschitz_constant)
        self.sigma = float(sigma)
        self.delta = float(delta)
        # The selection rule of Algorithm 2 is x_{t+1} in argmax fbar_t, i.e.
        # ANY maximizer is admissible. Early on the clipped envelope equals
        # its ceiling on a large part of the domain, so "first" (numpy's
        # argmax) degenerates into a left-to-right scan of that plateau;
        # "random" picks uniformly among the maximizers, which is equally
        # admissible and explores the plateau far more evenly.
        self.tie_break = tie_break

        d = self.dimension
        L = self.lipschitz_constant
        T = float(self.horizon)

        # Assumption 9: minimal admissible scale depth.
        eps_geo = L * T ** (-1.0 / d)
        eps_stat = (L**d * self.sigma**2 / T) ** (1.0 / (d + 2))
        self.eps_star = max(eps_geo, eps_stat)
        a_T = min(1.0, self.eps_star)
        self.M = int(math.ceil(math.log2(2.0 / a_T)))
        self.eps = [2.0 ** (-m) for m in range(self.M + 1)]
        self.radii = [eps_m / (8.0 * L) for eps_m in self.eps]

        # Assumption 10: lattice covers. Axis spacing 1/k_m with cell
        # half-diagonal (sqrt(d)/2) / k_m <= r_m guarantees the cover.
        self.k = [
            max(1, int(math.ceil(math.sqrt(d) / (2.0 * r_m)))) for r_m in self.radii
        ]
        # Candidate-index window for _cells_containing. A center within
        # Euclidean distance r_m of x has per-axis index offset at most
        # k_m * r_m, so a window of ceil(k_m * r_m) lattice steps around the
        # base index is always sufficient. (k_m * r_m <= sqrt(d)/2 + r_m, so
        # the window is 1 for d <= 2 unless L * 2^m falls in a narrow band,
        # e.g. (0.3536, 0.375) for d = 2.)
        self._window = [
            max(1, int(math.ceil(k_m * r_m))) for k_m, r_m in zip(self.k, self.radii)
        ]
        self.S_M = sum(k_m**d for k_m in self.k)
        # log(2 / delta_{t,m,z}) = log(pi^2 S_M / (3 delta)) + 2 log t
        self._log_const = math.log(math.pi**2 * self.S_M / (3.0 * self.delta))

        # Sparse per-scale statistics: flat center index -> [N, reward_sum].
        self._stats: list[dict[int, list[float]]] = [dict() for _ in range(self.M + 1)]

        # Uniform argmax grid with L * h * sqrt(d) <= eps_M / 4.
        if grid_points_per_axis is None:
            eps_M = self.eps[self.M]
            grid_points_per_axis = int(math.ceil(4.0 * L * math.sqrt(d) / eps_M)) + 1
        self.grid_points_per_axis = int(grid_points_per_axis)
        axis = np.linspace(0.0, 1.0, self.grid_points_per_axis)
        mesh = np.meshgrid(*([axis] * d), indexing="ij")
        self._grid = np.stack([g.ravel() for g in mesh], axis=1)  # (n_points, d)
        self._envelope = np.ones(self._grid.shape[0])  # fbar_0 = 1

    # ------------------------------------------------------------------
    # Multiscale cover bookkeeping
    # ------------------------------------------------------------------
    def _center(self, m: int, axis_indices: tuple[int, ...]) -> np.ndarray:
        k_m = self.k[m]
        return (np.asarray(axis_indices, dtype=float) + 0.5) / k_m

    def _cells_containing(self, x: np.ndarray) -> list[tuple[int, int, np.ndarray]]:
        """All cells (m, flat_index, center) with ||x - z|| <= r_m.

        The nearest lattice center at every scale is within the cell
        half-diagonal of x, so the returned list is never empty at any scale.
        """
        d = self.dimension
        cells: list[tuple[int, int, np.ndarray]] = []
        for m in range(self.M + 1):
            k_m = self.k[m]
            r_m = self.radii[m]
            w_m = self._window[m]
            base = np.clip(np.floor(x * k_m - 0.5).astype(int), 0, k_m - 1)
            ranges = [
                range(max(0, b - w_m), min(k_m - 1, b + w_m) + 1) for b in base
            ]
            for combo in itertools.product(*ranges):
                z = self._center(m, combo)
                if float(np.linalg.norm(x - z)) <= r_m + 1e-12:
                    flat = int(np.ravel_multi_index(combo, (k_m,) * d))
                    cells.append((m, flat, z))
        return cells

    def _gamma(self, n: int, t: int) -> float:
        if self.sigma == 0.0:
            return 0.0
        log_term = self._log_const + 2.0 * math.log(t)
        return self.sigma * math.sqrt(2.0 * log_term / n)

    # ------------------------------------------------------------------
    # Bandit interface
    # ------------------------------------------------------------------
    def ask(self) -> np.ndarray:
        if not self.observations:
            # Algorithm 2, line 5: arbitrary first point (domain center).
            return np.full(self.dimension, 0.5)
        if self.tie_break == "first":
            return self._grid[int(np.argmax(self._envelope))].copy()
        best = self._envelope.max()
        maximizers = np.flatnonzero(self._envelope >= best - 1e-12)
        return self._grid[int(self.rng.choice(maximizers))].copy()

    def receive_reward(self, t: int, reward: float) -> None:
        if self._last_point is None:
            raise RuntimeError("receive_reward called before pull")
        x = self._last_point
        reward = float(reward)

        visited = self._cells_containing(x)
        for m, flat, _ in visited:
            entry = self._stats[m].setdefault(flat, [0, 0.0])
            entry[0] += 1
            entry[1] += reward

        # Exact incremental tightening: only cells visited at round t can
        # lower the running-min envelope (see module docstring).
        L = self.lipschitz_constant
        for m, flat, z in visited:
            n, total = self._stats[m][flat]
            const = total / n + self._gamma(int(n), t) + L * self.radii[m]
            dist = np.linalg.norm(self._grid - z[None, :], axis=1)
            np.minimum(self._envelope, const + L * dist, out=self._envelope)

        self.update(x, reward)
        self._last_point = None
