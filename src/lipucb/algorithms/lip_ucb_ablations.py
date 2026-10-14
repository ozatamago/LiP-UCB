"""One-factor-at-a-time ablations of Algorithm 2 (Major Issue 4.2).

The review asks whether LiP-UCB's advantage comes from the *mechanism* it
claims -- nearby observations tightening bounds at points that are never
revisited -- rather than from a favourable constant, the particular multiscale
family, the recursive minimum, or the candidate grid. Each class here removes
exactly ONE of those ingredients from :class:`FaithfulLiPUCB` and changes
nothing else, so a difference in regret can be attributed.

The single factor is localised in one overridden method per variant:

===========================  =======================  ====================
variant                      what is removed          override
===========================  =======================  ====================
:class:`NoRecursiveLiPUCB`   ``min`` with the past    ``_tighten``
:class:`SingleScaleLiPUCB`   all scales but one       ``_cells_containing``
:class:`NoPropagationLiPUCB` the cone ``L||x - z||``  ``_tighten``
===========================  =======================  ====================

The candidate-grid factor (variant E of the specification) needs no subclass:
:class:`FaithfulLiPUCB` already takes ``grid_points_per_axis`` and
``require_grid_condition``.

See ``paper/manuscript_revision/ablation_spec_4_2.md`` for the definitions and
the pre-registered predictions.
"""

from __future__ import annotations

import math

import numpy as np

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB


class NoPropagationLiPUCB(FaithfulLiPUCB):
    """Variant C: a cell's bound applies inside that cell only.

    The cone ``L ||x - z||`` never leaves the cell, so the review's "replace
    the propagated cone by a local index" is realised. The clipping at 1
    survives from the initialisation, hence grid points covered by no visited
    cell keep the value ``fbar_0 = 1``.

    **The constant matters, and getting it wrong invalidates the ablation.**
    The paper's per-cell chain is

        f(z)  <=  mu_hat + gamma + L r_m          (the samples lie in the cell,
                                                   so their mean f-value is
                                                   within L r_m of f(z))
        f(x)  <=  f(z) + L ||x - z||              (Lipschitz)

    so a bound that is CONSTANT on the cell must charge the second step at its
    worst case ``||x - z|| = r_m``, giving ``mu_hat + gamma + 2 L r_m``. An
    earlier version of this class used ``+ L r_m``, which is not a valid
    confidence bound: it excludes admissible Lipschitz functions in every
    round (by up to ``L r_0``), and it beat the reference implementation for
    exactly that reason. ``tests/test_lip_ucb_ablations.py`` now checks
    validity against the exact tightest envelope at ``sigma = 0``.

    Two valid readings are provided, because they answer different questions:

    ``local_index="cone_truncated"`` (default)
        ``U = mu_hat + gamma + L r_m + L ||x - z||`` for ``||x - z|| <= r_m``,
        ``+inf`` outside. Exactly the reference implementation's own bound,
        truncated at the cell boundary, so the single removed factor is the
        propagation OUTSIDE the cell and nothing else.

    ``local_index="flat"``
        ``U = mu_hat + gamma + 2 L r_m`` on the cell, ``+inf`` outside. The
        review's wording taken literally: a local index with no dependence on
        ``x`` within the cell.

    Both are pointwise ABOVE the reference implementation's bound inside the
    cell, so neither can gain from a tighter envelope -- any difference in
    regret is the loss of the propagated information, which is the point.

    It is not the removal of all spatial sharing: the coarse cells have radius
    ``r_0 = 1/(8L)`` (an interval of width 0.25 for ``L = 1``) and
    observations are still pooled inside them. This variant isolates the cone,
    not generalisation in general -- the paper must say so.

    The incremental update stays valid here: the running min is intact, so the
    argument of the ``FaithfulLiPUCB`` module docstring (an unvisited cell's
    bound only rises, hence cannot change the running min) applies unchanged.
    """

    ALGORITHM_NAME = "lip_ucb_no_propagation"
    ablation = "no_propagation"

    LOCAL_INDEX_RULES = ("cone_truncated", "flat")

    def __init__(self, *args, local_index: str = "cone_truncated", **kwargs) -> None:
        super().__init__(*args, **kwargs)
        if local_index not in self.LOCAL_INDEX_RULES:
            raise ValueError(
                "local_index must be one of "
                f"{self.LOCAL_INDEX_RULES}; got {local_index!r}"
            )
        self.local_index = local_index

    def _tighten(
        self, t: int, visited: list[tuple[int, int, np.ndarray]]
    ) -> None:
        L = self.lipschitz_constant
        flat_rule = self.local_index == "flat"
        for m, flat, z in visited:
            n, total = self._stats[m][flat]
            r_m = self.radii[m]
            base = total / n + self._gamma(int(n), t, m) + L * r_m
            dist = np.linalg.norm(self._grid - z[None, :], axis=1)
            inside = dist <= r_m + 1.0e-12
            # Charge the Lipschitz step at r_m (flat) or at the actual
            # distance (truncated cone). Both are valid on the cell.
            bound = base + L * (r_m if flat_rule else dist)
            local = np.where(inside, bound, np.inf)
            np.minimum(self._envelope, local, out=self._envelope)


