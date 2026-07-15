from __future__ import annotations

import heapq
import itertools
import math
from dataclasses import dataclass, field

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm


@dataclass
class CellNode:
    """A node in the sparse multiscale partition tree."""

    node_id: int
    lower: np.ndarray
    upper: np.ndarray
    depth: int
    parent: "CellNode | None" = None
    children: list["CellNode"] = field(default_factory=list)
    n: int = 0
    reward_sum: float = 0.0
    mean: float = 0.0
    gamma: float = math.inf
    lower_score: float = -math.inf
    upper_score: float = math.inf
    heap_version: int = -1

    @property
    def center(self) -> np.ndarray:
        return (self.lower + self.upper) / 2.0

    @property
    def radius(self) -> float:
        return float(np.linalg.norm(self.upper - self.lower) / 2.0)

    @property
    def is_leaf(self) -> bool:
        return len(self.children) == 0

    def update(self, reward: float) -> None:
        self.n += 1
        self.reward_sum += float(reward)
        self.mean = self.reward_sum / self.n


class SparseMultiscaleLiPUCB(BanditAlgorithm):
    """Computationally efficient sparse multiscale LiP-UCB.

    The implementation follows the active-tree design: only selected
    root-to-leaf paths are updated, leaf selection uses a priority queue, and
    leaf scores are lazily recomputed by scanning active cells.
    """

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        lipschitz_constant: float = 1.0,
        sigma: float = 0.1,
        delta: float = 0.05,
        max_depth: int | None = None,
        split_threshold: float = 1.0,
        min_samples_split: int = 2,
        lazy_tolerance: float = 1.0e-10,
        split_margin: float = 1.0,
        random_initialization: bool = False,
    ) -> None:
        if lipschitz_constant <= 0:
            raise ValueError("lipschitz_constant must be positive")
        if sigma < 0:
            raise ValueError("sigma must be non-negative")
        if delta <= 0 or delta >= 1:
            raise ValueError("delta must be in (0, 1)")
        if max_depth is not None and max_depth < 0:
            raise ValueError("max_depth must be non-negative")
        if split_threshold < 0:
            raise ValueError("split_threshold must be non-negative")
        if min_samples_split <= 0:
            raise ValueError("min_samples_split must be positive")
        if lazy_tolerance < 0:
            raise ValueError("lazy_tolerance must be non-negative")
        if split_margin < 0:
            raise ValueError("split_margin must be non-negative")

        super().__init__(name="lip_ucb", bounds=bounds, rng=rng)
        self.lipschitz_constant = float(lipschitz_constant)
        self.sigma = float(sigma)
        self.delta = float(delta)
        self.max_depth = max_depth if max_depth is not None else (10 if self.dimension == 1 else 8)
        self.split_threshold = float(split_threshold)
        self.min_samples_split = int(min_samples_split)
        self.lazy_tolerance = float(lazy_tolerance)
        self.split_margin = float(split_margin)
        self.random_initialization = bool(random_initialization)
        self.min_radius = 2.0 ** (-self.max_depth)

        lower = np.array([low for low, _ in bounds], dtype=float)
        upper = np.array([high for _, high in bounds], dtype=float)
        self._node_ids = itertools.count()
        self.root = self._new_node(lower=lower, upper=upper, depth=0, parent=None)
        self.nodes: dict[int, CellNode] = {self.root.node_id: self.root}
        self.active_nodes: list[CellNode] = []
        self.leaf_heap: list[tuple[float, int, int]] = []
        self._heap_versions = itertools.count()
        self._selected_leaf: CellNode | None = None
        self._push_leaf(self.root, self.root.upper_score)

    def _new_node(
        self,
        lower: np.ndarray,
        upper: np.ndarray,
        depth: int,
        parent: CellNode | None,
    ) -> CellNode:
        return CellNode(
            node_id=next(self._node_ids),
            lower=lower.copy(),
            upper=upper.copy(),
            depth=depth,
            parent=parent,
        )

    def ask(self) -> np.ndarray:
        t = len(self.observations) + 1
        leaf = self._select_leaf(t)
        self._selected_leaf = leaf
        if self.random_initialization and leaf.n == 0:
            return self.rng.uniform(leaf.lower, leaf.upper)
        return leaf.center

    def receive_reward(self, t: int, reward: float) -> None:
        if self._last_point is None or self._selected_leaf is None:
            raise RuntimeError("receive_reward called before pull")

        path = self._path_to_root(self._selected_leaf)
        for node in path:
            was_inactive = node.n == 0
            node.update(reward)
            if was_inactive:
                self.active_nodes.append(node)
        for node in path:
            node.gamma = self._confidence_radius(node, t)

        self.update(self._last_point, reward)
        selected = self._selected_leaf
        selected.upper_score = self._upper_score(selected)
        selected.lower_score = self._lower_score(selected)
        best_leaf_score = selected.upper_score

        if self._should_split(selected, t, best_leaf_score):
            for child in self._split(selected):
                child.upper_score = self._upper_score(child)
                child.lower_score = self._lower_score(child)
                self._push_leaf(child, child.upper_score)
        else:
            self._push_leaf(selected, selected.upper_score)

        self._last_point = None
        self._selected_leaf = None

    def _path_to_root(self, node: CellNode) -> list[CellNode]:
        path = []
        current: CellNode | None = node
        while current is not None:
            path.append(current)
            current = current.parent
        path.reverse()
        return path

    def _confidence_radius(self, node: CellNode, t: int) -> float:
        if node.n == 0:
            return math.inf
        if self.sigma == 0:
            return 0.0
        active_count = max(1, len(self.active_nodes))
        log_term = math.log(2.0 * active_count * (t + 1) ** 2 / self.delta)
        return self.sigma * math.sqrt(2.0 * log_term / node.n)

    def _upper_score(self, node: CellNode) -> float:
        if not self.active_nodes:
            return math.inf
        center = node.center
        radius_term = self.lipschitz_constant * node.radius
        best = math.inf
        for active in self.active_nodes:
            distance = float(np.linalg.norm(center - active.center))
            score = (
                active.mean
                + active.gamma
                + self.lipschitz_constant * active.radius
                + self.lipschitz_constant * distance
                + radius_term
            )
            best = min(best, score)
        return float(best)

    def _lower_score(self, node: CellNode) -> float:
        if not self.active_nodes:
            return -math.inf
        center = node.center
        radius_term = self.lipschitz_constant * node.radius
        best = -math.inf
        for active in self.active_nodes:
            distance = float(np.linalg.norm(center - active.center))
            score = (
                active.mean
                - active.gamma
                - self.lipschitz_constant * active.radius
                - self.lipschitz_constant * distance
                - radius_term
            )
            best = max(best, score)
        return float(best)

    def _push_leaf(self, node: CellNode, score: float) -> None:
        version = next(self._heap_versions)
        node.heap_version = version
        heapq.heappush(self.leaf_heap, (-score, version, node.node_id))

    def _select_leaf(self, t: int) -> CellNode:
        while self.leaf_heap:
            negative_score, version, node_id = heapq.heappop(self.leaf_heap)
            node = self.nodes[node_id]
            if not node.is_leaf or version != node.heap_version:
                continue

            stored_score = -negative_score
            recomputed_score = self._upper_score(node)
            if self._scores_close(stored_score, recomputed_score):
                node.upper_score = recomputed_score
                node.lower_score = self._lower_score(node)
                return node

            node.upper_score = recomputed_score
            node.lower_score = self._lower_score(node)
            self._push_leaf(node, recomputed_score)

        raise RuntimeError("leaf heap is empty")

    def _scores_close(self, stored: float, recomputed: float) -> bool:
        if math.isinf(stored) and math.isinf(recomputed):
            return stored == recomputed
        return abs(stored - recomputed) <= self.lazy_tolerance

    def _should_split(self, node: CellNode, t: int, best_leaf_score: float) -> bool:
        if not node.is_leaf:
            return False
        if node.depth >= self.max_depth:
            return False
        if node.radius <= self.min_radius:
            return False
        tau_t = self.split_margin * math.sqrt(math.log(t + 1.0) / (t + 1.0))
        if node.upper_score < best_leaf_score - tau_t:
            return False
        enough_confidence = node.gamma <= self.split_threshold * self.lipschitz_constant * node.radius
        enough_samples = node.n >= self.min_samples_split
        return enough_confidence or enough_samples

    def _split(self, node: CellNode) -> list[CellNode]:
        lengths = node.upper - node.lower
        split_dim = int(np.argmax(lengths))
        midpoint = (node.lower[split_dim] + node.upper[split_dim]) / 2.0

        left_lower = node.lower.copy()
        left_upper = node.upper.copy()
        left_upper[split_dim] = midpoint

        right_lower = node.lower.copy()
        right_upper = node.upper.copy()
        right_lower[split_dim] = midpoint

        children = [
            self._new_node(left_lower, left_upper, node.depth + 1, node),
            self._new_node(right_lower, right_upper, node.depth + 1, node),
        ]
        node.children = children
        for child in children:
            self.nodes[child.node_id] = child
        return children
