"""Faithful implementation of the Gökcesu–Gökcesu noisy Piyavskii–Shubert
algorithm (AAAI 2024; arXiv:2108.10859), mirrored for maximization.

Source specification (verified against the paper):

- Algorithm 1 (Global Optimization Algorithmic Framework): evaluate both
  boundaries; maintain a candidate list X with at most one candidate per
  interval between adjacent evaluated points; a candidate is admitted only
  if its score beats the best evaluation so far (pruning); evaluate the
  candidate with the best score; when X becomes empty, "while true do:
  evaluate the point with the best evaluation in Y" (terminal commit loop).
- Lemma 1 / Remark 1 (traditional PS choice, L-Lipschitz): candidate is the
  cone intersection; with this choice Algorithm 1 "is equal to the
  traditional Piyavskii–Shubert algorithm". Maximization mirror:
      x_c = ((x_l + x_r) + (fbar_r - fbar_l) / L) / 2,
      s   = (fbar_l + fbar_r + L (x_r - x_l)) / 2.
- Appendix B / Theorem 7 (noise): "evaluating each candidate K times and
  utilize the average of samples as its evaluation", with
  K = T^{2 alpha/(1+2 alpha)}; for Lipschitz continuity (alpha = 1) this is
  K = ceil(T^{2/3}). NO confidence width is added anywhere: the averaged
  values are plugged into the scores as-is, and the guarantee is on the
  EXPECTED regret under i.i.d. Gaussian noise.

Candidate persistence -- the one point where the paper offers two readings,
so both are implemented and both are reported (``ps_rule``):

- ``ps_rule="algorithm1"`` (default). Steps 4, 7 and 8 admit a candidate only
  if its score beats the best evaluation in Y *at admission time*; the printed
  algorithm contains no step that revisits that test later. A stored
  candidate therefore stays in X until step 6 selects it, even if a later
  evaluation has overtaken its score.
- ``ps_rule="remark4"``. Remark 4 of the same paper: "We can further increase
  computational efficiency by eliminating the potential queries with scores
  that are higher than the minimum function evaluation queried so far." Read
  as a selection-time filter, this discards stale candidates instead of
  evaluating them, which empties X sooner and moves the algorithm into the
  terminal loop earlier. On a fixed horizon that is a different query
  sequence, not just a speed-up, so it is a genuine second reading -- and it
  is the reading that favours the baseline.

The terminal loop needs no choice: steps 10-12 read "while true do: evaluate
the point x with minimum evaluation f(x) in Y", and Y keeps accumulating, so
the incumbent is re-selected from the running averages every round. That is
what ``_next_location`` does when X is empty (mirrored to a maximum). Note
that PRUNED REGIONS ARE STILL NEVER REVISITED -- pruning is irreversible in
Algorithm 1 -- which is the structural property that distinguishes this
method from LiP-UCB's validity-preserving envelopes.

- With noisy plug-ins the cone intersection can fall outside (x_l, x_r);
  it is clipped into the open interval.

The UCB-strengthened variant in gg_ps_ucb.py is NOT this algorithm; it adds
confidence widths that the original does not have.
"""

from __future__ import annotations

import heapq
import math

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm


