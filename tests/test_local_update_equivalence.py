"""The local envelope update must be bit-identical to the dense one.

The dense update touches every grid point on every round; the local update
touches only the points a cone can actually lower. The restriction is exact,
not an approximation: with ``Mx`` the current maximum of the envelope, any
point at distance more than ``(Mx - const)/L`` from the cell centre satisfies

    const + L*dist > Mx >= fbar(x),

so its running minimum is unchanged. Measured on one dimension, the points
that can change are 0.2-0.4% of the grid, and the fraction falls through the
run as the envelope tightens.

Because the claim is exactness rather than closeness, the test carries its
own copy of the dense update and compares arrays with ``array_equal``, not
``allclose``. It is written before the optimisation so that it fails if the
optimisation ever changes a value.
"""

from __future__ import annotations

import numpy as np
import pytest

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB


class DenseReference(FaithfulLiPUCB):
    """The dense update, frozen here as the reference for the comparison.

    Kept independent of the production class on purpose: if ``_tighten`` in
    the library is rewritten, this one does not move with it.
    """

    def _tighten(self, t, visited):
        L = self.lipschitz_constant
        for m, flat, z in visited:
            n, total = self._stats[m][flat]
            const = total / n + self._gamma(int(n), t, m) + L * self.radii[m]
            dist = np.linalg.norm(self._grid - z[None, :], axis=1)
            np.minimum(self._envelope, const + L * dist, out=self._envelope)


def _drive(algo, evaluate, rounds, noise_seed, sigma):
    """Run one algorithm, returning its trajectory and per-round envelopes."""
    rng = np.random.default_rng(noise_seed)
    points, envelopes = [], []
    for t in range(1, rounds + 1):
        x = algo.pull(t)
        points.append(x.copy())
        algo.receive_reward(t, evaluate(x) + sigma * rng.normal())
        envelopes.append(algo._envelope.copy())
    return points, envelopes


CASES = [
    pytest.param(((0.0, 1.0),), lambda x: 0.8 - abs(float(x[0]) - 0.3), 1.0,
                 0.1, 300, id="1d"),
    pytest.param(((0.0, 1.0),), lambda x: 0.8 - abs(float(x[0]) - 0.3), 1.0,
                 0.02, 300, id="1d-low-noise"),
    pytest.param(((0.0, 1.0), (0.0, 1.0)),
                 lambda x: 0.8 - abs(float(x[0]) - 0.3) - abs(float(x[1]) - 0.6),
                 1.0, 0.1, 120, id="2d"),
]


@pytest.mark.parametrize("bounds,evaluate,lipschitz,sigma,rounds", CASES)
def test_envelope_is_bit_identical(bounds, evaluate, lipschitz, sigma, rounds):
    """Every entry of the envelope, every round, not just the selected point."""
    kwargs = dict(bounds=bounds, horizon=2_000, lipschitz_constant=lipschitz,
                  sigma=sigma, delta=0.05, tie_break="random")
    fast = FaithfulLiPUCB(rng=np.random.default_rng(0), **kwargs)
    dense = DenseReference(rng=np.random.default_rng(0), **kwargs)

    fast_pts, fast_env = _drive(fast, evaluate, rounds, 1, sigma)
    dense_pts, dense_env = _drive(dense, evaluate, rounds, 1, sigma)

    for t, (a, b) in enumerate(zip(fast_env, dense_env), 1):
        assert np.array_equal(a, b), f"envelopes differ at round {t}"
    for t, (a, b) in enumerate(zip(fast_pts, dense_pts), 1):
        assert np.array_equal(a, b), f"selected points differ at round {t}"


def test_the_restriction_is_justified_by_the_inequality():
    """Points outside the reach are provably untouched; check it numerically.

    This is the inequality the optimisation rests on, tested directly rather
    than through its consequence, so a failure here points at the reasoning
    rather than at the implementation.
    """
    algo = FaithfulLiPUCB(
        bounds=((0.0, 1.0),), rng=np.random.default_rng(0), horizon=2_000,
        lipschitz_constant=1.0, sigma=0.1, delta=0.05, tie_break="random")
    rng = np.random.default_rng(1)
    L = algo.lipschitz_constant
    for t in range(1, 400):
        x = algo.pull(t)
        value = 0.8 - abs(float(x[0]) - 0.3)
        before = algo._envelope.copy()
        maximum = float(before.max())
        visited = algo._cells_containing(x)
        for m, flat, _ in visited:
            entry = algo._stats[m].setdefault(flat, [0, 0.0])
            entry[0] += 1
            entry[1] += value + 0.1 * rng.normal()
        algo._tighten(t, visited)
        changed = np.flatnonzero(algo._envelope != before)
        if changed.size == 0:
            continue
        # Every changed point must lie within some visited cell's reach.
        reaches = []
        for m, flat, z in visited:
            n, total = algo._stats[m][flat]
            const = total / n + algo._gamma(int(n), t, m) + L * algo.radii[m]
            reaches.append((z, max(0.0, (maximum - const) / L)))
        for index in changed:
            point = algo._grid[index]
            assert any(
                np.linalg.norm(point - z) <= reach + 1e-12
                for z, reach in reaches), (
                f"round {t}: point {point} changed but lies outside every "
                "cell's reach, so the restriction would have missed it")
        algo.update(x, value)
        algo._last_point = None
