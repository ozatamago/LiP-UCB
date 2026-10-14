"""Tests for the Major Issue 4.2 ablations.

Each variant must remove exactly ONE ingredient of Algorithm 2 and leave
everything else bit-for-bit identical to the reference implementation --
otherwise a regret difference cannot be attributed to the ingredient. The
tests below therefore check both halves: that the intended factor changed, and
that nothing else did.

See ``paper/manuscript_revision/ablation_spec_4_2.md``.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from lipucb.algorithms.lip_ucb_ablations import (
    ExactMax1DLiPUCB,
    NoPropagationLiPUCB,
    NoRecursiveLiPUCB,
    SingleScaleLiPUCB,
)
from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.experiment.registry import make_algorithm, make_benchmark

def _make(cls, dim=1, horizon=400, grid=129, sigma=0.1, **extra):
    return cls(
        bounds=tuple(((0.0, 1.0),) * dim),
        rng=np.random.default_rng(0),
        horizon=horizon,
        grid_points_per_axis=grid,
        lipschitz_constant=1.0,
        sigma=sigma,
        delta=0.05,
        require_grid_condition=False,
        **extra,
    )


def _drive(algo, steps, noise=0.0):
    """Run a deterministic triangle-function trajectory and collect actions."""
    rng = np.random.default_rng(12345)
    actions = []
    for t in range(1, steps + 1):
        x = algo.pull(t)
        actions.append(x.copy())
        value = 1.0 - 2.0 * abs(float(x[0]) - 0.3)
        algo.receive_reward(t, value + noise * rng.standard_normal())
    return np.asarray(actions)


# ----------------------------------------------------------------------
# Shared: only one factor differs from the reference
# ----------------------------------------------------------------------
_SHARED_ATTRS = (
    "M",
    "S_M",
    "eps_star",
    "grid_points_per_axis",
    "grid_spacing",
    "covering_radius",
    "sigma",
    "delta",
    "lipschitz_constant",
    "tie_break",
)


@pytest.mark.parametrize(
    "cls, extra, changed",
    [
        (NoPropagationLiPUCB, {}, set()),
        (NoRecursiveLiPUCB, {}, set()),
        # The single-scale variant retakes the union bound over k_m^d, which
        # is its own factor; S_M itself is still recorded unchanged.
        (SingleScaleLiPUCB, {"scale": 3}, {"log_const"}),
    ],
)
def test_variants_share_every_other_parameter(cls, extra, changed) -> None:
    reference = _make(FaithfulLiPUCB)
    variant = _make(cls, **extra)
    for attr in _SHARED_ATTRS:
        assert getattr(variant, attr) == getattr(reference, attr), attr
    assert variant.k == reference.k
    assert variant.radii == reference.radii
    assert variant.eps == reference.eps
    np.testing.assert_array_equal(variant._grid, reference._grid)
    if "log_const" not in changed:
        assert variant.log_const == reference.log_const
    assert variant.ablation is not None
    assert variant.name != reference.name


# ----------------------------------------------------------------------
# Variant C: no propagation
# ----------------------------------------------------------------------
def test_no_propagation_leaves_uncovered_points_at_one() -> None:
    algo = _make(NoPropagationLiPUCB)
    algo.pull(1)
    algo.receive_reward(1, 0.4)

    x0 = 0.5  # Algorithm 2's arbitrary first point is the domain center.
    reach = max(algo.radii)  # r_0; a visited cell reaches at most r_0 from z
    dist = np.abs(algo._grid[:, 0] - x0)
    far = dist > 2.0 * reach + 1e-12
    assert far.any()
    np.testing.assert_allclose(algo._envelope[far], 1.0)
    # ... and something DID come down, so the test is not vacuous.
    assert (algo._envelope < 1.0 - 1e-9).any()


def test_no_propagation_flat_rule_is_constant_inside_each_cell() -> None:
    """The "flat" rule's contribution must not depend on x within the cell."""
    algo = _make(NoPropagationLiPUCB, local_index="flat")
    algo.pull(1)
    algo.receive_reward(1, 0.4)
    lowered = algo._envelope[algo._envelope < 1.0 - 1e-9]
    # One round visits one cell per scale, so the envelope takes at most M+1
    # distinct values -- never a continuum of cone values.
    assert len(np.unique(np.round(lowered, 12))) <= algo.M + 1


