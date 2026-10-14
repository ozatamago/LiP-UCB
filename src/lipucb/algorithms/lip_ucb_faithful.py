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
at most a quarter of the finest retained dyadic width. The resulting covering
radius ``rho = h sqrt(d) / 2 <= eps_M / (8 L)`` satisfies the hypothesis
``rho <= eps_M / (4 L)`` of the finite-grid corollary (Corollary 13) with a
factor-of-two margin, so the regret order of the main theorem is preserved.
The condition is checked at construction time; pass
``require_grid_condition=False`` to opt out deliberately.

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

    # Registry name and ablation tag. Subclasses in
    # ``lipucb.algorithms.lip_ucb_ablations`` override these so a run's
    # manifest names the variant that actually executed.
    ALGORITHM_NAME = "lip_ucb_faithful"
    ablation: str | None = None

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        horizon: int,
        lipschitz_constant: float = 1.0,
        sigma: float = 0.1,
        delta: float = 0.05,
        grid_points_per_axis: int | None = None,
        grid_anchor: float | None = None,
        tie_break: str = "first",
        require_grid_condition: bool = True,
        diagnostics: bool = False,
        propagation_gap: bool = False,
        binding_scale: bool = False,
        binding_scale_every: int = 25,
        beta_coefficient: float | None = None,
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

        super().__init__(name=self.ALGORITHM_NAME, bounds=bounds, rng=rng)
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

        family = self.scale_family(d, L, self.sigma, self.horizon)
        self.eps_star = family["eps_star"]
        self.M = family["M"]
        self.eps = family["eps"]
        self.radii = family["radii"]
        self.k = family["k"]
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
        eps_M = self.eps[self.M]
        if grid_points_per_axis is None:
            grid_points_per_axis = self.default_grid_points_per_axis(
                d, L, self.sigma, self.horizon
            )
        self.grid_points_per_axis = int(grid_points_per_axis)
        # See _axis_points: shifts the candidate grid so that this point is
        # itself a candidate, which removes the permanent grid deficit.
        self.grid_anchor = (
            None if grid_anchor is None else float(grid_anchor))
        if self.grid_points_per_axis < 2:
            raise ValueError("grid_points_per_axis must be at least 2")
        # Grid spacing and Euclidean covering radius of the candidate set. The
        # spacing condition L h sqrt(d) <= eps_M / 4 gives rho <= eps_M / (8 L),
        # which satisfies the hypothesis rho <= eps_M / (4 L) of the
        # finite-grid corollary with a factor-of-two margin. A manually
        # supplied grid does not satisfy this automatically, so check it.
        self.grid_spacing = 1.0 / (self.grid_points_per_axis - 1)
        self.covering_radius = self.grid_spacing * math.sqrt(d) / 2.0
        self.require_grid_condition = bool(require_grid_condition)
        spacing_slack = eps_M / 4.0 - L * self.grid_spacing * math.sqrt(d)
        self.grid_condition_satisfied = bool(
            spacing_slack >= -1e-12 * max(1.0, eps_M)
        )
        if self.require_grid_condition and not self.grid_condition_satisfied:
            raise ValueError(
                "argmax grid too coarse: L*h*sqrt(d) = "
                f"{L * self.grid_spacing * math.sqrt(d):.6g} exceeds eps_M/4 = "
                f"{eps_M / 4.0:.6g} (q={self.grid_points_per_axis}, M={self.M}). "
                "Pass require_grid_condition=False to run outside the regime "
                "covered by the finite-grid corollary."
            )
        axis = self._axis_points()
        mesh = np.meshgrid(*([axis] * d), indexing="ij")
        self._grid = np.stack([g.ravel() for g in mesh], axis=1)  # (n_points, d)
        self._envelope = np.ones(self._grid.shape[0])  # fbar_0 = 1
        # Kept for the local update: the grid is a tensor product of `axis` in
        # every coordinate, with indexing="ij", so the flat index of a
        # multi-index is a fixed dot product with these strides.
        self._axis = axis
        self._axis_stride = axis.size ** np.arange(d - 1, -1, -1)
        # A valid UPPER BOUND on max(fbar_t). The envelope only decreases, so
        # any value it once attained stays an upper bound; `ask` refreshes it
        # to the exact maximum each round at no extra cost, since it already
        # scans the envelope.
        self._envelope_max = 1.0
        # Which scale's cone determines the bound at the point the
        # algorithm actually selects. An ablation can show that removing
        # the family changes regret; only this says whether more than one
        # member is ever the binding constraint.
        self.binding_scale = bool(binding_scale)
        # Recomputing gbar at the selected point costs O(cells),
        # which at T = 1e4 dominates the run. The binding scale
        # is a slowly varying quantity, so it is subsampled.
        self.binding_scale_every = max(1, int(binding_scale_every))
        self._binding_log: list[tuple[int, int, int]] = []

        # Diagnostic F (propagation reach). Off by default: recording it costs
        # a full copy of the envelope per round, which would contaminate the
        # runtime measurements of a production run.
        # beta_t = C log(t+1), the practical form. Set on the BASE class so
        # every ablation can be run at a matched exploration level: removing
        # a scale changes S_M and therefore the theoretical beta, so a
        # comparison at each variant's own constants confounds the ingredient
        # with its union-bound cardinality.
        if beta_coefficient is not None and float(beta_coefficient) <= 0.0:
            raise ValueError("beta_coefficient must be positive")
        self.beta_coefficient = (
            None if beta_coefficient is None else float(beta_coefficient))
        self.diagnostics = bool(diagnostics)
        # Counterfactual diagnostic of Issue 4.2: maintain, alongside the real
        # envelope, the one that never leaves a cell. Their gap is the part of
        # the bound owed to observations collected elsewhere.
        self.propagation_gap = bool(propagation_gap)
        self._envelope_local = (
            np.ones(self._grid.shape[0]) if self.propagation_gap else None)
        self._gap_at_query: list[float] = []
        self._gap_mean: list[float] = []
        self._final_fraction = 0.0
        self.propagation_log: dict[str, object] | None = None
        self._band_edges: np.ndarray | None = None
        self._decrease_by_band: np.ndarray | None = None
        if self.diagnostics:
            self._init_diagnostics()

    # ------------------------------------------------------------------
    # Diagnostic F: how far did a round's information travel?
    # ------------------------------------------------------------------
    def _axis_points(self) -> np.ndarray:
        """Candidate coordinates along one axis.

        By default the regular grid ``0, h, ..., 1`` with
        ``h = 1/(grid_points_per_axis - 1)``. With ``grid_anchor = a`` the
        points are shifted so that ``a`` is itself a candidate:
        ``{0, 1} u {a + k h}``. The endpoints are kept, so every gap is at
        most ``h`` and the covering radius is still at most ``h/2``.

        The anchor exists to separate two effects that a coarse grid mixes.
        A grid that misses ``x*`` pays a deficit ``f(x*) - max_G f`` on every
        single round, forever; a grid that contains ``x*`` pays none, and any
        remaining difference from the exact maximizer is due to having fewer
        candidates, not to ``x*`` being unreachable.
        """
        count = int(self.grid_points_per_axis)
        if getattr(self, "grid_anchor", None) is None:
            return np.linspace(0.0, 1.0, count)
        h = 1.0 / (count - 1)
        anchor = float(self.grid_anchor)
        lo = math.ceil((0.0 - anchor) / h)
        hi = math.floor((1.0 - anchor) / h)
        points = anchor + h * np.arange(lo, hi + 1)
        points = np.concatenate(([0.0], points, [1.0]))
        return np.unique(np.clip(points, 0.0, 1.0))

    # ------------------------------------------------------------------
    # Diagnostic: how much of the envelope comes from OTHER cells
    # ------------------------------------------------------------------
    def _tighten_local(
        self, t: int, visited: list[tuple[int, int, np.ndarray]]
    ) -> None:
        """Maintain the counterfactual envelope that never leaves a cell.

        ``_envelope_local(x)`` is the running minimum of the same local bounds
        restricted to the cells that CONTAIN ``x``; the propagated cone is
        truncated at the cell boundary rather than extended across the domain.
        The gap

            _envelope_local(x) - _envelope(x)  >= 0

        is therefore exactly the part of the bound at ``x`` that is owed to
        observations collected in cells not containing ``x`` -- the quantity
        the review asks to be reported.

        This replaces an earlier band-based diagnostic, which was defective:
        it took the union of the reach of EVERY visited scale, including the
        coarsest with ``r_0 = 1/8``, and so could not count any decrease
        within 12.5% of the queried point however it was produced.
        """
        L = self.lipschitz_constant
        for m, flat, z in visited:
            n, total = self._stats[m][flat]
            const = total / n + self._gamma(int(n), t, m) + L * self.radii[m]
            dist = np.linalg.norm(self._grid - z[None, :], axis=1)
            inside = dist <= self.radii[m] + 1.0e-12
            bound = np.where(inside, const + L * dist, np.inf)
            np.minimum(self._envelope_local, bound, out=self._envelope_local)

    def propagation_report(self) -> dict:
        """Summary of the propagation gap over the run."""
        rounds = len(self._gap_at_query)
        if rounds == 0:
            return {}
        gap_query = np.asarray(self._gap_at_query)
        return {
            "rounds": rounds,
            # Fraction of rounds in which the bound AT THE SELECTED POINT was
            # strictly tighter because of an observation in another cell.
            "fraction_rounds_query_tightened": float(
                np.mean(gap_query > 1.0e-12)),
            "mean_gap_at_query": float(gap_query.mean()),
            "max_gap_at_query": float(gap_query.max()),
            "mean_gap_over_domain": float(np.mean(self._gap_mean)),
            "final_fraction_grid_tightened": float(self._final_fraction),
        }

    def _init_diagnostics(self) -> None:
        """Distance bands for attributing envelope decreases to the cone.

        A cell of scale ``m`` that contains ``x_t`` has its center within
        ``r_m`` of ``x_t`` and covers points within ``r_m`` of that center, so
        purely local information can reach at most ``2 r_m`` from ``x_t``. The
        band edges are therefore ``2 r_m``, read off ``self.radii``:

        - ``self``     : ``||x - x_t|| <= 2 r_M`` -- the finest cells' reach.
        - ``cell_m``   : ``2 r_m < ||x - x_t|| <= 2 r_{m-1}``.
        - ``beyond``   : ``||x - x_t|| > 2 r_0`` -- outside the reach of EVERY
          cell containing ``x_t``, so a decrease there cannot be explained by
          anything but the propagated cone ``L ||x - z||``.

        The ``beyond`` count is the quantity the review asks for, and it is
        identically zero for the no-propagation ablation by construction.
        """
        # radii is decreasing in m, so reverse it to get ascending edges.
        self._band_edges = np.asarray(
            [2.0 * self.radii[m] for m in range(self.M, -1, -1)], dtype=float
        )
        labels = (
            ["self"]
            + [f"cell_{m}" for m in range(self.M, 0, -1)]
            + ["beyond"]
        )
        self._decrease_by_band = np.zeros((len(labels), self._grid.shape[0]))
        self.propagation_log = {
            "bands": labels,
            "band_edges": self._band_edges.tolist(),
            "counts": [],
            "decrease": [],
            "max_distance": [],
            # The primary quantity: grid points whose bound came down at round
            # t while lying OUTSIDE every cell visited at round t. Only the
            # cone L ||x - z|| can do that, so this is identically zero for
            # the no-propagation ablation and positive exactly when the
            # claimed mechanism fires. The distance bands above describe the
            # reach; this counts the events.
            "outside_count": [],
            "outside_reach": [],
        }

    def _record_propagation(
        self,
        x: np.ndarray,
        before: np.ndarray,
        visited: list[tuple[int, int, np.ndarray]],
    ) -> None:
        assert self._band_edges is not None
        assert self._decrease_by_band is not None
        assert self.propagation_log is not None
        drop = before - self._envelope
        lowered = drop > 1.0e-12
        dist = np.linalg.norm(self._grid - x[None, :], axis=1)
        n_bands = len(self.propagation_log["bands"])  # type: ignore[arg-type]
        band = np.searchsorted(self._band_edges, dist, side="left")
        counts = np.bincount(band[lowered], minlength=n_bands)
        decrease = np.bincount(
            band[lowered], weights=drop[lowered], minlength=n_bands
        )
        np.add.at(
            self._decrease_by_band,
            (band[lowered], np.flatnonzero(lowered)),
            drop[lowered],
        )
        self.propagation_log["counts"].append(counts.tolist())  # type: ignore[union-attr]
        self.propagation_log["decrease"].append(decrease.tolist())  # type: ignore[union-attr]
        self.propagation_log["max_distance"].append(  # type: ignore[union-attr]
            float(dist[lowered].max()) if lowered.any() else 0.0
        )

        covered = np.zeros(self._grid.shape[0], dtype=bool)
        for m, _flat, z in visited:
            covered |= (
                np.linalg.norm(self._grid - z[None, :], axis=1)
                <= self.radii[m] + 1.0e-12
            )
        outside = lowered & ~covered
        self.propagation_log["outside_count"].append(int(outside.sum()))  # type: ignore[union-attr]
        self.propagation_log["outside_reach"].append(  # type: ignore[union-attr]
            float(dist[outside].max()) if outside.any() else 0.0
        )

    def envelope_attribution(self) -> dict[str, float]:
        """Which cell determines each grid point's bound, right now.

        Recomputes ``gbar_t`` over every active cell and records, for the grid
        points whose bound has beaten the ceiling ``fbar_0 = 1``, the fraction
        whose minimiser is a cell that does NOT contain them. That fraction is
        the propagated cone's share of the envelope's *level*, as opposed to
        ``outside_count``, which counts the *events* that lowered it.

        Costs ``O(C G)``, so call it at checkpoints, not every round.
        """
        L = self.lipschitz_constant
        t = max(1, len(self.observations))
        centers, consts, radii = [], [], []
        for m in range(self.M + 1):
            for flat, (n, total) in self._stats[m].items():
                centers.append(self._center_from_flat(m, flat))
                consts.append(
                    total / n + self._gamma(int(n), t, m) + L * self.radii[m]
                )
                radii.append(self.radii[m])
        if not centers:
            return {"active_cells": 0, "below_ceiling": 0.0, "distant_share": 0.0}
        z = np.stack(centers)
        a = np.asarray(consts)
        r = np.asarray(radii)
        dist = np.linalg.norm(self._grid[:, None, :] - z[None, :, :], axis=2)
        values = a[None, :] + L * dist
        j = values.argmin(axis=1)
        gbar = values.min(axis=1)
        rows = np.arange(self._grid.shape[0])
        distant = dist[rows, j] > r[j] + 1.0e-12
        active = gbar < 1.0 - 1.0e-12
        return {
            "active_cells": int(z.shape[0]),
            "below_ceiling": float(active.mean()),
            "distant_share": float(distant[active].mean()) if active.any() else 0.0,
        }

    def best_point_attribution(self) -> dict[str, float] | None:
        """Band breakdown of the total envelope decrease at the final argmax."""
        if self._decrease_by_band is None or self.propagation_log is None:
            return None
        j = int(np.argmax(self._envelope))
        column = self._decrease_by_band[:, j]
        labels = self.propagation_log["bands"]
        return {
            str(label): float(value) for label, value in zip(labels, column)
        }

    @property
    def log_const(self) -> float:
        """``log(2 / delta_{t,m,z}) - 2 log t``; exposed for verification."""
        return self._log_const

    # ------------------------------------------------------------------
    # Scale family and default grid (Assumptions 9 and 10)
    # ------------------------------------------------------------------
    @staticmethod
    def scale_family(
        dimension: int, lipschitz_constant: float, sigma: float, horizon: int
    ) -> dict:
        """``eps*_T``, ``M``, ``eps_m``, ``r_m`` and ``k_m`` of Algorithm 2.

        Exposed as a static method because the ablations and the registry need
        these numbers *before* an instance exists (the single-scale variant
        must validate ``scale <= M``; the grid-sensitivity conditions must
        scale the default resolution). Recomputing the formulas at the call
        site is how a definition silently drifts.

        Note ``eps_m``, ``r_m`` and ``k_m`` depend only on ``m`` and ``L``, so
        only ``M`` moves with the horizon.
        """
        d = int(dimension)
        L = float(lipschitz_constant)
        T = float(horizon)
        eps_geo = L * T ** (-1.0 / d)
        eps_stat = (L**d * float(sigma) ** 2 / T) ** (1.0 / (d + 2))
        eps_star = max(eps_geo, eps_stat)
        a_T = min(1.0, eps_star)
        M = int(math.ceil(math.log2(2.0 / a_T)))
        eps = [2.0 ** (-m) for m in range(M + 1)]
        radii = [eps_m / (8.0 * L) for eps_m in eps]
        # Assumption 10: lattice covers. Axis spacing 1/k_m with cell
        # half-diagonal (sqrt(d)/2) / k_m <= r_m guarantees the cover.
        k = [max(1, int(math.ceil(math.sqrt(d) / (2.0 * r_m)))) for r_m in radii]
        return {
            "eps_star": eps_star,
            "M": M,
            "eps": eps,
            "radii": radii,
            "k": k,
        }

    @classmethod
    def default_grid_points_per_axis(
        cls, dimension: int, lipschitz_constant: float, sigma: float, horizon: int
    ) -> int:
        """``q* = ceil(4 L sqrt(d) / eps_M) + 1``, i.e. ``L h sqrt(d) <= eps_M/4``."""
        family = cls.scale_family(dimension, lipschitz_constant, sigma, horizon)
        eps_M = family["eps"][family["M"]]
        return (
            int(math.ceil(4.0 * float(lipschitz_constant) * math.sqrt(dimension) / eps_M))
            + 1
        )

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

    def _center_from_flat(self, m: int, flat: int) -> np.ndarray:
        k_m = self.k[m]
        idx = np.unravel_index(int(flat), (k_m,) * self.dimension)
        return (np.asarray(idx, dtype=float) + 0.5) / k_m

    def _gamma(self, n: int, t: int, m: int | None = None) -> float:
        """Cell radius ``gamma_t(z,m) = sigma sqrt(2 log(2/delta_{t,m,z}) / N)``.

        ``m`` is accepted (and ignored here) so that subclasses can allocate
        the confidence budget per scale instead of over all of ``S_M``; see
        ``TightConfidenceLiPUCB``.
        """
        if self.sigma == 0.0:
            return 0.0
        return self.sigma * math.sqrt(2.0 * self._beta_log_term(t) / n)

    def _beta_log_term(self, t: int) -> float:
        """``log(2 / delta_{t,m,z})``, the numerator inside gamma's square root.

        Factored out so the vectorised diagnostics cannot drift from the
        scalar rule; an inlined copy here once ignored the tuned-coefficient
        branch entirely.
        """
        if self.beta_coefficient is not None:
            return self.beta_coefficient * math.log(t + 1.0)
        return self._log_const + 2.0 * math.log(t)

    def _centers_from_flats(self, m: int, flats: np.ndarray) -> np.ndarray:
        """Vectorised ``_center_from_flat`` over an array of flat indices."""
        k_m = self.k[m]
        idx = np.unravel_index(flats, (k_m,) * self.dimension)
        return (np.stack(idx, axis=1).astype(float) + 0.5) / k_m

    # ------------------------------------------------------------------
    # Bandit interface
    # ------------------------------------------------------------------
    def ask(self) -> np.ndarray:
        if not self.observations:
            # Algorithm 2, line 5: arbitrary first point (domain center).
            return np.full(self.dimension, 0.5)
        best = float(self._envelope.max())
        self._envelope_max = best
        if self.tie_break == "first":
            choice = self._grid[int(np.argmax(self._envelope))].copy()
            if self.binding_scale:
                self._record_binding_scale(choice)
            return choice
        maximizers = np.flatnonzero(self._envelope >= best - 1e-12)
        choice = self._grid[int(self.rng.choice(maximizers))].copy()
        if self.binding_scale:
            self._record_binding_scale(choice)
        return choice

    def _record_binding_scale(self, x: np.ndarray) -> None:
        """Log which scale's cone is the binding constraint at ``x``.

        The envelope is a running minimum, so the stored array does not say
        which cone last set a given point. Recomputing the current gbar over
        every active cell does, at O(C) per call for a single point.

        A tie is logged as the COARSEST scale attaining the minimum. Ties
        arise when a point's bound is still the ceiling, and calling that the
        finest scale would overstate how often the fine end binds.
        """
        t = max(1, len(self.observations))
        if t % self.binding_scale_every:
            return
        L = self.lipschitz_constant
        best_value, best_scale = float("inf"), -1
        for m in range(len(self._stats)):
            cells = self._stats[m]
            if not cells:
                continue
            flats = np.fromiter(cells.keys(), dtype=np.int64, count=len(cells))
            counts = np.fromiter((v[0] for v in cells.values()),
                                 dtype=np.float64, count=len(cells))
            totals = np.fromiter((v[1] for v in cells.values()),
                                 dtype=np.float64, count=len(cells))
            centers = self._centers_from_flats(m, flats)
            gamma = (0.0 if self.sigma == 0.0 else self.sigma * np.sqrt(
                2.0 * self._beta_log_term(t) / counts))
            value = (totals / counts + gamma + L * self.radii[m]
                     + L * np.linalg.norm(centers - x[None, :], axis=1))
            j = int(value.argmin())
            if value[j] < best_value - 1.0e-12:
                best_value, best_scale = float(value[j]), m
        ceiling_binds = best_value >= 1.0 - 1.0e-12
        self._binding_log.append(
            (t, -1 if ceiling_binds else best_scale, len(self._stats)))

    def binding_scale_report(self) -> dict | None:
        """Distribution of the binding scale, overall and over time.

        ``share`` is the fraction of rounds each scale was the binding
        constraint at the selected point; ``ceiling`` is the fraction where no
        cone beat fbar_0 = 1. ``by_decile`` gives the mean binding scale in
        ten equal blocks of rounds, which is what says whether the family is
        doing anything a single member could not.
        """
        if not self.binding_scale or not self._binding_log:
            return None
        scales = np.array([m for _, m, _ in self._binding_log])
        rounds = len(scales)
        ceiling = float((scales < 0).mean())
        share = {}
        for m in range(len(self._stats)):
            share[str(m)] = float((scales == m).mean())
        deciles = []
        for block in np.array_split(scales, 10):
            live = block[block >= 0]
            deciles.append(float(live.mean()) if live.size else float("nan"))
        live = scales[scales >= 0]
        return {"rounds": rounds, "ceiling_share": ceiling,
                "share_by_scale": share,
                "distinct_binding_scales": int(np.unique(live).size)
                if live.size else 0,
                "mean_binding_scale": float(live.mean()) if live.size
                else float("nan"),
                "by_decile": deciles}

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

        before = self._envelope.copy() if self.diagnostics else None
        self._tighten(t, visited)
        if before is not None:
            self._record_propagation(x, before, visited)
        if self.propagation_gap:
            gap = self._envelope_local - self._envelope
            index = int(np.argmin(
                np.linalg.norm(self._grid - x[None, :], axis=1)))
            self._gap_at_query.append(float(gap[index]))
            self._gap_mean.append(float(gap.mean()))
            self._final_fraction = float(np.mean(gap > 1.0e-12))

        self.update(x, reward)
        self._last_point = None

    def _reach_indices(self, z: np.ndarray, reach: float):
        """Flat grid indices that a cone centred at ``z`` could lower.

        With ``Mx`` an upper bound on ``max fbar_t`` and a cone value
        ``const + L||x - z||``, any point with

            ||x - z|| > (Mx - const)/L

        has ``const + L||x-z|| > Mx >= fbar_t(x)``, so its running minimum is
        unchanged. Restricting the update to the axis-aligned box of
        half-width ``reach`` around ``z`` is therefore exact; the box is a
        superset of the ball, which only costs a few extra points.

        Returns ``None`` when the box covers most of the grid, in which case
        the caller should take the dense path rather than pay for index
        construction.
        """
        if reach <= 0.0:
            return np.empty(0, dtype=np.intp)
        axis = self._axis
        lo = np.searchsorted(axis, z - reach, side="left")
        hi = np.searchsorted(axis, z + reach, side="right")
        widths = hi - lo
        if np.any(widths <= 0):
            return np.empty(0, dtype=np.intp)
        if int(np.prod(widths)) > self._grid.shape[0] // 2:
            return None
        flat = (np.arange(lo[0], hi[0]) * self._axis_stride[0]).astype(np.intp)
        for k in range(1, self.dimension):
            step = np.arange(lo[k], hi[k]) * self._axis_stride[k]
            flat = (flat[:, None] + step[None, :]).ravel()
        return flat

    def _tighten(
        self, t: int, visited: list[tuple[int, int, np.ndarray]]
    ) -> None:
        """Apply round ``t``'s tightening to ``self._envelope`` in place.

        Exact incremental tightening: only cells visited at round ``t`` can
        lower the running-min envelope (see the module docstring). The
        ablations of ``lip_ucb_ablations`` override exactly this method, which
        is what makes the one-factor-at-a-time claim checkable.
        """
        L = self.lipschitz_constant
        if self.propagation_gap:
            self._tighten_local(t, visited)
        maximum = self._envelope_max
        for m, flat, z in visited:
            n, total = self._stats[m][flat]
            const = total / n + self._gamma(int(n), t, m) + L * self.radii[m]
            index = self._reach_indices(z, (maximum - const) / L)
            if index is None:                       # box covers most of grid
                dist = np.linalg.norm(self._grid - z[None, :], axis=1)
                np.minimum(self._envelope, const + L * dist,
                           out=self._envelope)
                continue
            if index.size == 0:                     # cone cannot lower anything
                continue
            dist = np.linalg.norm(self._grid[index] - z[None, :], axis=1)
            # Fancy indexing returns a copy, so `out=self._envelope[index]`
            # would write into a temporary and leave the envelope untouched.
            self._envelope[index] = np.minimum(
                self._envelope[index], const + L * dist)