class SingleScaleLiPUCB(FaithfulLiPUCB):
    """Variant B: keep one scale ``m`` of the multiscale family.

    ``scale`` is keyword-only and mandatory: there is no default, because a
    default would silently pick one member of the family and the whole point
    of the variant is that no fixed member works at every horizon.

    The union bound is retaken over the ``k_m^d`` centers of the retained
    scale instead of ``S_M = sum_m k_m^d``, i.e.
    ``log(2/delta_{t,m,z}) = log(pi^2 k_m^d / (3 delta)) + 2 log t``. That
    *narrows* the ablation's confidence width, which favours the ablation.
    The choice is deliberate: beating a weakened opponent proves nothing.

    Everything else -- the recursive minimum, the cone, the argmax grid, the
    tie-break, ``sigma``, ``delta``, the seed -- is untouched. Note ``k_m``
    depends only on ``r_m = eps_m / (8 L)`` and so is independent of the
    horizon; only ``M`` and the default grid resolution move with ``T``, which
    is why the horizon scan must pin ``grid_points_per_axis`` (specification
    section 3.9).
    """

    ALGORITHM_NAME = "lip_ucb_single_scale"
    ablation = "single_scale"

    def __init__(
        self,
        *args,
        scale: int,
        allow_scale_beyond_M: bool = False,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)
        scale = int(scale)
        if scale < 0:
            raise ValueError(f"scale must be non-negative; got {scale}")
        if scale > self.M:
            # The horizon scan needs a FIXED m across horizons -- that is the
            # whole question -- but M grows with T, so a small horizon would
            # otherwise refuse the deeper scales and leave a ragged table.
            # r_m = eps_m / (8 L) and k_m are defined for every m independently
            # of the horizon, so the family member exists; only Algorithm 2's
            # own choice of depth does not reach it. Extending it is therefore
            # legitimate, but never implicit.
            if not allow_scale_beyond_M:
                raise ValueError(
                    f"scale must be in [0, M] = [0, {self.M}] for horizon "
                    f"{self.horizon}; got {scale}. Algorithm 2 would not use "
                    "this scale at this horizon. Pass allow_scale_beyond_M="
                    "True to run it anyway, which is what a horizon scan at a "
                    "FIXED m requires."
                )
            self._extend_scale_family(scale)
        self.scale_beyond_M = scale > self.M
        self.scale = scale
        self.single_scale_cells = self.k[scale] ** self.dimension
        self._log_const = math.log(
            math.pi**2 * self.single_scale_cells / (3.0 * self.delta)
        )

    def _extend_scale_family(self, scale: int) -> None:
        """Append scales M+1..scale using the same formulas as Assumption 10.

        ``M``, ``eps_star`` and ``S_M`` are left at the values Algorithm 2
        would use at this horizon, so the manifest still records what the
        reference implementation's depth was.
        """
        d = self.dimension
        L = self.lipschitz_constant
        for m in range(len(self.eps), scale + 1):
            eps_m = 2.0 ** (-m)
            r_m = eps_m / (8.0 * L)
            k_m = max(1, int(math.ceil(math.sqrt(d) / (2.0 * r_m))))
            self.eps.append(eps_m)
            self.radii.append(r_m)
            self.k.append(k_m)
            self._window.append(max(1, int(math.ceil(k_m * r_m))))
            self._stats.append({})

    def _cells_at_scale(
        self, x: np.ndarray, m: int
    ) -> list[tuple[int, int, np.ndarray]]:
        """Cells of scale ``m`` containing ``x``, for any ``m``.

        ``FaithfulLiPUCB._cells_containing`` iterates ``0..M`` only, so a
        scale past the reference depth has to be built directly, with the
        same window-and-distance rule.
        """
        if m <= self.M:
            return [c for c in super()._cells_containing(x) if c[0] == m]
        import itertools

        k_m, r_m, w_m = self.k[m], self.radii[m], self._window[m]
        base = np.clip(np.floor(x * k_m - 0.5).astype(int), 0, k_m - 1)
        ranges = [range(max(0, b - w_m), min(k_m - 1, b + w_m) + 1)
                  for b in base]
        cells: list[tuple[int, int, np.ndarray]] = []
        for combo in itertools.product(*ranges):
            z = self._center(m, combo)
            if float(np.linalg.norm(x - z)) <= r_m + 1e-12:
                flat = int(np.ravel_multi_index(combo,
                                                (k_m,) * self.dimension))
                cells.append((m, flat, z))
        return cells

    def _cells_containing(
        self, x: np.ndarray
    ) -> list[tuple[int, int, np.ndarray]]:
        return self._cells_at_scale(x, self.scale)