def test_no_propagation_rejects_an_unknown_local_index() -> None:
    with pytest.raises(ValueError, match="local_index must be one of"):
        _make(NoPropagationLiPUCB, local_index="bare")


@pytest.mark.parametrize("local_index", ["cone_truncated", "flat"])
def test_no_propagation_is_never_tighter_than_the_reference(local_index) -> None:
    """Both valid rules sit ABOVE the reference bound inside the cell.

    This is what makes the ablation informative. A local index that is
    *tighter* than the reference would win for a reason that has nothing to do
    with propagation -- which is exactly what the first version of this class
    did, with the invalid constant L r_m in place of 2 L r_m.
    """
    variant = _make(NoPropagationLiPUCB, local_index=local_index)
    reference = _make(FaithfulLiPUCB)
    bench_rng = np.random.default_rng(4)
    for t in range(1, 41):
        # Drive BOTH from the same action so the envelopes are comparable.
        x = reference.pull(t)
        variant._last_point = x.copy()  # impose the action, don't choose it
        reward = 1.0 - 2.0 * abs(float(x[0]) - 0.3) + 0.1 * bench_rng.standard_normal()
        reference.receive_reward(t, reward)
        variant.receive_reward(t, reward)
        assert np.all(variant._envelope >= reference._envelope - 1e-12), t


def test_no_propagation_differs_from_reference() -> None:
    reference = _drive(_make(FaithfulLiPUCB), 60)
    variant = _drive(_make(NoPropagationLiPUCB), 60)
    assert not np.allclose(reference, variant)


# ----------------------------------------------------------------------
# Variant B: single scale
# ----------------------------------------------------------------------
@pytest.mark.parametrize("scale", [0, 3, 7])
def test_single_scale_union_bound_is_over_k_m_only(scale) -> None:
    algo = _make(SingleScaleLiPUCB, scale=scale)
    if scale > algo.M:
        pytest.skip("scale beyond M for this horizon")
    expected = math.log(
        math.pi**2 * algo.k[scale] ** algo.dimension / (3.0 * algo.delta)
    )
    assert algo.log_const == pytest.approx(expected, rel=0, abs=1e-15)
    assert algo.single_scale_cells == algo.k[scale] ** algo.dimension
    # Narrower than the reference allocation: k_m^d < S_M = sum_m k_m^d.
    assert algo.log_const < _make(FaithfulLiPUCB).log_const


def test_single_scale_requires_an_explicit_scale() -> None:
    with pytest.raises(TypeError):
        _make(SingleScaleLiPUCB)  # `scale` is keyword-only and mandatory
    bench = make_benchmark("triangle_1d")
    with pytest.raises(ValueError, match="requires an explicit `scale`"):
        make_algorithm(
            "lip_ucb_single_scale",
            bench,
            np.random.default_rng(0),
            params={"horizon": 400},
        )


def test_single_scale_rejects_scale_outside_family() -> None:
    algo = _make(SingleScaleLiPUCB, scale=0)
    with pytest.raises(ValueError, match=r"scale must be in \[0, M\]"):
        _make(SingleScaleLiPUCB, scale=algo.M + 1)


def test_single_scale_uses_only_the_retained_scale() -> None:
    algo = _make(SingleScaleLiPUCB, scale=2)
    cells = algo._cells_containing(np.asarray([0.37]))
    assert cells and all(m == 2 for m, _, _ in cells)
    _drive(algo, 30)
    assert all(not algo._stats[m] for m in range(algo.M + 1) if m != 2)
    assert algo._stats[2]


def test_scale_family_is_horizon_independent_but_M_is_not() -> None:
    """k_m and r_m depend only on m and L; only M moves with the horizon."""
    families = [
        FaithfulLiPUCB.scale_family(1, 1.0, 0.1, T)
        for T in (1_000, 3_000, 10_000, 30_000)
    ]
    assert [f["M"] for f in families] == sorted(f["M"] for f in families)
    assert len({f["M"] for f in families}) > 1
    shortest = min(f["M"] for f in families)
    for f in families:
        assert f["k"][: shortest + 1] == families[0]["k"][: shortest + 1]
        assert f["radii"][: shortest + 1] == families[0]["radii"][: shortest + 1]


