"""Phase-based Zooming with a continuous Euclidean covering oracle.

Kleinberg, Slivkins and Upfal (2008), Algorithm 2.3. The calibrated
confidence extension is documented in the accompanying audit, not attributed
to the original bounded-reward theorem without qualification.
"""
from __future__ import annotations

import numpy as np
from scipy.spatial import ConvexHull, QhullError

from lipucb.algorithms.base import BanditAlgorithm


def uncovered_point(centers, radii, bounds):
    """Maximize the minimum power distance on a 1D/2D rectangle.

    Power distance is ||x-c||^2-r^2. On each power cell it is convex,
    so its maximum occurs at a cell vertex. Vertices comprise rectangle
    corners, boundary breakpoints and interior lower-hull dual vertices.
    A positive maximum witnesses an uncovered point. No fixed grid is used.
    """
    bounds = np.asarray(bounds, dtype=float)
    centers, radii = np.asarray(centers), np.asarray(radii)
    dim = len(bounds)
    if len(centers) == 0:
        return bounds.mean(axis=1)
    if dim == 1:
        intervals = sorted(zip(centers[:, 0] - radii, centers[:, 0] + radii))
        left, upper = bounds[0]
        for lo, hi in intervals:
            if lo > left:
                return np.array([(left + min(lo, upper)) / 2])
            left = max(left, hi)
            if left >= upper:
                return None
        return np.array([(left + upper) / 2])
    if dim != 2:
        raise ValueError("The continuous oracle supports one or two dimensions")
    lo, hi = bounds[:, 0], bounds[:, 1]
    candidates = [[x, y] for x in bounds[0] for y in bounds[1]]
    weights = (centers * centers).sum(axis=1) - radii * radii
    n = len(centers)
    # Boundary vertices are breakpoints of a lower envelope of lines.
    for axis in (0, 1):
        other = 1 - axis
        slopes = -2 * centers[:, axis]
        for edge in bounds[other]:
            intercepts = weights - 2 * edge * centers[:, other]
            order = np.lexsort((intercepts, -slopes))
            lines, starts = [], []
            for j in order:
                slope, intercept = slopes[j], intercepts[j]
                if lines and slope == lines[-1][0]:
                    continue
                crossing = -np.inf
                while lines:
                    crossing = (intercept - lines[-1][1]) / (lines[-1][0] - slope)
                    if crossing > starts[-1]:
                        break
                    lines.pop()
                    starts.pop()
                if not lines:
                    crossing = -np.inf
                lines.append((slope, intercept))
                starts.append(crossing)
            for value in starts:
                if lo[axis] <= value <= hi[axis]:
                    point = [0., 0.]
                    point[axis], point[other] = value, edge
                    candidates.append(point)
    if n >= 3:
        lifted = np.column_stack((centers, weights))
        if n == 3:
            triples = np.array([[0, 1, 2]])
        else:
            try:
                hull = ConvexHull(lifted)
                triples = hull.simplices[hull.equations[:, 2] < 0]
            except QhullError:
                # Degenerate lifts: enumerate without random perturbation.
                from itertools import combinations
                triples = np.asarray(list(combinations(range(n), 3)))
        a, b, c = triples.T
        matrix = 2 * np.stack((centers[b] - centers[a], centers[c] - centers[a]), axis=1)
        rhs = np.stack((weights[b] - weights[a], weights[c] - weights[a]), axis=1)
        valid = np.linalg.det(matrix) != 0
        points = np.linalg.solve(matrix[valid], rhs[valid, :, None])[..., 0]
        points = points[np.all((points >= lo) & (points <= hi), axis=1)]
        candidates.extend(points)
    candidates = np.asarray(candidates)
    power = ((candidates[:, None] - centers[None, :]) ** 2).sum(axis=2) - radii**2
    minima = power.min(axis=1)
    best = int(np.argmax(minima))
    return candidates[best].copy() if minima[best] > 0 else None


class CoverZooming(BanditAlgorithm):
    """Algorithm 2.3 on d(x,y)=min(1,L||x-y||_2).

    Means must be in [0,1]. Supported noise bounds are sigma in [0.1,0.5].
    The restriction makes the clean-phase gap lemma valid with its original
    constant after the first sample. Stock mode keeps the original radius.
    """
    implementation_version = "cover_zooming_v1"

    def __init__(self, bounds, rng, lipschitz_constant, sigma=.1, calibrated=True):
        super().__init__(name="zooming_cover_cal" if calibrated else "zooming_cover_stock",
                         bounds=bounds, rng=rng)
        self.sigma = float(sigma)
        if not .1 <= self.sigma <= .5:
            raise ValueError("Audited noise range is [0.1,0.5]")
        self.lipschitz_constant = float(lipschitz_constant)
        if not self.lipschitz_constant > 0 or len(bounds) not in (1, 2):
            raise ValueError("Require positive L and dimension 1 or 2")
        self.calibrated = calibrated
        self.phase, self.phase_round = 1, 0
        self.centers = np.empty((0, len(bounds)))
        self.counts = np.empty(0, dtype=int)
        self.means = np.empty(0)
        self.selected = None

    def radii(self):
        scale = 2 * self.sigma if self.calibrated else 1.
        radii = scale * np.sqrt(8 * self.phase / (2 + self.counts))
        radii[self.counts == 0] = 2 * np.sqrt(self.phase)
        return radii

    def ask(self):
        if self.phase_round == 2**self.phase:
            self.phase += 1
            self.phase_round = 0
            self.centers = np.empty((0, self.dimension))
            self.counts = np.empty(0, dtype=int)
            self.means = np.empty(0)
        radii = self.radii()
        point = (None if np.any(radii >= 1.) else uncovered_point(
            self.centers, radii / self.lipschitz_constant, self.bounds))
        if point is not None:
            self.centers = np.vstack((self.centers, point))
            self.counts = np.append(self.counts, 0)
            self.means = np.append(self.means, 0.)
            radii = self.radii()
        self.selected = int(np.argmax(self.means + 2 * radii))
        return self.centers[self.selected].copy()

    def update(self, x, reward):
        if self.selected is None or not np.array_equal(x, self.centers[self.selected]):
            raise RuntimeError("Reward does not match the selected arm")
        arm = self.selected
        self.counts[arm] += 1
        self.means[arm] += (reward - self.means[arm]) / self.counts[arm]
        self.phase_round += 1
        self.selected = None
        super().update(x, reward)