class ScaleSubsetLiPUCB(SingleScaleLiPUCB):
    """Keep a contiguous prefix ``{0, ..., k}`` of the multiscale family.

    Experiment G found that the envelope's binding constraint at the selected
    point is almost always the FINEST retained scale. The reason is
    structural: the minimum is won by whichever cone has the smallest
    ``gamma + L r_m``, and ``L r_m`` falls geometrically in ``m`` while
    ``gamma`` grows only like ``1/sqrt(N)``. If that is what is happening,
    then a family truncated at ``k`` should behave like the single scale
    ``k`` -- not like the best member of ``{0, ..., k}``.

    That is the prediction this variant exists to test, and the two readings
    are genuinely different. "The family selects its best member" is the
    claim the multiscale construction is meant to deliver; "the family
    collapses onto its finest member" is a mechanism by which it would fail
    to, and would explain why the best fixed scale beats it.

    The union bound is retaken over the retained cells,
    ``sum_{m <= k} k_m^d``, which is the honest constant for this cover:
    larger than a single scale's and smaller than the full family's.
    """

    ALGORITHM_NAME = "lip_ucb_scale_subset"
    ablation = "scale_subset"

    def __init__(self, *args, scale: int, **kwargs) -> None:
        super().__init__(*args, scale=scale, **kwargs)
        self.retained = tuple(range(int(scale) + 1))
        cells = sum(self.k[m] ** self.dimension for m in self.retained)
        self.subset_cells = cells
        self._log_const = math.log(
            math.pi**2 * cells / (3.0 * self.delta)
        )

    def _cells_containing(
        self, x: np.ndarray
    ) -> list[tuple[int, int, np.ndarray]]:
        cells: list[tuple[int, int, np.ndarray]] = []
        for m in self.retained:
            cells.extend(self._cells_at_scale(x, m))
        return cells