def test_pinned_grid_is_invariant_to_the_horizon() -> None:
    """Confound removal for the horizon scan (specification section 3.9).

    Without pinning, the default grid resolution is derived from M and hence
    from the horizon, so varying T would vary the argmax resolution too.
    """
    bench = make_benchmark("triangle_1d")
    pinned, unpinned = [], []
    for horizon in (1_000, 3_000, 10_000, 30_000):
        base = dict(horizon=horizon, scale=2, require_grid_condition=False)
        pinned.append(
            make_algorithm(
                "lip_ucb_single_scale",
                bench,
                np.random.default_rng(0),
                params={**base, "grid_points_per_axis": 4097},
            ).grid_points_per_axis
        )
        unpinned.append(
            make_algorithm(
                "lip_ucb_single_scale",
                bench,
                np.random.default_rng(0),
                params=base,
            ).grid_points_per_axis
        )
    assert pinned == [4097] * 4
    assert len(set(unpinned)) > 1  # the confound this pinning removes


# ----------------------------------------------------------------------
# Variant A: no recursive tightening
# ----------------------------------------------------------------------
def test_no_recursive_rejects_two_dimensions() -> None:
    with pytest.raises(ValueError, match="one-dimensional only"):
        _make(NoRecursiveLiPUCB, dim=2, grid=17)


def test_no_recursive_fast_form_matches_brute_force() -> None:
    """The O(C log C + G log C) envelope equals the all-pairs minimum.

    Agreement is to floating-point rounding rather than bitwise: the fast
    form regroups ``a_c + L|x - z_c|`` into ``(a_c -/+ L z_c) +/- L x`` to
    make the prefix/suffix minima possible, which is exact in real arithmetic
    but reassociates the additions.
    """
    fast = _make(NoRecursiveLiPUCB, horizon=200)
    slow = _make(NoRecursiveLiPUCB, horizon=200, naive_envelope=True)
    assert not fast.naive_envelope and slow.naive_envelope

    rng_f = np.random.default_rng(7)
    rng_s = np.random.default_rng(7)
    worst = 0.0
    for t in range(1, 201):
        xf = fast.pull(t)
        xs = slow.pull(t)
        np.testing.assert_array_equal(xf, xs)  # same trajectory, exactly
        rf = 1.0 - 2.0 * abs(float(xf[0]) - 0.3) + 0.1 * rng_f.standard_normal()
        rs = 1.0 - 2.0 * abs(float(xs[0]) - 0.3) + 0.1 * rng_s.standard_normal()
        assert rf == rs
        fast.receive_reward(t, rf)
        slow.receive_reward(t, rs)
        worst = max(worst, float(np.abs(fast._envelope - slow._envelope).max()))
    assert worst < 1e-12, worst


def test_no_recursive_envelope_can_rise() -> None:
    """The defining property: without the running min the bound may loosen.

    An unvisited cell's confidence radius grows with t (its N is fixed while
    delta_{t,m,z} shrinks), so gbar_t alone is not monotone in t. The
    reference implementation's envelope is monotone by construction.
    """
    variant = _make(NoRecursiveLiPUCB, horizon=400)
    reference = _make(FaithfulLiPUCB, horizon=400)
    rose = {"variant": False, "reference": False}
    rng = np.random.default_rng(3)
    for t in range(1, 121):
        draws = []
        for algo, key in ((variant, "variant"), (reference, "reference")):
            x = algo.pull(t)
            draws.append((algo, key, x))
        noise = 0.1 * rng.standard_normal()
        for algo, key, x in draws:
            before = algo._envelope.copy()
            value = 1.0 - 2.0 * abs(float(x[0]) - 0.3)
            algo.receive_reward(t, value + noise)
            if (algo._envelope > before + 1e-12).any():
                rose[key] = True
    assert rose["variant"], "gbar_t alone should loosen somewhere"
    assert not rose["reference"], "the running min must never loosen"


# ----------------------------------------------------------------------
# Diagnostic F: distance bands
# ----------------------------------------------------------------------
def test_band_edges_come_from_the_cell_radii() -> None:
    algo = _make(FaithfulLiPUCB, diagnostics=True)
    log = algo.propagation_log
    assert log is not None
    assert log["bands"][0] == "self" and log["bands"][-1] == "beyond"
    assert log["bands"][1:-1] == [f"cell_{m}" for m in range(algo.M, 0, -1)]
    # Ascending edges at twice each cell radius: a cell of scale m containing
    # x_t reaches at most 2 r_m away from x_t.
    assert log["band_edges"] == [
        2.0 * algo.radii[m] for m in range(algo.M, -1, -1)
    ]
    assert log["band_edges"] == sorted(log["band_edges"])


