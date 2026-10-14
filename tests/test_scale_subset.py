"""The prefix-family variant must be exactly what it claims to be."""

from __future__ import annotations

import numpy as np
import pytest

from lipucb.algorithms.lip_ucb_ablations import (
    ScaleSubsetLiPUCB, SingleScaleLiPUCB)
from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.experiment.registry import make_benchmark


def _common(horizon: int = 400):
    benchmark = make_benchmark("triangle_peak08")
    return dict(bounds=benchmark.bounds, horizon=horizon,
                lipschitz_constant=float(benchmark.lipschitz_constant),
                sigma=0.1, delta=0.05, tie_break="first")


def test_subset_keeps_exactly_the_prefix_of_scales():
    algo = ScaleSubsetLiPUCB(rng=np.random.default_rng(0), scale=3,
                             allow_scale_beyond_M=True, **_common())
    assert algo.retained == (0, 1, 2, 3)
    cells = algo._cells_containing(np.array([0.37]))
    assert sorted({m for m, _, _ in cells}) == [0, 1, 2, 3]


def test_subset_at_the_full_depth_covers_the_same_scales_as_the_reference():
    """A prefix reaching M is the reference's cover, so the comparison
    between them isolates the union-bound constant, nothing else."""
    kwargs = _common()
    reference = FaithfulLiPUCB(rng=np.random.default_rng(0), **kwargs)
    algo = ScaleSubsetLiPUCB(rng=np.random.default_rng(0),
                             scale=reference.M, **kwargs)
    x = np.array([0.37])
    assert ({m for m, _, _ in algo._cells_containing(x)}
            == {m for m, _, _ in reference._cells_containing(x)})


def test_subset_of_one_scale_is_not_the_single_scale_variant():
    """scale=0 retains {0}, the same cover as SingleScale(0); the union-bound
    constants must therefore agree, or the two are not comparable."""
    kwargs = _common()
    subset = ScaleSubsetLiPUCB(rng=np.random.default_rng(0), scale=0, **kwargs)
    single = SingleScaleLiPUCB(rng=np.random.default_rng(0), scale=0, **kwargs)
    assert subset.retained == (0,)
    assert subset.subset_cells == single.single_scale_cells
    assert subset._log_const == pytest.approx(single._log_const)


def test_union_bound_grows_with_the_retained_prefix():
    """The constant has to be the honest one for the cover actually used:
    above a single scale's and below the whole family's."""
    kwargs = _common()
    reference = FaithfulLiPUCB(rng=np.random.default_rng(0), **kwargs)
    constants = [
        ScaleSubsetLiPUCB(rng=np.random.default_rng(0), scale=k,
                          **kwargs)._log_const
        for k in range(reference.M + 1)]
    assert constants == sorted(constants)
    assert constants[-1] == pytest.approx(reference._log_const)