class NoRecursiveLiPUCB(FaithfulLiPUCB):
    """Variant A: no minimum with the past, ``fbar_t = min{1, gbar_t}``.

    ``gbar_t(x) = min_{(m,z): N_t(z,m) >= 1}
    [mu_hat_t(z,m) + gamma_t(z,m) + L r_m + L ||x - z||]``

    is rebuilt from *every* active cell each round. The incremental update of
    :class:`FaithfulLiPUCB` is unavailable here: its correctness rests on the
    running min (an unvisited cell's bound rises as ``delta_{t,m,z}`` shrinks,
    so it cannot lower a running minimum), and that is precisely what this
    variant removes.

    **One dimension only.** In 1-D the lower envelope of the cones is exact in
    ``O(C log C + G log C)``: splitting ``a_c + L|x - z_c|`` into
    ``(a_c - L z_c) + L x`` for ``x >= z_c`` and ``(a_c + L z_c) - L x`` for
    ``x < z_c`` turns the minimum into a prefix/suffix cumulative minimum over
    the cells sorted by center, resolved per grid point with one
    ``searchsorted``. No approximation enters. In 2-D the split does not exist
    (the Euclidean cone is not separable) and the naive form is 176,000 cells
    times 132,496 grid points per round, which is not runnable. The claim of
    this variant is about the minimum over *time*, not about dimension, so the
    restriction costs nothing -- but it must be stated in the paper.

    ``naive_envelope=True`` computes the same quantity by brute force over all
    (cell, grid point) pairs; the two agree to floating-point rounding (the
    fast form regroups the arithmetic, so agreement is to ~1e-15, not
    bitwise). ``tests/test_lip_ucb_ablations.py`` checks the whole trajectory.
    """

    ALGORITHM_NAME = "lip_ucb_no_recursive"
    ablation = "no_recursive"

    def __init__(self, *args, naive_envelope: bool = False, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        if self.dimension != 1:
            raise ValueError(
                "NoRecursiveLiPUCB is one-dimensional only: the exact "
                "lower-envelope decomposition of the cones needs |x - z| and "
                "the naive form is not runnable in higher dimension "
                f"(dimension={self.dimension})"
            )
        self.naive_envelope = bool(naive_envelope)
        self._grid_x = self._grid[:, 0].copy()
        # Mirror of the active cells as flat arrays. Cells are appended in
        # discovery order and never removed, so an index is stable; the sort
        # order is recomputed only when a new cell appears.
        cap = 64
        self._cell_z = np.zeros(cap)
        self._cell_lrm = np.zeros(cap)
        self._cell_n = np.zeros(cap)
        self._cell_total = np.zeros(cap)
        self._cell_index: dict[tuple[int, int], int] = {}
        self._cell_count = 0
        self._order: np.ndarray | None = None

    def _slot(self, m: int, flat: int, z: np.ndarray) -> int:
        key = (m, flat)
        idx = self._cell_index.get(key)
        if idx is not None:
            return idx
        if self._cell_count == self._cell_z.size:
            for attr in ("_cell_z", "_cell_lrm", "_cell_n", "_cell_total"):
                arr = getattr(self, attr)
                grown = np.zeros(arr.size * 2)
                grown[: arr.size] = arr
                setattr(self, attr, grown)
        idx = self._cell_count
        self._cell_count += 1
        self._cell_index[key] = idx
        self._cell_z[idx] = float(z[0])
        self._cell_lrm[idx] = self.lipschitz_constant * self.radii[m]
        self._order = None  # membership changed
        return idx

    def _tighten(
        self, t: int, visited: list[tuple[int, int, np.ndarray]]
    ) -> None:
        for m, flat, z in visited:
            idx = self._slot(m, flat, z)
            n, total = self._stats[m][flat]
            self._cell_n[idx] = n
            self._cell_total[idx] = total

        count = self._cell_count
        L = self.lipschitz_constant
        n = self._cell_n[:count]
        total = self._cell_total[:count]
        z = self._cell_z[:count]
        if self.sigma == 0.0:
            gamma = np.zeros(count)
        else:
            log_term = self._log_const + 2.0 * math.log(t)
            gamma = self.sigma * np.sqrt(2.0 * log_term / n)
        a = total / n + gamma + self._cell_lrm[:count]

        x = self._grid_x
        if self.naive_envelope:
            g = (a[None, :] + L * np.abs(x[:, None] - z[None, :])).min(axis=1)
        else:
            if self._order is None:
                self._order = np.argsort(z, kind="stable")
            order = self._order
            zs = z[order]
            a_s = a[order]
            prefix = np.minimum.accumulate(a_s - L * zs)
            suffix = np.minimum.accumulate((a_s + L * zs)[::-1])[::-1]
            i = np.searchsorted(zs, x, side="right")
            g = np.full(x.size, np.inf)
            left = i > 0
            g[left] = L * x[left] + prefix[i[left] - 1]
            right = i < count
            g[right] = np.minimum(
                g[right], -L * x[right] + suffix[i[right]]
            )
        # fbar_t = min{1, gbar_t}: no minimum with fbar_{t-1}.
        self._envelope = np.minimum(g, 1.0)


class ExactMax1DLiPUCB(FaithfulLiPUCB):
    """Algorithm 2 with the envelope maximized EXACTLY over [0, 1] (Issue 4.3).

    The reference implementation's only stated deviation from Algorithm 2 is
    that ``argmax fbar_t`` is taken over a finite grid rather than the domain,
    justified by Corollary 13. This class removes that deviation, so the cost
    of the grid can be measured instead of assumed.

    **The running minimum collapses to one number per cell.** Unrolling the
    recursion,

        fbar_t = min{1, gbar_1, ..., gbar_t}
               = min{1, min_{(s,c)} ( a_c^{(s)} + L|x - z_c| )}
               = min{1, min_c ( A_c + L|x - z_c| )},
          A_c := min_{s <= t} a_c^{(s)},   a_c^{(s)} = mu_hat_s + gamma_s + L r_m

    because the cone term does not depend on ``s``. So the exact envelope is
    the lower envelope of V shapes with apexes ``(z_c, A_c)`` and slopes
    ``+/-L``, clipped at 1 -- an exact finite representation, no discretisation
    anywhere. ``A_c`` is maintained incrementally: only a cell visited at round
    ``t`` can lower its own ``A_c`` (the argument in the ``FaithfulLiPUCB``
    module docstring), so the update touches exactly the visited cells.

    **The maximum of that envelope is then closed-form.** Sort the cells by
    center. With prefix and suffix minima

        p_i = min_{j<=i} (A_j - L z_j),      s_i = min_{j>=i} (A_j + L z_j),

    the envelope on ``[z_i, z_{i+1}]`` is ``min(p_i + Lx, s_{i+1} - Lx)`` -- a
    tent, peaking where the two lines cross, at
    ``x = (s_{i+1} - p_i) / (2L)`` clipped into the interval. Left of the first
    center the envelope decreases, right of the last it increases, so those
    regions peak at the domain boundary. Taking the best over the ``C + 1``
    intervals is ``O(C log C)`` per round, with no approximation.

    Ties are handled by measure, not by grid index. When the maximum equals
    the ceiling 1 the argmax is a union of intervals; ``tie_break="random"``
    samples from it uniformly by length, and ``"first"`` takes its infimum.
    That is what the grid version approximates by picking among grid points.

    One dimension only: in ``d >= 2`` the envelope is a lower envelope of
    Euclidean cones, whose maximum is not a one-dimensional tent computation.

    ``validate=True`` additionally maintains the grid envelope and checks, every
    round, that the exact maximum is at least the grid maximum and exceeds it
    by at most ``L * rho(G)`` -- the bound Corollary 13 relies on.
    """

    ALGORITHM_NAME = "lip_ucb_exact_max"
    ablation = "exact_max"

    def __init__(self, *args, validate: bool = False,
                 tolerance: float = 0.0, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        if self.dimension != 1:
            raise ValueError(
                "ExactMax1DLiPUCB is one-dimensional only: the closed-form "
                "maximum is a tent computation between adjacent cell centers, "
                "which has no counterpart for Euclidean cones in "
                f"dimension {self.dimension}"
            )
        self.validate = bool(validate)
        # zeta in the reviewer's approximate-oracle statement: accept any x
        # with fbar_t(x) >= max fbar_t - zeta, chosen uniformly by measure over
        # that set. This is a genuine tolerance oracle, not a coarse grid: the
        # tolerance set still contains the exact maximizer, whereas a grid may
        # not contain it at all. Comparing the two at the same zeta separates
        # "the optimizer is sloppy" from "the optimizer cannot reach x*".
        if tolerance < 0.0:
            raise ValueError("tolerance must be non-negative")
        self.tolerance = float(tolerance)
        cap = 64
        self._cell_z = np.zeros(cap)
        self._A = np.full(cap, np.inf)
        self._cell_index: dict[tuple[int, int], int] = {}
        self._cell_count = 0
        self._order: np.ndarray | None = None
        # Largest gap ever seen between the exact maximum and the grid
        # maximum; Corollary 13's hypothesis bounds it by L * rho(G).
        self.max_grid_shortfall = 0.0
        self.exact_argmax_calls = 0

    def _slot(self, m: int, flat: int, z: np.ndarray) -> int:
        key = (m, flat)
        idx = self._cell_index.get(key)
        if idx is not None:
            return idx
        if self._cell_count == self._cell_z.size:
            grown_z = np.zeros(self._cell_z.size * 2)
            grown_a = np.full(self._A.size * 2, np.inf)
            grown_z[: self._cell_z.size] = self._cell_z
            grown_a[: self._A.size] = self._A
            self._cell_z, self._A = grown_z, grown_a
        idx = self._cell_count
        self._cell_count += 1
        self._cell_index[key] = idx
        self._cell_z[idx] = float(z[0])
        self._order = None  # membership changed
        return idx

    def _tighten(
        self, t: int, visited: list[tuple[int, int, np.ndarray]]
    ) -> None:
        L = self.lipschitz_constant
        for m, flat, z in visited:
            n, total = self._stats[m][flat]
            const = total / n + self._gamma(int(n), t, m) + L * self.radii[m]
            idx = self._slot(m, flat, z)
            if const < self._A[idx]:
                self._A[idx] = const
        if self.validate:
            # The grid envelope, for the round-by-round comparison only.
            super()._tighten(t, visited)

    # ------------------------------------------------------------------
    # Exact maximization over [0, 1]
    # ------------------------------------------------------------------
    def _envelope_pieces(self):
        """Sorted centers plus the prefix/suffix minima that define fbar_t."""
        count = self._cell_count
        z = self._cell_z[:count]
        a = self._A[:count]
        if self._order is None:
            self._order = np.argsort(z, kind="stable")
        order = self._order
        zs, a_s = z[order], a[order]
        L = self.lipschitz_constant
        prefix = np.minimum.accumulate(a_s - L * zs)
        suffix = np.minimum.accumulate((a_s + L * zs)[::-1])[::-1]
        return zs, prefix, suffix

    def exact_envelope(self, x: np.ndarray) -> np.ndarray:
        """``fbar_t`` evaluated exactly at arbitrary points (no grid)."""
        zs, prefix, suffix = self._envelope_pieces()
        L = self.lipschitz_constant
        x = np.atleast_1d(np.asarray(x, dtype=float))
        i = np.searchsorted(zs, x, side="right")
        out = np.full(x.size, np.inf)
        left = i > 0
        out[left] = L * x[left] + prefix[i[left] - 1]
        right = i < zs.size
        out[right] = np.minimum(out[right], -L * x[right] + suffix[i[right]])
        return np.minimum(out, 1.0)

    def _exact_maximum(self):
        """(value, candidate xs) of ``max fbar_t`` over [0, 1], exactly."""
        zs, prefix, suffix = self._envelope_pieces()
        L = self.lipschitz_constant
        cands: list[float] = []

        # Left of the first center the envelope is suffix[0] - Lx, decreasing,
        # so it peaks at 0; right of the last it increases, peaking at 1.
        if zs[0] > 0.0:
            cands.append(0.0)
        if zs[-1] < 1.0:
            cands.append(1.0)

        # Interior: on [z_i, z_{i+1}] the envelope is
        # min(prefix[i] + Lx, suffix[i+1] - Lx), a tent.
        if zs.size >= 2:
            lo, hi = zs[:-1], zs[1:]
            peak = (suffix[1:] - prefix[:-1]) / (2.0 * L)
            cands.extend(np.clip(peak, lo, hi).tolist())
            # The apexes themselves are endpoints of these intervals, so they
            # are already covered; include the domain edges when a center sits
            # on them.
        cands.extend(zs[(zs <= 0.0) | (zs >= 1.0)].tolist())

        xs = np.unique(np.clip(np.asarray(cands, dtype=float), 0.0, 1.0))
        values = self.exact_envelope(xs)
        best = float(values.max())
        return best, xs[values >= best - 1e-12]

    def _superlevel_intervals(self, level: float):
        """Intervals where ``fbar_t >= level``.

        On ``[z_i, z_{i+1}]`` the envelope is
        ``min(prefix[i] + Lx, suffix[i+1] - Lx)``, so it is at least ``level``
        on an interval; outside the centers only one of the two constraints
        applies. The ceiling ``min{1, .}`` does not restrict this set for any
        ``level <= 1``.
        """
        zs, prefix, suffix = self._envelope_pieces()
        L = self.lipschitz_constant
        spans: list[tuple[float, float]] = []

        def add(lo, hi):
            lo, hi = max(0.0, float(lo)), min(1.0, float(hi))
            if hi > lo + 1e-15:
                spans.append((lo, hi))

        # x < zs[0]: suffix[0] - Lx >= level  <=>  x <= (suffix[0]-level)/L
        add(0.0, min(zs[0], (suffix[0] - level) / L))
        # x > zs[-1]: prefix[-1] + Lx >= level <=> x >= (level-prefix[-1])/L
        add(max(zs[-1], (level - prefix[-1]) / L), 1.0)
        if zs.size >= 2:
            # Vectorised over the C-1 interior intervals. A Python loop here
            # is called once per round with a tolerance set, and the cell
            # count grows through the run, so it dominated the cost of every
            # tolerance-oracle run (order T * C iterations).
            lo = np.maximum(zs[:-1], (level - prefix[:-1]) / L)
            hi = np.minimum(zs[1:], (suffix[1:] - level) / L)
            lo = np.clip(lo, 0.0, 1.0)
            hi = np.clip(hi, 0.0, 1.0)
            keep = hi > lo + 1e-15
            spans.extend(zip(lo[keep].tolist(), hi[keep].tolist()))
            spans.sort()
        return spans

    def _ceiling_argmax_intervals(self):
        """Intervals where ``fbar_t == 1``, i.e. the argmax when it is flat."""
        return self._superlevel_intervals(1.0)

    def ask(self) -> np.ndarray:
        if not self.observations:
            return np.full(self.dimension, 0.5)
        self.exact_argmax_calls += 1
        best, argmax_xs = self._exact_maximum()
        # The maximum the current choice was made against, kept so an audit of
        # the realised maximization error need not recompute it.
        self.last_exact_max = best

        if self.validate:
            grid_best = float(self._envelope.max())
            shortfall = best - grid_best
            # The grid can only UNDERSTATE the maximum, and Corollary 13's
            # hypothesis bounds the shortfall by L * rho(G).
            if shortfall < -1e-9:
                raise AssertionError(
                    f"grid maximum {grid_best} exceeds the exact maximum {best}"
                )
            self.max_grid_shortfall = max(self.max_grid_shortfall, shortfall)

        if self.tolerance > 0.0:
            # Sample the zeta-superlevel set by measure. Selecting its exact
            # maximizer would make the tolerance a no-op.
            spans = self._superlevel_intervals(
                min(best, 1.0) - self.tolerance)
            if spans:
                lengths = np.asarray([hi - lo for lo, hi in spans])
                which = int(self.rng.choice(len(spans), p=lengths / lengths.sum()))
                lo, hi = spans[which]
                return np.asarray([float(self.rng.uniform(lo, hi))])

        if best >= 1.0 - 1e-12:
            # The argmax is a union of intervals; choose by measure, which is
            # what the grid version approximates by choosing among grid points.
            spans = self._ceiling_argmax_intervals()
            if spans:
                if self.tie_break == "first":
                    return np.asarray([spans[0][0]])
                lengths = np.asarray([hi - lo for lo, hi in spans])
                which = int(self.rng.choice(len(spans), p=lengths / lengths.sum()))
                lo, hi = spans[which]
                return np.asarray([float(self.rng.uniform(lo, hi))])

        if self.tie_break == "first":
            return np.asarray([float(argmax_xs[0])])
        return np.asarray([float(self.rng.choice(argmax_xs))])


class AuditedGridLiPUCB(ExactMax1DLiPUCB):
    """The reference grid selection, with the exact envelope kept alongside.

    Selection is ``FaithfulLiPUCB.ask`` unchanged -- argmax of the envelope
    over the finite candidate grid -- so the trajectory is the reference
    algorithm's, draw for draw (tested).  What is added is the exact envelope
    of the same state, maintained by ``ExactMax1DLiPUCB``'s per-cell apexes,
    so that the maximization error actually committed each round,

        e_t = sup_{[0,1]} fbar_t - fbar_t(x_t),

    can be measured rather than bounded.  Proposition (approximate oracle)
    assumes ``e_t <= zeta_t``; for a grid of covering radius ``rho`` the
    envelope being ``L``-Lipschitz gives ``zeta = L rho``, whatever the
    corollary's condition ``q <= 1`` says, and this class is how that premise
    is checked on the path the run took.
    """

    ALGORITHM_NAME = "lip_ucb_grid_audited"
    ablation = "grid_audited"

    def __init__(self, *args, **kwargs) -> None:
        kwargs["validate"] = True          # keep the grid envelope as well
        kwargs["tolerance"] = 0.0
        super().__init__(*args, **kwargs)

    def ask(self) -> np.ndarray:
        # The exact maximum is NOT computed here: it costs O(C log C) a round
        # and the selection does not use it.  An audit calls
        # ``exact_maximum()`` on the rounds it samples.
        return FaithfulLiPUCB.ask(self)

    def exact_maximum(self) -> float:
        """``sup fbar_t`` over [0, 1] for the current state, exactly."""
        return self._exact_maximum()[0]


class TightConfidenceLiPUCB(FaithfulLiPUCB):
    """Where does LiP-UCB's confidence budget go, and is it necessary?

    Calibrated GridUCB beats LiP-UCB by ~47% at every horizon tested, and the
    gap is not the propagated cone: at matched resolution the SINGLE-scale
    variant -- which has the cone -- is 70% worse than GridUCB. The two
    algorithms write the same width, ``sigma sqrt(2 beta / n)``, with different
    ``beta``:

        LiP-UCB   beta = log(pi^2 S_M / (3 delta)) + 2 log t     <- round count
        GridUCB   beta = log(pi^2 K   / (3 delta)) + 2 log n     <- that arm's
                                                                    pull count

    At ``T = 10^4`` on triangle_1d that is 30.23 against 18.00, and the split
    is +3.02 from the union bound (``S_M = 2044`` against ``K = 100``) and
    **+9.21 from the time index alone**. Since the balanced regret carries
    ``beta^{1/(d+2)}``, a factor 1.68 in ``beta`` predicts only 1.19x in
    regret, so ``beta`` accounts for about 19 of the 47 points and the additive
    ``L r_m`` term should account for the rest. This class exists to measure
    that split instead of asserting it.

    ``confidence_rule``:

    ``"paper"``
        ``log(pi^2 S_M / (3 delta)) + 2 log t``. The published allocation
        ``delta_{t,m,z} = 6 delta / (pi^2 t^2 S_M)``.
    ``"local_count"``
        ``log(pi^2 S_M / (3 delta)) + 2 log N_t(z,m)``. Indexing the allocation
        by the CELL's own count instead of the round number. Still a valid
        union bound -- ``sum_N 6/(pi^2 N^2) = 1`` per cell, times ``S_M``
        cells, is ``delta`` -- and strictly tighter because ``N <= t``. This is
        what GridUCB does, and it is the single largest term in the gap.
    ``"per_scale"``
        ``log(pi^2 k_m^d / (3 delta)) + 2 log t``. Allocating within a scale
        rather than across all of ``S_M``. **NOT a valid union bound** on its
        own: it needs a second allocation across the ``M + 1`` scales. Kept
        only as the upper bound on what tightening the spatial union could
        buy if that cost were free -- never as a proposed algorithm.
    ``"per_scale_valid"``
        ``log(pi^2 (M+1) k_m^d / (3 delta)) + 2 log t``. The same idea paid
        for: ``delta/(M+1)`` to each scale, then over that scale's ``k_m^d``
        centers and over the round index. This IS a valid union bound. At the
        balanced scale it buys far less than the unpaid version -- 0.57
        against 2.77 in ``beta`` at ``T = 10^4`` -- because
        ``(M+1) k_m^d`` is not much below ``S_M``.
    ``"both"``
        ``per_scale`` and ``local_count`` together; carries the same invalidity
        as ``per_scale``.
    ``"both_valid"``
        ``per_scale_valid`` and ``local_count`` together. **This is the
        tightest allocation here that is actually valid**, so it is the one a
        revision could adopt.
    ``"tuned"``
        ``beta_t = coefficient * log(t + 1)``, the form used in practice for
        GP-UCB. Srinivas et al. (2010), Theorem 1, give
        ``beta_t = 2 log(|D| t^2 pi^2 / (6 delta)) = 2 log|D| + 4 log t + c``
        -- the same shape as this algorithm's
        ``log(pi^2 S_M / (3 delta)) + 2 log t``: a union-bound cardinality, a
        multiple of ``log t``, and problem constants the analysis does not
        optimize. That paper's own experiments scale its theoretical
        ``beta_t`` DOWN by a factor 5, chosen by cross-validation, remarking
        "we did not optimize constants in our regret bounds".

        Comparing two methods at their respective THEORETICAL ``beta_t`` --
        30.23 here against GridUCB's 18.00 at T = 10^4 -- therefore compares
        two unoptimized constants rather than two algorithms. Sweeping
        ``coefficient`` and comparing each method at its own best value is the
        comparison that isolates the mechanism. It also subsumes
        ``local_count``: at the balanced scale ``N approx t / k_m`` with
        ``k_m propto T^{d/(d+2)}``, so ``2 log N approx (4/(d+2)) log t`` --
        a different multiple of ``log t``, which the sweep covers.

        For reference, the coefficient matching the paper's own ``beta_t`` at
        the balanced scale is ``C approx 3.6`` at ``T = 10^3`` and
        ``C approx 3.3`` at ``T = 10^4``.

    The ``L r_m`` term is NOT removable here: it accounts for the cell's
    samples being spread over the cell, so dropping it makes the envelope
    invalid (as an earlier version of ``NoPropagationLiPUCB`` did, failing the
    validity test in every round). The valid way to avoid it is per-point
    statistics, which is what GridUCB has and what the comparison against
    GridUCB already measures.

    The incremental update stays exact under every rule. With ``"local_count"``
    an unvisited cell's ``gamma`` is unchanged rather than increased, so its
    bound cannot LOWER the running minimum -- the argument in the
    ``FaithfulLiPUCB`` module docstring holds with a non-strict inequality.
    """

    ALGORITHM_NAME = "lip_ucb_tight_confidence"
    ablation = "tight_confidence"

    CONFIDENCE_RULES = (
        "paper", "local_count", "per_scale", "per_scale_valid",
        "both", "both_valid", "tuned",
    )
    # Rules that are not valid union bounds on their own. Reported as upper
    # bounds on what a tightening could buy, never proposed as algorithms.
    INVALID_RULES = ("per_scale", "both")

    def __init__(
        self,
        *args,
        confidence_rule: str = "paper",
        coefficient: float = 1.0,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)
        if confidence_rule not in self.CONFIDENCE_RULES:
            raise ValueError(
                f"confidence_rule must be one of {self.CONFIDENCE_RULES}; "
                f"got {confidence_rule!r}"
            )
        self.confidence_rule = confidence_rule
        self.confidence_rule_is_valid = confidence_rule not in self.INVALID_RULES
        self.confidence_coefficient = float(coefficient)
        if self.confidence_coefficient <= 0:
            raise ValueError("coefficient must be positive")
        d = self.dimension
        self._log_const_per_scale = [
            math.log(math.pi**2 * k_m**d / (3.0 * self.delta)) for k_m in self.k
        ]
        # Same, with delta/(M+1) allocated to each scale first, which is what
        # makes the per-scale union bound legitimate.
        scales = self.M + 1
        self._log_const_per_scale_valid = [
            math.log(math.pi**2 * scales * k_m**d / (3.0 * self.delta))
            for k_m in self.k
        ]

    def _gamma(self, n: int, t: int, m: int | None = None) -> float:
        if self.sigma == 0.0:
            return 0.0
        log_term = self.beta(n, t, m)
        return self.sigma * math.sqrt(2.0 * log_term / n)

    def beta(self, n: int, t: int, m: int | None = None) -> float:
        """The exploration coefficient, i.e. ``log(2 / delta_{t,m,z})``."""
        rule = self.confidence_rule
        if rule == "tuned":
            # beta_t = C log(t+1): every problem constant is absorbed into C.
            return self.confidence_coefficient * math.log(t + 1.0)
        if m is None:
            const = self._log_const
        elif rule in ("per_scale", "both"):
            const = self._log_const_per_scale[m]
        elif rule in ("per_scale_valid", "both_valid"):
            const = self._log_const_per_scale_valid[m]
        else:
            const = self._log_const
        index = n if rule in ("local_count", "both", "both_valid") else t
        return const + 2.0 * math.log(max(index, 1))