def test_reference_records_reach_and_attribution() -> None:
    algo = _make(FaithfulLiPUCB, diagnostics=True)
    _drive(algo, 40, noise=0.1)
    log = algo.propagation_log
    counts = np.asarray(log["counts"])
    assert counts.sum() > 0
    # Bounds come down beyond the reach of the FINE scales, i.e. in a band
    # strictly coarser than `self`. (Whether they come down beyond the
    # COARSEST cell's reach is an empirical question the trial answers; it is
    # not asserted here.)
    assert counts[:, 1:].sum() > 0
    assert max(log["max_distance"]) > 0.0
    assert len(log["outside_count"]) == 40
    attribution = algo.best_point_attribution()
    assert attribution is not None and set(attribution) == set(log["bands"])
    level = algo.envelope_attribution()
    assert 0.0 <= level["below_ceiling"] <= 1.0
    assert 0.0 <= level["distant_share"] <= 1.0
    assert level["active_cells"] > 0


def test_no_propagation_never_lowers_outside_a_visited_cell() -> None:
    """Cross-check of the diagnostic against the ablation.

    ``outside_count`` counts grid points whose bound came down while lying
    outside EVERY cell visited that round. Only the cone can do that, so the
    no-propagation variant must report exactly zero at every round. A
    non-zero count means the diagnostic or the ablation is wrong.

    Note that the corresponding count for the reference implementation is NOT
    asserted to be positive here: whether the cone actually fires depends on
    the benchmark and the tie-break, and measuring it is the job of the trial.
    """
    algo = _make(NoPropagationLiPUCB, diagnostics=True)
    _drive(algo, 60, noise=0.1)
    log = algo.propagation_log
    assert sum(log["outside_count"]) == 0
    assert max(log["outside_reach"]) == 0.0
    assert np.asarray(log["counts"]).sum() > 0  # not vacuous
    # The `beyond 2 r_0` band is also empty, but for the weaker reason that a
    # visited scale-m cell reaches at most 2 r_m from x_t.
    assert np.asarray(log["counts"])[:, -1].sum() == 0


def test_outside_count_is_positive_when_the_cone_fires() -> None:
    """The mechanism does fire -- on sine_1d with the random tie-break.

    With ``tie_break="first"`` the argmax degenerates into a left-to-right
    sweep of the plateau still sitting at the ceiling, and by the time a cone
    could prune a region that region has already been swept. The random
    tie-break is equally admissible under Algorithm 2 (any maximiser) and
    exposes the mechanism.
    """
    bench = make_benchmark("sine_1d")
    algo = FaithfulLiPUCB(
        bounds=bench.bounds,
        rng=np.random.default_rng(0),
        horizon=2_000,
        lipschitz_constant=bench.lipschitz_constant,
        sigma=0.1,
        delta=0.05,
        tie_break="random",
        diagnostics=True,
    )
    rng = np.random.default_rng(1)
    for t in range(1, 1_001):
        x = algo.pull(t)
        algo.receive_reward(t, bench.evaluate(x) + 0.1 * rng.standard_normal())
    assert sum(algo.propagation_log["outside_count"]) > 0
    assert max(algo.propagation_log["outside_reach"]) > max(algo.radii)


def test_diagnostics_are_off_by_default() -> None:
    algo = _make(FaithfulLiPUCB)
    assert algo.diagnostics is False
    assert algo.propagation_log is None
    assert algo.best_point_attribution() is None


def test_diagnostics_do_not_change_the_trajectory() -> None:
    plain = _drive(_make(FaithfulLiPUCB), 50, noise=0.0)
    logged = _drive(_make(FaithfulLiPUCB, diagnostics=True), 50, noise=0.0)
    np.testing.assert_array_equal(plain, logged)


# ----------------------------------------------------------------------
# Variant E: candidate-grid sensitivity
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    "name, multiplier, satisfied",
    [
        ("lip_ucb_grid_q025", 0.25, False),
        ("lip_ucb_grid_q050", 0.5, False),
        ("lip_ucb_faithful", 1.0, True),
        ("lip_ucb_grid_q200", 2.0, True),
    ],
)
def test_grid_sensitivity_conditions(name, multiplier, satisfied) -> None:
    bench = make_benchmark("triangle_1d")
    algo = make_algorithm(
        name, bench, np.random.default_rng(0), params={"horizon": 10_000}
    )
    default_q = FaithfulLiPUCB.default_grid_points_per_axis(1, 1.0, 0.1, 10_000)
    assert algo.grid_points_per_axis == round((default_q - 1) * multiplier) + 1
    assert algo.grid_condition_satisfied is satisfied
    # The coarse conditions must have opted out explicitly, not by accident.
    assert algo.require_grid_condition is (multiplier >= 1.0)
    assert algo.grid_spacing == pytest.approx(
        (1.0 / (default_q - 1)) / multiplier
    )


