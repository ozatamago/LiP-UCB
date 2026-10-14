"""Noise-calibrated variants of the PyXAB baselines (Major Issue 4.1).

Every confidence width in this project can be written in the standard
sub-Gaussian form ``b(n) = sigma * sqrt(2 log(.) / n)``. The sigma that a
stock implementation implicitly assumes ("implicit sigma") is not the sigma
of the observation model, and it differs across libraries:

    LiP-UCB   sigma * sqrt(2 log(2/delta_{t,m,z}) / N)   explicit (0.10-0.50)
    GridUCB   2.0 * sqrt(log(1 + sum N) / N)             ~ 1.41
    HOO       sqrt(2 log T / N)                          1.00
    Zooming   2 sqrt(8 phase / (2 + N))                  ~ 5
    HCT       c sqrt(log(1/delta~) / N), c = 0.1         ~ 0.071
    StoSOO    sqrt(log(n k / delta) / (2 N))             0.50

Against a true sigma of 0.10-0.50 the implicit values span roughly a factor
of 70, and the error is NOT one-directional: HCT (and POO/PCT, which wrap
it) explore too little, while GridUCB, HOO and Zooming explore too much.

The classes here rescale each confidence width to the observation model's
sub-Gaussian parameter. They change ONLY the noise scale. Each method keeps
its own union-bound structure (what it covers, how it splits the failure
budget, whether it exposes delta at all), because rewriting those would make
the baselines something other than the published algorithms.

Noiseless runs are out of scope: with sigma = 0 every width collapses and
Zooming's expansion test ``radius <= nu rho^depth`` becomes vacuously true,
so its tree would split on every round. The constructors reject sigma <= 0.
"""

from __future__ import annotations

import math

import numpy as np

try:
    from PyXAB.algos.HCT import HCT
    from PyXAB.algos.StoSOO import StoSOO, StoSOO_node
    from PyXAB.algos.Zooming import Zooming
    from PyXAB.partition.BinaryPartition import BinaryPartition
except ImportError as exc:  # pragma: no cover
    raise ImportError("PyXAB is required for the calibrated baselines") from exc

from lipucb.algorithms.pyxab_fast_hoo import FastHOONode, FastTHOO


def _check_sigma(sigma: float) -> float:
    sigma = float(sigma)
    if not sigma > 0.0:
        raise ValueError(
            "calibrated baselines require sigma > 0; noiseless runs are outside "
            "the scope of the statistical calibration"
        )
    return sigma


def hct_c_from_sigma(sigma: float) -> float:
    """HCT's ``c`` such that its width matches the standard sub-Gaussian form.

    HCT uses ``c sqrt(log(1/delta~) / N)``. Setting ``c = sqrt(2) sigma``
    turns this into ``sigma sqrt(2 log(1/delta~) / N)``, the same shape as
    LiP-UCB's cell radius.
    """
    return math.sqrt(2.0) * _check_sigma(sigma)


# ----------------------------------------------------------------------
# HCT, and the HCT that POO/PCT build internally
# ----------------------------------------------------------------------
def make_calibrated_hct_class(c: float, delta: float) -> type:
    """An HCT subclass with ``c`` and ``delta`` baked into its defaults.

    POO and GPO construct their base learner as
    ``self.algo(nu=..., rho=..., domain=..., partition=...)`` (see
    ``PyXAB/algos/POO.py`` and ``GPO.py``): they never forward ``c`` or
    ``delta``, so a calibrated POO/PCT cannot be obtained by passing
    parameters to the wrapper. Baking the values into the class that is
    handed to ``algo=`` is what makes the inner learner calibrated without
    touching POO/PCT themselves.
    """
    c = float(c)
    delta = float(delta)

    class CalibratedHCT(HCT):
        CALIBRATED_C = c
        CALIBRATED_DELTA = delta

        def __init__(
            self, nu=1, rho=0.5, domain=None, partition=BinaryPartition, **kwargs
        ):
            kwargs.pop("c", None)
            kwargs.pop("delta", None)
            super().__init__(
                nu=nu, rho=rho, c=c, delta=delta, domain=domain,
                partition=partition, **kwargs
            )

    CalibratedHCT.__name__ = "HCT"  # POO dispatches on algo.__name__
    CalibratedHCT.__qualname__ = "CalibratedHCT"
    return CalibratedHCT


# ----------------------------------------------------------------------
# HOO
# ----------------------------------------------------------------------
def make_calibrated_hoo_node(sigma: float, state: dict | None = None) -> type:
    """FastHOONode whose confidence term is ``sigma sqrt(2 beta / n)``.

    By default ``beta = log T``, which is HOO's own prescription. When
    ``state`` carries a ``"coefficient"``, beta becomes ``C log(t+1)``
    instead -- the practical form used for GP-UCB by Srinivas et al. (2010)
    and the one that lets every method be run at a MATCHED exploration level
    rather than at whichever constant its own analysis happened to produce.
    ``state["t"]`` is updated by the wrapper once per round.

    HOO tolerates this substitution because its tree expansion is governed by
    a depth cap derived from the horizon, not by the confidence width. The
    same is NOT true of Zooming, HCT or StoSOO, whose split rules compare the
    width against ``nu rho^depth``; there beta also controls the partition,
    so a matched-beta comparison is not well defined without re-deriving the
    expansion test.
    """
    sigma = _check_sigma(sigma)

    class CalibratedFastHOONode(FastHOONode):
        SIGMA = sigma
        BETA_STATE = state

        def compute_u_value(self, nu, rho, rounds):
            if self.visited_times == 0:
                self.b_value = np.inf
            else:
                self.mean_reward = self.reward_sum / self.visited_times
                beta = _hoo_beta(self.BETA_STATE, rounds)
                ucb = sigma * math.sqrt(2 * beta / self.visited_times)
                self.u_value = self.mean_reward + ucb + nu * (rho**self.depth)

    return CalibratedFastHOONode