class GGPluginPS(BanditAlgorithm):
    """GG Algorithm 1 + Lemma 1 + Theorem 7 averaging (maximization)."""

    def __init__(
        self,
        bounds: tuple[tuple[float, float], ...],
        rng: np.random.Generator,
        horizon: int,
        lipschitz_constant: float = 1.0,
        repeats: int | None = None,
        ps_rule: str = "algorithm1",
    ) -> None:
        if ps_rule not in {"algorithm1", "remark4"}:
            raise ValueError(
                "ps_rule must be 'algorithm1' (the printed algorithm) or "
                f"'remark4' (its optional candidate elimination); got {ps_rule!r}"
            )
        if len(bounds) != 1:
            raise ValueError("GGPluginPS supports d = 1 only")
        if horizon < 2:
            raise ValueError("horizon must be at least 2")
        if lipschitz_constant <= 0:
            raise ValueError("lipschitz_constant must be positive")
        if repeats is not None and repeats < 1:
            raise ValueError("repeats must be a positive integer")

        super().__init__(name="gg_ps_plugin", bounds=bounds, rng=rng)
        self.horizon = int(horizon)
        self.lipschitz_constant = float(lipschitz_constant)
        self.ps_rule = ps_rule
        # Theorem 7 with alpha = 1 (Lipschitz continuity): K = T^(2/3).
        self.repeats = (
            int(repeats)
            if repeats is not None
            else max(1, math.ceil(self.horizon ** (2.0 / 3.0)))
        )

        self._low, self._high = float(bounds[0][0]), float(bounds[0][1])
        # location -> [n_samples, reward_sum]; averages are the plug-ins.
        self._stats: dict[float, list[float]] = {}
        # max-heap of candidates: (-score, x_c, x_l, x_r)
        self._candidates: list[tuple[float, float, float, float]] = []
        self._pending: list[float] = [self._high, self._low]  # boundaries first
        self._current: float | None = None
        self._committed = False

    # ------------------------------------------------------------------
    def _mean(self, x: float) -> float:
        n, total = self._stats[x]
        return total / n

    def _best_evaluation(self) -> float:
        return max(self._mean(x) for x in self._stats)

    def _push_candidate(self, x_l: float, x_r: float) -> None:
        """Lemma 1 candidate for interval (x_l, x_r), with pruning."""
        if x_r - x_l <= 1e-12:
            return
        f_l, f_r = self._mean(x_l), self._mean(x_r)
        L = self.lipschitz_constant
        score = 0.5 * (f_l + f_r + L * (x_r - x_l))
        # Pruning: admit only if the score beats the best evaluation so far.
        if score <= self._best_evaluation():
            return
        x_c = 0.5 * ((x_l + x_r) + (f_r - f_l) / L)
        eps = 1e-9 * (x_r - x_l)
        x_c = min(max(x_c, x_l + eps), x_r - eps)
        heapq.heappush(self._candidates, (-score, x_c, x_l, x_r))

    def _next_location(self) -> float:
        if self.ps_rule == "remark4":
            # Remark 4: eliminate stored candidates whose score no longer
            # beats the best evaluation. Mirrored to a maximum.
            best = self._best_evaluation()
            while self._candidates:
                neg_score, x_c, x_l, x_r = heapq.heappop(self._candidates)
                if -neg_score > best:
                    self._interval = (x_l, x_r)
                    return x_c
        elif self._candidates:
            # Step 6 removes the best stored candidate from X. The printed
            # algorithm revalidates nothing.
            _, x_c, x_l, x_r = heapq.heappop(self._candidates)
            self._interval = (x_l, x_r)
            return x_c

        # Steps 10-12: evaluate the point with the best evaluation in Y,
        # re-selected each round from the running averages.
        self._committed = True
        self._interval = None
        return max(self._stats, key=self._mean)

    # ------------------------------------------------------------------
    def ask(self) -> np.ndarray:
        if self._current is None:
            if self._pending:
                self._current = self._pending.pop()
            else:
                self._current = self._next_location()
            self._count_this_location = 0
        return np.array([self._current])

    def receive_reward(self, t: int, reward: float) -> None:
        if self._last_point is None or self._current is None:
            raise RuntimeError("receive_reward called before pull")
        x = self._current
        entry = self._stats.setdefault(x, [0, 0.0])
        entry[0] += 1
        entry[1] += float(reward)
        self._count_this_location += 1

        if self._committed:
            # Keep averaging the incumbent; re-select the argmax next round.
            self._current = None
        elif self._count_this_location >= self.repeats:
            # Location finalized: split its interval into two new candidates.
            if getattr(self, "_interval", None) is not None:
                x_l, x_r = self._interval
                self._push_candidate(x_l, x)
                self._push_candidate(x, x_r)
            elif not self._pending and len(self._stats) == 2:
                # Both boundaries done: seed the candidate for (low, high).
                self._push_candidate(self._low, self._high)
            self._current = None

        self.update(self._last_point, reward)
        self._last_point = None