def test_grid_sensitivity_rejects_a_manual_grid() -> None:
    bench = make_benchmark("triangle_1d")
    with pytest.raises(ValueError, match="sets the argmax grid itself"):
        make_algorithm(
            "lip_ucb_grid_q025",
            bench,
            np.random.default_rng(0),
            params={"horizon": 10_000, "grid_points_per_axis": 101},
        )


def test_scale_beyond_M_needs_an_explicit_opt_in() -> None:
    """The horizon scan holds m fixed while M grows; that must be deliberate."""
    reference = _make(SingleScaleLiPUCB, scale=0)
    deep = reference.M + 2
    with pytest.raises(ValueError, match="allow_scale_beyond_M"):
        _make(SingleScaleLiPUCB, scale=deep)

    algo = _make(SingleScaleLiPUCB, scale=deep, allow_scale_beyond_M=True)
    assert algo.scale_beyond_M is True
    # M, eps* and S_M still record what Algorithm 2's own depth would be.
    assert algo.M == reference.M
    assert algo.S_M == reference.S_M
    # The extended family follows the same formulas.
    assert algo.radii[deep] == pytest.approx(2.0**-deep / (8.0 * 1.0))
    assert algo.k[deep] == math.ceil(1.0 / (2.0 * algo.radii[deep]))
    assert algo.log_const == pytest.approx(
        math.log(math.pi**2 * algo.k[deep] / (3.0 * algo.delta))
    )

    cells = algo._cells_containing(np.asarray([0.37]))
    assert cells and all(m == deep for m, _, _ in cells)
    _drive(algo, 30)
    assert algo._stats[deep]
    assert all(not algo._stats[m] for m in range(len(algo._stats)) if m != deep)


@pytest.mark.parametrize(
    "factory",
    [
        lambda: _make(FaithfulLiPUCB, sigma=0.0),
        lambda: _make(NoPropagationLiPUCB, sigma=0.0, local_index="cone_truncated"),
        lambda: _make(NoPropagationLiPUCB, sigma=0.0, local_index="flat"),
        lambda: _make(NoRecursiveLiPUCB, sigma=0.0),
        lambda: _make(SingleScaleLiPUCB, sigma=0.0, scale=2),
    ],
)
def test_envelope_is_a_valid_upper_bound(factory) -> None:
    """No variant may exclude an admissible Lipschitz function.

    At ``sigma = 0`` the tightest VALID upper envelope is known in closed
    form: with observations ``f(x_i)`` and ``f`` mapping into ``[0, 1]``,

        sup{ g(x) : g is L-Lipschitz, g(x_i) = f(x_i) }
            = min{ 1, min_i ( f(x_i) + L |x - x_i| ) }.

    An envelope anywhere below that has ruled out a function consistent with
    everything observed, so the confidence statement is false and any regret
    advantage it shows is an artefact. This test is here because the first
    version of NoPropagationLiPUCB failed it in every single round -- and
    looked like the paper's central claim collapsing.
    """
    algo = factory()
    grid = algo._grid[:, 0]
    L = algo.lipschitz_constant
    observed: list[tuple[float, float]] = []
    for t in range(1, 121):
        x = algo.pull(t)
        value = 1.0 - abs(float(x[0]) - 0.3)  # 1-Lipschitz, matches L = 1
        algo.receive_reward(t, value)
        observed.append((float(x[0]), value))
        tightest = np.minimum(
            1.0,
            np.min([v + L * np.abs(grid - xv) for xv, v in observed], axis=0),
        )
        excess = float((tightest - algo._envelope).max())
        assert excess <= 1e-9, (t, excess)


