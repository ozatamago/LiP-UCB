"""Shared statistics for the revision's experiment reports.

The protocol is the same in 4.1, 4.2 and 4.3, so it lives in one place:

  median and interquartile range   a robust description of the distribution
  mean                             the quantity an expected-regret analysis
                                   bounds, which is what the prior work on
                                   posterior sampling states
  95th percentile                  the quantity THIS paper's high-probability
                                   bound controls, so the empirical claim has
                                   to be made on it for the comparison with
                                   the analysis to be like-for-like

Ratios between two arms are taken over seed pairs: the arms share a seed, so
pairing removes the run-to-run variation that dominates each arm's marginal
spread.  Intervals come from a percentile bootstrap over those pairs.

Interval endpoints are reported rather than p-values.  The same ratio of 1.52
carries p = 0.28 at n = 10 and p = 1.3e-9 at n = 120, so a p-value reports the
seed budget at least as much as it reports the effect.
"""

from __future__ import annotations

import numpy as np

BOOT = 10_000
_STATISTICS = {
    "median": lambda a, ax: np.median(a, axis=ax),
    "mean": lambda a, ax: a.mean(axis=ax),
    "p95": lambda a, ax: np.percentile(a, 95, axis=ax),
}


def describe(values) -> dict:
    v = np.asarray(values, float)
    return {"n": int(v.size), "median": float(np.median(v)),
            "q1": float(np.percentile(v, 25)),
            "q3": float(np.percentile(v, 75)),
            "mean": float(v.mean()), "p95": float(np.percentile(v, 95))}


def paired_ratio(num, den, statistic="median", level=0.95,
                 rng=None, boot=BOOT) -> dict:
    """Percentile bootstrap for stat(num)/stat(den) over seed pairs."""
    rng = np.random.default_rng(20260920) if rng is None else rng
    num, den = np.asarray(num, float), np.asarray(den, float)
    f = _STATISTICS[statistic]
    point = float(f(num, 0) / f(den, 0))
    idx = rng.integers(0, num.size, size=(boot, num.size))
    draws = f(num[idx], 1) / f(den[idx], 1)
    lo, hi = np.percentile(draws, [(1 - level) / 2 * 100,
                                   (1 + level) / 2 * 100])
    return {"ratio": point, "lo": float(lo), "hi": float(hi),
            "n": int(num.size), "excludes_one": bool(hi < 1.0 or lo > 1.0)}


def pair(cells, key_a, key_b):
    """Value arrays for two arms restricted to the seeds they share.

    Restricting to the intersection rather than zipping is what makes the
    pairing real: the two arms need not have been run over the same seed
    block, and a silent misalignment would produce a ratio of unrelated runs.
    """
    a, b = cells.get(key_a), cells.get(key_b)
    if not a or not b:
        return None, None
    seeds = sorted(set(a) & set(b))
    return [a[s] for s in seeds], [b[s] for s in seeds]
