"""Tests for the faithful Algorithm 2 implementation.

The key test verifies, round by round, that the incremental envelope update
(only cells visited this round) is bit-identical to a naive recomputation of
``fbar_t = min{1, min_{s<=t} gbar_s}`` over ALL active cells with the current
round's confidence radii.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB


def _make(dim: int, horizon: int, grid: int, sigma: float = 0.1) -> FaithfulLiPUCB:
    return FaithfulLiPUCB(
        bounds=tuple(((0.0, 1.0),) * dim),
        rng=np.random.default_rng(0),
        horizon=horizon,
        lipschitz_constant=1.0,
        sigma=sigma,
        delta=0.05,
        grid_points_per_axis=grid,
        # These tests check envelope bookkeeping, not the regret guarantee, so
        # they deliberately use grids coarser than Appendix D's spacing rule.
        require_grid_condition=False,
    )


def _naive_envelope(algo: FaithfulLiPUCB, t: int, prev: np.ndarray) -> np.ndarray:
    """min{1, prev, gbar_t} recomputed over every active cell (Algorithm 2)."""
    L = algo.lipschitz_constant
    gbar = np.full(algo._grid.shape[0], math.inf)
    for m in range(algo.M + 1):
        k_m = algo.k[m]
        for flat, (n, total) in algo._stats[m].items():
            combo = np.unravel_index(flat, (k_m,) * algo.dimension)
            z = (np.asarray(combo, dtype=float) + 0.5) / k_m
            const = total / n + algo._gamma(int(n), t) + L * algo.radii[m]
            dist = np.linalg.norm(algo._grid - z[None, :], axis=1)
            gbar = np.minimum(gbar, const + L * dist)
    return np.minimum(prev, np.minimum(1.0, gbar))


def test_cover_every_point_lies_in_a_cell_at_every_scale() -> None:
    algo = _make(dim=2, horizon=200, grid=41)
    rng = np.random.default_rng(1)
    for x in rng.uniform(0.0, 1.0, size=(200, 2)):
        cells = algo._cells_containing(x)
        scales = {m for m, _, _ in cells}
        assert scales == set(range(algo.M + 1))
        for m, _, z in cells:
            assert np.linalg.norm(x - z) <= algo.radii[m] + 1e-9


def test_incremental_update_matches_naive_recomputation() -> None:
    horizon = 60
    algo = _make(dim=2, horizon=horizon, grid=31)
    rng = np.random.default_rng(2)
    f = lambda x: float(max(0.0, 1.0 - np.linalg.norm(x - np.array([0.3, 0.7]))))

    naive = np.ones(algo._grid.shape[0])
    for t in range(1, horizon + 1):
        x = algo.pull(t)
        y = f(x) + rng.normal(0.0, algo.sigma)
        algo.receive_reward(t, y)
        naive = _naive_envelope(algo, t, naive)
        assert np.array_equal(algo._envelope, naive), f"mismatch at round {t}"


def test_sigma_zero_gives_zero_confidence_radius() -> None:
    algo = _make(dim=1, horizon=50, grid=101, sigma=0.0)
    assert algo._gamma(1, 10) == 0.0


def test_rejects_non_unit_cube() -> None:
    with pytest.raises(ValueError):
        FaithfulLiPUCB(
            bounds=((0.0, 2.0),),
            rng=np.random.default_rng(0),
            horizon=10,
        )


def _all_centers(algo: FaithfulLiPUCB, m: int) -> np.ndarray:
    k_m = algo.k[m]
    axis = (np.arange(k_m) + 0.5) / k_m
    mesh = np.meshgrid(*([axis] * algo.dimension), indexing="ij")
    return np.stack([g.ravel() for g in mesh], axis=1)


def _exhaustive_cells(algo: FaithfulLiPUCB, x: np.ndarray) -> set[tuple[int, int]]:
    found: set[tuple[int, int]] = set()
    for m in range(algo.M + 1):
        centers = _all_centers(algo, m)
        dist = np.linalg.norm(centers - x[None, :], axis=1)
        for flat in np.flatnonzero(dist <= algo.radii[m] + 1e-12):
            found.add((m, int(flat)))
    return found


def test_window_is_one_for_all_paper_settings() -> None:
    """For every experimental configuration of the paper the widened window
    equals 1, i.e., the fixed implementation is step-for-step identical to
    the original +/-1 implementation. This pins down the justification for
    reusing the already-completed 2D Gaussian results."""
    for dim, L in [
        (1, 0.3),
        (1, 1.0),
        (1, 2.0 * math.pi),
        (2, 0.3),
        (2, 1.0),
        (2, 2.0 * math.pi),
    ]:
        algo = FaithfulLiPUCB(
            bounds=tuple(((0.0, 1.0),) * dim),
            rng=np.random.default_rng(0),
            horizon=10000,
            lipschitz_constant=L,
            grid_points_per_axis=11,
            require_grid_condition=False,
        )
        assert all(w == 1 for w in algo._window), (dim, L, algo._window)


def test_adversarial_L_matches_exhaustive_scan() -> None:
    """d=2, L=0.36 places k_0 * r_0 = 1.0417 > 1, where the old +/-1 window
    provably missed containing cells. The widened window must agree with an
    exhaustive scan over every lattice center at every scale."""
    algo = FaithfulLiPUCB(
        bounds=((0.0, 1.0), (0.0, 1.0)),
        rng=np.random.default_rng(0),
        horizon=10000,
        lipschitz_constant=0.36,
        grid_points_per_axis=11,
        require_grid_condition=False,
    )
    assert any(w > 1 for w in algo._window)
    rng = np.random.default_rng(3)
    for x in rng.uniform(0.0, 1.0, size=(400, 2)):
        got = {(m, flat) for m, flat, _ in algo._cells_containing(x)}
        assert got == _exhaustive_cells(algo, x)


def test_argmax_grid_records_spacing_and_covering_radius():
    """The default grid satisfies the finite-grid corollary's hypothesis."""
    import math

    for d, L in ((1, 1.0), (1, 2.0 * math.pi), (2, 1.0)):
        algo = FaithfulLiPUCB(
            bounds=tuple([(0.0, 1.0)] * d),
            rng=np.random.default_rng(0),
            horizon=10_000,
            lipschitz_constant=L,
            sigma=0.1,
        )
        eps_M = algo.eps[algo.M]
        assert algo.grid_spacing == pytest.approx(1.0 / (algo.grid_points_per_axis - 1))
        assert algo.covering_radius == pytest.approx(
            algo.grid_spacing * math.sqrt(d) / 2.0
        )
        # Spacing condition of Appendix D.
        assert L * algo.grid_spacing * math.sqrt(d) <= eps_M / 4.0 + 1e-12
        # Hypothesis of the finite-grid corollary, with the factor-2 margin.
        assert algo.covering_radius <= eps_M / (8.0 * L) + 1e-12


def test_too_coarse_manual_argmax_grid_is_rejected():
    """A manually supplied grid is not exempt from the spacing condition."""
    with pytest.raises(ValueError, match="argmax grid too coarse"):
        FaithfulLiPUCB(
            bounds=((0.0, 1.0),),
            rng=np.random.default_rng(0),
            horizon=10_000,
            lipschitz_constant=1.0,
            sigma=0.1,
            grid_points_per_axis=8,
        )