def _hoo_beta(state: dict | None, rounds: int) -> float:
    """``C log(t+1)`` when a coefficient is set, else HOO's own ``log T``."""
    if state is None or state.get("coefficient") is None:
        return math.log(rounds)
    return float(state["coefficient"]) * math.log(float(state.get("t", 1)) + 1.0)


class CalibratedFastTHOO(FastTHOO):
    """FastTHOO with the confidence term scaled to the observation noise.

    The geometric term ``nu rho^depth`` is untouched: it encodes smoothness,
    not noise, and is already calibrated from the benchmark's Lipschitz
    constant.
    """

    def __init__(self, nu=1, rho=0.5, rounds=1000, domain=None,
                 partition=BinaryPartition, sigma=1.0,
                 beta_coefficient=None):
        self.sigma = _check_sigma(sigma)
        if beta_coefficient is not None and float(beta_coefficient) <= 0.0:
            raise ValueError("beta_coefficient must be positive")
        # Shared with every node so the wrapper can advance the round index
        # in one place; see make_calibrated_hoo_node.
        self.beta_state = {
            "coefficient": (
                None if beta_coefficient is None else float(beta_coefficient)
            ),
            "t": 1,
        }
        super().__init__(
            nu=nu, rho=rho, rounds=rounds, domain=domain, partition=partition,
            node_class=make_calibrated_hoo_node(self.sigma, self.beta_state),
        )

    def set_round(self, t: int) -> None:
        """Advance the round index used by ``beta_t = C log(t+1)``."""
        self.beta_state["t"] = int(t)


# ----------------------------------------------------------------------
# Zooming
# ----------------------------------------------------------------------
class CalibratedZooming(Zooming):
    """Zooming with the confidence radius scaled to the observation noise.

    The same radius drives two decisions in the stock implementation:

        selection  (Zooming.py:110)  avg + 2 sqrt(8 phase / (2 + N))
        expansion  (Zooming.py:149)  sqrt(8 phase / (2 + N)) <= nu rho^depth

    Scaling only the selection score would leave the tree growing as if the
    noise were unchanged, so both must move together. ``self.nu`` appears
    nowhere else in Zooming, so the expansion test can be rescaled by
    passing ``nu / sigma`` to the parent constructor:

        sqrt(.) <= (nu/sigma) rho^depth   <=>   sigma sqrt(.) <= nu rho^depth

    That leaves ``receive_reward`` -- which splits cells, creates children and
    updates the active set -- completely untouched, so only ``pull`` is
    overridden here.

    Note the consequence: for sigma < 1 the radius shrinks, the expansion
    test fires earlier, and the tree grows DEEPER than in the stock run.
    """

    def __init__(self, nu=1.0, rho=0.9, domain=None, partition=BinaryPartition,
                 sigma=1.0):
        self.sigma = _check_sigma(sigma)
        self.nu_geometric = float(nu)
        super().__init__(
            nu=self.nu_geometric / self.sigma, rho=rho, domain=domain,
            partition=partition,
        )

    def pull(self, time):
        # Identical to Zooming.pull except for the sigma factor; the ">="
        # tie-break is kept so ties resolve exactly as in the stock version.
        maximum_r_t = -np.inf
        self.best_arm = None
        for arm in self.active_points.keys():
            arm_r_t = self.average_rewards[arm] + 2 * self.sigma * np.sqrt(
                8 * self.phase / (2 + self.pulled_times[arm])
            )
            if arm_r_t >= maximum_r_t:
                maximum_r_t = arm_r_t
                self.best_arm = arm
        return self.best_arm.get_point()


# ----------------------------------------------------------------------
# StoSOO
# ----------------------------------------------------------------------
def make_calibrated_stosoo_node(sigma: float) -> type:
    """StoSOO_node whose width is ``2 sigma sqrt(log(nk/delta) / (2n))``.

    Stock StoSOO uses ``sqrt(log(nk/delta) / (2 N))``, which is exactly
    ``sigma sqrt(2 log(nk/delta) / N)`` at ``sigma = 1/2`` -- the Hoeffding
    parameter of a [0, 1]-bounded reward. The calibration factor is therefore
    ``2 sigma``, and it equals 1 for Bernoulli observations (sigma = 0.5).
    """
    sigma = _check_sigma(sigma)
    factor = 2.0 * sigma

    class CalibratedStoSOONode(StoSOO_node):
        SIGMA = sigma

        def compute_b_value(self, n, k, delta):
            if self.visited_times == 0:
                self.b_value = np.inf
            else:
                self.mean_reward = (
                    np.sum(np.array(self.rewards)) / self.visited_times
                )
                self.b_value = self.mean_reward + factor * np.sqrt(
                    np.log(n * k / delta) / (2 * self.visited_times)
                )

    return CalibratedStoSOONode


class CalibratedStoSOO(StoSOO):
    """StoSOO with the confidence width scaled to the observation noise."""

    def __init__(self, n=100, k=None, h_max=100, delta=None, domain=None,
                 partition=BinaryPartition, sigma=0.5):
        self.sigma = _check_sigma(sigma)
        super().__init__(
            n=n, k=k, h_max=h_max, delta=delta, domain=domain, partition=partition
        )
        # Rebuild the partition with the calibrated node class.
        self.partition = partition(
            domain=domain, node=make_calibrated_stosoo_node(self.sigma)
        )