# ----------------------------------------------------------------------
# Issue 4.3: exact maximization over the domain
# ----------------------------------------------------------------------
def test_exact_envelope_matches_the_grid_envelope_pointwise() -> None:
    """The closed form must equal the running-min grid envelope at grid points.

    This is the correctness test for the collapse
    ``fbar_t = min{1, min_c (A_c + L|x - z_c|)}``: if tracking one number per
    cell were not equivalent to the running minimum over rounds, the two would
    disagree somewhere along the trajectory.
    """
    algo = _make(ExactMax1DLiPUCB, horizon=400, validate=True)
    rng = np.random.default_rng(9)
    grid = algo._grid[:, 0]
    worst = 0.0
    for t in range(1, 201):
        x = algo.pull(t)
        value = 1.0 - abs(float(x[0]) - 0.3) + 0.1 * rng.standard_normal()
        algo.receive_reward(t, value)
        worst = max(
            worst, float(np.abs(algo.exact_envelope(grid) - algo._envelope).max())
        )
    assert worst < 1e-12, worst


def test_exact_maximum_is_never_below_the_grid_maximum() -> None:
    """The grid can only understate the maximum, by at most L * rho(G).

    That inequality is what Corollary 13 trades on, so it is worth asserting
    rather than assuming. ``validate=True`` checks it every round; this test
    also checks the recorded shortfall respects the bound.
    """
    algo = _make(ExactMax1DLiPUCB, horizon=600, validate=True)
    rng = np.random.default_rng(3)
    for t in range(1, 401):
        x = algo.pull(t)
        algo.receive_reward(
            t, 1.0 - abs(float(x[0]) - 0.3) + 0.1 * rng.standard_normal()
        )
    bound = algo.lipschitz_constant * algo.covering_radius
    assert algo.max_grid_shortfall <= bound + 1e-12, (
        algo.max_grid_shortfall, bound
    )
    # Round 1 takes Algorithm 2's arbitrary first point, so it does not
    # maximize anything.
    assert algo.exact_argmax_calls == 399


def test_exact_maximum_matches_a_dense_scan() -> None:
    """Brute-force check of the closed-form maximum against a fine scan.

    The tent computation between adjacent centers is the part most likely to
    be wrong, so compare it to the maximum of the same envelope sampled on a
    grid far finer than the algorithm's own.
    """
    algo = _make(ExactMax1DLiPUCB, horizon=400)
    rng = np.random.default_rng(5)
    dense = np.linspace(0.0, 1.0, 200_001)
    for t in range(1, 121):
        x = algo.pull(t)
        algo.receive_reward(
            t, 1.0 - abs(float(x[0]) - 0.3) + 0.1 * rng.standard_normal()
        )
        exact, argmax_xs = algo._exact_maximum()
        scanned = float(algo.exact_envelope(dense).max())
        # The scan can only miss the true peak, never exceed it.
        assert scanned <= exact + 1e-12, (t, scanned, exact)
        assert exact - scanned < 1e-5, (t, exact, scanned)
        # Every reported argmax really attains the maximum.
        assert np.all(
            np.abs(algo.exact_envelope(argmax_xs) - exact) < 1e-12
        ), t


def test_exact_max_rejects_two_dimensions() -> None:
    with pytest.raises(ValueError, match="one-dimensional only"):
        _make(ExactMax1DLiPUCB, dim=2, grid=17)


def test_exact_max_ceiling_argmax_is_a_union_of_intervals() -> None:
    """While the envelope is flat at 1, the argmax has positive measure."""
    algo = _make(ExactMax1DLiPUCB, horizon=400)
    rng = np.random.default_rng(1)
    # After one round gamma is so large that the whole domain is still at the
    # ceiling, which is correct but makes a degenerate test; run until the
    # ceiling region is a strict subset.
    for t in range(1, 121):
        x = algo.pull(t)
        algo.receive_reward(
            t, 1.0 - abs(float(x[0]) - 0.3) + 0.1 * rng.standard_normal()
        )
    spans = algo._ceiling_argmax_intervals()
    assert spans, "part of the domain should still sit at the ceiling"
    total = sum(hi - lo for lo, hi in spans)
    assert 0.0 < total < 1.0
    # Every reported span really sits at the ceiling.
    for lo, hi in spans:
        mid = np.asarray([0.5 * (lo + hi)])
        assert algo.exact_envelope(mid)[0] >= 1.0 - 1e-12
    # And a point strictly outside every span does not.
    covered = np.zeros(1001, dtype=bool)
    xs = np.linspace(0.0, 1.0, 1001)
    for lo, hi in spans:
        covered |= (xs >= lo - 1e-9) & (xs <= hi + 1e-9)
    if (~covered).any():
        assert algo.exact_envelope(xs[~covered]).max() < 1.0 - 1e-12
