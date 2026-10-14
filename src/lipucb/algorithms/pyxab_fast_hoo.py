"""Drop-in fast T_HOO: identical mathematics, incremental mean maintenance.

PyXAB 0.3.0's ``HOO_node`` stores every reward in a Python list and
recomputes ``np.sum(np.array(rewards))`` (i) on every reward update and
(ii) for EVERY node on EVERY round inside ``T_HOO.updateUvalueTree``. The
per-round cost is therefore proportional to the total number of stored
rewards (about ``t x average depth``), i.e. O(T^2 x depth) overall, which
is what makes the smoothness-calibrated configurations (deeper/wider
trees) an order of magnitude slower than the defaults.

``FastHOONode`` maintains the running sum incrementally, so the u-value
refresh is O(1) per node and the algorithm's selections follow the exact
same formulas:

    u = mean + sqrt(2 log(rounds) / n) + nu * rho^depth,
    b = min(u, max_children b)   (unchanged, inherited from T_HOO).

The only conceivable difference from the stock implementation is
floating-point summation order (incremental sum vs numpy pairwise
summation), which can flip decisions only on exact ties;
``tests/test_fast_hoo.py`` verifies trajectory equality against stock
T_HOO on full runs. The run manifest records the inner class name so fast
and stock runs are always distinguishable.
"""

from __future__ import annotations

import math

import numpy as np

try:
    from PyXAB.algos.Algo import Algorithm
    from PyXAB.algos.HOO import HOO_node, T_HOO
    from PyXAB.partition.BinaryPartition import BinaryPartition
except ImportError as exc:  # pragma: no cover
    raise ImportError("PyXAB is required to use FastTHOO") from exc


class FastHOONode(HOO_node):
    """HOO node with an incrementally maintained mean (no reward list)."""

    def __init__(self, depth, index, parent, domain):
        super().__init__(depth, index, parent, domain)
        self.reward_sum = 0.0

    def update_reward(self, reward):
        self.visited_times += 1
        self.reward_sum += float(reward)
        self.mean_reward = self.reward_sum / self.visited_times

    def compute_u_value(self, nu, rho, rounds):
        if self.visited_times == 0:
            self.b_value = np.inf
        else:
            self.mean_reward = self.reward_sum / self.visited_times
            ucb = math.sqrt(2 * math.log(rounds) / self.visited_times)
            self.u_value = self.mean_reward + ucb + nu * (rho**self.depth)


class FastTHOO(T_HOO):
    """T_HOO with FastHOONode and path-local (exactly equivalent) updates.

    Stock ``updateAllTree`` refreshes u- and b-values of EVERY node every
    round (two O(tree-size) Python loops -> O(T^2) total). But the u-value
    formula uses ``log(rounds)`` with the FIXED horizon, so a node's u-value
    changes only when its visit count changes -- i.e., only on the pulled
    path -- and b-values change only along that same root-to-leaf path.
    Off-path nodes are rewritten with their previous values in the stock
    loops: never-visited leaves keep ``b = u = inf`` (their initialization),
    and every internal node lies on some past path so its values are already
    current. Hence the path-local update below produces bit-identical
    u/b-tables and therefore identical selections; the per-round cost drops
    from O(tree size) to O(depth).
    """

    def __init__(self, nu=1, rho=0.5, rounds=1000, domain=None,
                 partition=BinaryPartition, node_class=None):
        Algorithm.__init__(self)
        if domain is None:
            raise ValueError("Parameter space is not given.")
        if partition is None:
            raise ValueError("Partition of the parameter space is not given.")
        # ``node_class`` lets a noise-calibrated variant swap in a node whose
        # confidence term carries sigma; it must stay behaviorally identical
        # to FastHOONode when no calibration is requested.
        self.partition = partition(
            domain=domain, node=FastHOONode if node_class is None else node_class
        )
        self.iteration = 0
        self.nu = nu
        self.rho = rho
        self.rounds = rounds
        self._truncation_depth = math.ceil(
            (math.log(rounds) / 2 - math.log(1 / nu)) / math.log(1 / rho)
        )
        self.expand(self.partition.get_root())

    def updateAllTree(self, path, reward):
        self.updateRewardTree(path, reward)
        # u-values change only where the visit count changed: the path.
        for node in path:
            node.compute_u_value(nu=self.nu, rho=self.rho, rounds=self.rounds)
        # Same truncation rule as stock T_HOO.
        if path[-1].depth <= self._truncation_depth:
            self.expand(path[-1])
        # b-values change only along the path; update bottom-up.
        for node in reversed(path):
            children = node.get_children()
            if children is None:
                node.update_b_value(node.get_u_value())
            else:
                temp_b = -np.inf
                for child in children:
                    b = child.get_b_value()
                    if b > temp_b:
                        temp_b = b
                node.update_b_value(min(node.get_u_value(), temp_b))
