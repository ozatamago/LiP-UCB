from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

import numpy as np

from lipucb.algorithms.base import BanditAlgorithm
from lipucb.algorithms.grid_ucb import GridUCB
from lipucb.algorithms.lip_ucb import SparseMultiscaleLiPUCB
from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.algorithms.lip_ucb_ablations import (
    AuditedGridLiPUCB,
    ExactMax1DLiPUCB,
    NoPropagationLiPUCB,
    NoRecursiveLiPUCB,
    ScaleSubsetLiPUCB,
    SingleScaleLiPUCB,
    TightConfidenceLiPUCB,
)
from lipucb.algorithms.deterministic_partition import DeterministicBinaryPartition
from lipucb.algorithms.gg_ps_ucb import GGRepeatedSamplingPSUCB
from lipucb.algorithms.gg_ps_plugin import GGPluginPS
from lipucb.algorithms.pyxab_baselines import (
    PyXABDOO,
    PyXABHCT,
    PyXABPCT,
    PyXABPOO,
    PyXABSOO,
    PyXABStoSOO,
)
from lipucb.algorithms.pyxab_hoo import PyXABHOO
from lipucb.algorithms.pyxab_zooming import PyXABZooming
from lipucb.algorithms.random_search import RandomSearch
from lipucb.benchmarks.base import Benchmark
from lipucb.benchmarks.functions_1d import (
    Sine1D,
    SinePeak08,
    Triangle1D,
    TrianglePeak08,
    TwoPeak1D,
)
from lipucb.benchmarks.functions_2d import (
    MultiPeak2D,
    Ridge2D,
    SinglePeak2D,
    SinglePeak2DMid,
)
from lipucb.benchmarks.noise import (
    BernoulliNoise,
    BoundedZeroMeanNoise,
    GaussianNoise,
    NoNoise,
    RademacherNoise,
    UniformNoise,
)


BENCHMARKS = {
    "triangle_1d": Triangle1D,
    "sine_1d": Sine1D,
    "single_peak_2d": SinglePeak2D,
    "multi_peak_2d": MultiPeak2D,
    "single_peak_2d_mid": SinglePeak2DMid,
    "two_peak_1d": TwoPeak1D,
    "triangle_peak08": TrianglePeak08,
    "sine_peak08": SinePeak08,
    "ridge_2d": Ridge2D,
}

NOISES = {
    "none": NoNoise,
    "no_noise": NoNoise,
    "noiseless": NoNoise,
    "gaussian": GaussianNoise,
    "rademacher": RademacherNoise,
    "uniform": UniformNoise,
    "bernoulli": BernoulliNoise,
    "bounded": BoundedZeroMeanNoise,
    "bounded_zero_mean": BoundedZeroMeanNoise,
}

ALGORITHMS = {
    "hoo_reference": PyXABHOO, "hct_reference": PyXABHCT,
    "poo_hct_reference": PyXABPOO, "gpo_hct_reference": PyXABPCT,
    "grid_ucb_exact_cal": GridUCB, "grid_ucb_exact_rm": GridUCB, "hoo_matched_v2": PyXABHOO,
    "random": RandomSearch,
    "grid_ucb": GridUCB,
    "lip_ucb": SparseMultiscaleLiPUCB,
    "lip_ucb_faithful": FaithfulLiPUCB,
    "hoo": PyXABHOO,
    "zooming": PyXABZooming,
    "soo": PyXABSOO,
    "doo": PyXABDOO,
    "sto_soo": PyXABStoSOO,
    "stosoo": PyXABStoSOO,
    "hct": PyXABHCT,
    "pct": PyXABPCT,
    "gpo_hct": PyXABPCT,
    "gpo_hct_cal": PyXABPCT,
    "gpo_hct_geocal": PyXABPCT,
    "poo": PyXABPOO,
    # Geometry-calibrated variants: smoothness parameters (nu, rho) derived
    # from the benchmark's true Lipschitz constant, run on the deterministic
    # longest-side partition. Confidence terms remain at library defaults.
    "hoo_geocal": PyXABHOO,
    "zooming_geocal": PyXABZooming,
    "hct_geocal": PyXABHCT,
    "poo_geocal": PyXABPOO,
    "pct_geocal": PyXABPCT,
    # Rate-matched (log-factors-ignored) discretization for GridUCB.
    "grid_ucb_rm": GridUCB,
    # Noise-calibrated variants (Major Issue 4.1): geometry calibrated as in
    # the *_geocal entries AND the confidence width rescaled to the
    # observation model's sub-Gaussian parameter. The *_geocal entries are
    # kept so the two revisions can be compared.
    "grid_ucb_cal": GridUCB,
    "hoo_cal": PyXABHOO,
    "zooming_cal": PyXABZooming,
    "hct_cal": PyXABHCT,
    "poo_cal": PyXABPOO,
    "pct_cal": PyXABPCT,
    "sto_soo_cal": PyXABStoSOO,
    # Repeated-sampling PS-UCB (pointwise averaging, no propagation);
    # NOTE: UCB-strengthened variant, NOT the original GG algorithm.
    "gg_ps_ucb": GGRepeatedSamplingPSUCB,
    # Faithful Gokcesu-Gokcesu Algorithm 1 + Lemma 1 + Theorem 7 averaging.
    "gg_ps_plugin": GGPluginPS,
    # Major Issue 4.2 ablations. Each removes exactly one ingredient of
    # Algorithm 2; see paper/manuscript_revision/ablation_spec_4_2.md.
    "lip_ucb_no_recursive": NoRecursiveLiPUCB,      # variant A
    "lip_ucb_single_scale": SingleScaleLiPUCB,      # variant B (needs `scale`)
    "lip_ucb_scale_subset": ScaleSubsetLiPUCB,      # prefix {0..scale}
    "lip_ucb_no_propagation": NoPropagationLiPUCB,  # variant C
    # Issue 4.3: exact argmax over the domain instead of over a grid.
    "lip_ucb_exact_max": ExactMax1DLiPUCB,
    # The reference grid selection with the exact envelope kept alongside,
    # so the maximization error each round can be measured (Issue 4.3).
    "lip_ucb_grid_audited": AuditedGridLiPUCB,
    # Where the confidence budget goes (needs `confidence_rule`).
    "lip_ucb_tight_confidence": TightConfidenceLiPUCB,
    # Variant E: the reference class at a rescaled argmax grid. The two
    # coarse conditions break the hypothesis of the finite-grid corollary and
    # are run with require_grid_condition=False deliberately.
    "lip_ucb_grid_q025": FaithfulLiPUCB,
    "lip_ucb_grid_q050": FaithfulLiPUCB,
    "lip_ucb_grid_q200": FaithfulLiPUCB,
}


# Variant E: multiplier on the default argmax resolution. The multiplier is
# applied to the number of grid INTERVALS (q - 1) so the spacing h scales
# exactly by 1 / multiplier.
GRID_SENSITIVITY_MULTIPLIERS = {
    "lip_ucb_grid_q025": 0.25,
    "lip_ucb_grid_q050": 0.5,
    "lip_ucb_grid_q200": 2.0,
}

# Every algorithm built by _make_faithful_family, i.e. FaithfulLiPUCB and its
# 4.2 ablations. Shared construction is deliberate: the one-factor-at-a-time
# claim requires that sigma, delta, the grid, the tie-break and the seed come
# from the same code path for every variant.
FAITHFUL_FAMILY = (
    "lip_ucb_faithful",
    "lip_ucb_no_recursive",
    "lip_ucb_single_scale",
    "lip_ucb_scale_subset",
    "lip_ucb_no_propagation",
    "lip_ucb_exact_max",
    "lip_ucb_grid_audited",
    "lip_ucb_tight_confidence",
    *GRID_SENSITIVITY_MULTIPLIERS,
)


def _make_faithful_family(
    name: str,
    benchmark: Benchmark,
    rng: np.random.Generator,
    params: Mapping[str, Any],
) -> BanditAlgorithm:
    """Construct FaithfulLiPUCB or one of its 4.2 ablations.

    One code path for the whole family, so no variant can differ from the
    reference in anything other than its own single factor.
    """
    horizon = int(params["horizon"])
    lipschitz = float(
        params.get("lipschitz_constant") or benchmark.lipschitz_constant
    )
    sigma = float(params.get("sigma", params.get("noise_sigma", 0.1)))
    d = benchmark.dimension

    grid = params.get("grid_points_per_axis")
    grid = None if grid is None else int(grid)
    multiplier = GRID_SENSITIVITY_MULTIPLIERS.get(name)
    if multiplier is not None:
        if grid is not None:
            raise ValueError(
                f"{name} sets the argmax grid itself; remove "
                "grid_points_per_axis"
            )
        default_q = FaithfulLiPUCB.default_grid_points_per_axis(
            d, lipschitz, sigma, horizon
        )
        grid = int(round((default_q - 1) * multiplier)) + 1

    require = params.get("require_grid_condition")
    if require is None:
        # The coarse conditions of variant E are outside the hypothesis of
        # Corollary 13 by design; anything else must satisfy it.
        require = True if multiplier is None else multiplier >= 1.0

    kwargs: dict[str, Any] = {
        "bounds": benchmark.bounds,
        "rng": rng,
        "horizon": horizon,
        "lipschitz_constant": lipschitz,
        "sigma": sigma,
        "delta": float(params.get("delta", 0.05)),
        "tie_break": str(params.get("tie_break", "first")),
        "require_grid_condition": bool(require),
        "diagnostics": bool(params.get("diagnostics", False)),
        "propagation_gap": bool(params.get("propagation_gap", False)),
        "beta_coefficient": params.get("beta_coefficient"),
    }
    if grid is not None:
        kwargs["grid_points_per_axis"] = grid
    anchor = params.get("grid_anchor")
    if anchor is not None:
        kwargs["grid_anchor"] = float(anchor)

    if name in ("lip_ucb_single_scale", "lip_ucb_scale_subset"):
        scale = params.get("scale")
        if scale is None:
            raise ValueError(
                "lip_ucb_single_scale requires an explicit `scale`: the "
                "variant exists to show that no fixed member of the scale "
                "family works at every horizon, so a default would beg the "
                "question"
            )
        cls = (ScaleSubsetLiPUCB if name == "lip_ucb_scale_subset"
               else SingleScaleLiPUCB)
        return cls(
            scale=int(scale),
            allow_scale_beyond_M=bool(params.get("allow_scale_beyond_M", False)),
            **kwargs,
        )
    if name == "lip_ucb_no_recursive":
        return NoRecursiveLiPUCB(
            naive_envelope=bool(params.get("naive_envelope", False)), **kwargs
        )
    if name == "lip_ucb_exact_max":
        return ExactMax1DLiPUCB(
            validate=bool(params.get("validate_exact_max", False)),
            tolerance=float(params.get("tolerance", 0.0)),
            **kwargs
        )
    if name == "lip_ucb_grid_audited":
        return AuditedGridLiPUCB(**kwargs)
    if name == "lip_ucb_tight_confidence":
        rule = params.get("confidence_rule")
        if rule is None:
            raise ValueError(
                "lip_ucb_tight_confidence requires an explicit "
                "`confidence_rule`: the variant exists to compare the "
                "allocations, so a default would hide which one ran"
            )
        return TightConfidenceLiPUCB(
            confidence_rule=str(rule),
            coefficient=float(params.get("confidence_coefficient", 1.0)),
            **kwargs,
        )
    if name == "lip_ucb_no_propagation":
        return NoPropagationLiPUCB(
            local_index=str(params.get("local_index", "cone_truncated")),
            **kwargs,
        )
    return FaithfulLiPUCB(**kwargs)


def make_benchmark(name: str) -> Benchmark:
    try:
        return BENCHMARKS[name]()
    except KeyError as exc:
        raise ValueError(f"unknown benchmark: {name}") from exc


def make_noise(
    name: str,
    sigma: float = 0.1,
) -> (
    NoNoise
    | GaussianNoise
    | RademacherNoise
    | UniformNoise
    | BernoulliNoise
    | BoundedZeroMeanNoise
):
    if name in {"gaussian", "rademacher", "uniform", "bounded", "bounded_zero_mean"}:
        noise_cls = NOISES[name]
        return noise_cls(sigma=sigma)
    if name == "bernoulli":
        return BernoulliNoise()
    try:
        return NOISES[name]()
    except KeyError as exc:
        raise ValueError(f"unknown noise: {name}") from exc


def _geocal_smoothness(benchmark: Benchmark) -> tuple[float, float]:
    """Valid HOO-style smoothness parameters for an L-Lipschitz objective on
    the deterministic longest-side binary partition of [0, 1]^d.

    diam(depth h) <= 2 sqrt(d) 2^(-h/d), so L * diam(h) <= nu * rho^h with
    nu = 2 sqrt(d) L and rho = 2^(-1/d); for d = 1 the tree gives
    diam(h) = 2^(-h) exactly, so nu = L and rho = 1/2 suffice.
    """
    d = benchmark.dimension
    L = float(benchmark.lipschitz_constant)
    if d == 1:
        return L, 0.5
    return 2.0 * math.sqrt(d) * L, 2.0 ** (-1.0 / d)


def _rate_matched_grid_size(
    benchmark: Benchmark, horizon: int, sigma: float | None = None
) -> int:
    """Per-axis grid size for GridUCB from the rate-matched arm count.

    Balancing the discretization error ``L T K^(-1/d)`` against the finite-armed
    statistical term ``sigma sqrt(K T)`` gives

        K = (L sqrt(T) / sigma)^(2d/(d+2)).

    ``sigma=None`` reproduces the legacy rule ``K = (L^d T^(d/2))^(2/(d+2))``,
    which is the same expression at ``sigma = 1`` and is therefore not
    rate-balanced for any other noise level. The legacy rule is kept so that
    the confidence-width change can be measured on its own before the grid is
    also changed.
    """
    d = benchmark.dimension
    L = float(benchmark.lipschitz_constant)
    if sigma is None:
        arms = max(2.0, (L**d * float(horizon) ** (d / 2.0)) ** (2.0 / (d + 2.0)))
    else:
        if sigma <= 0:
            raise ValueError("calibrated grid rule requires sigma > 0")
        arms = max(
            2.0,
            (L * math.sqrt(float(horizon)) / sigma) ** (2.0 * d / (d + 2.0)),
        )
    return max(2, int(round(arms ** (1.0 / d))))


def _resolve_partition(params: Mapping[str, Any]) -> type | None:
    """Map the config-level partition name to a PyXAB partition class."""
    name = params.get("partition")
    if name is None:
        return None
    if name == "deterministic":
        return DeterministicBinaryPartition
    raise ValueError(f"unknown partition: {name}")


def make_algorithm(
    name: str,
    benchmark: Benchmark,
    rng: np.random.Generator,
    params: Mapping[str, Any] | None = None,
) -> BanditAlgorithm:
    params = dict(params or {})
    corrected_gpo = name in {"gpo_hct", "gpo_hct_cal", "gpo_hct_geocal"}
    name = {"gpo_hct": "pct", "gpo_hct_cal": "pct_cal",
            "gpo_hct_geocal": "pct_geocal"}.get(name, name)
    if name in ("zooming_cover_cal", "zooming_cover_stock"):
        from lipucb.algorithms.cover_zooming import CoverZooming
        return CoverZooming(
            bounds=benchmark.bounds, rng=rng,
            lipschitz_constant=float(benchmark.lipschitz_constant),
            sigma=float(params.get("sigma", params.get("noise_sigma", 0.1))),
            calibrated=name == "zooming_cover_cal",
        )
    if name == "random":
        return RandomSearch(bounds=benchmark.bounds, rng=rng)
    if name == "grid_ucb":
        return GridUCB(
            bounds=benchmark.bounds,
            rng=rng,
            grid_size=int(params.get("grid_size", 101)),
            exploration=float(params.get("exploration", 2.0)),
            random_initialization=bool(params.get("random_initialization", False)),
        )
    if name == "lip_ucb":
        max_depth = params.get("max_depth")
        return SparseMultiscaleLiPUCB(
            bounds=benchmark.bounds,
            rng=rng,
            lipschitz_constant=float(
                params.get("lipschitz_constant") or benchmark.lipschitz_constant
            ),
            sigma=float(params.get("sigma", params.get("noise_sigma", 0.1))),
            delta=float(params.get("delta", 0.05)),
            max_depth=None if max_depth is None else int(max_depth),
            split_threshold=float(params.get("split_threshold", 1.0)),
            min_samples_split=int(params.get("min_samples_split", 2)),
            lazy_tolerance=float(params.get("lazy_tolerance", 1.0e-10)),
            split_margin=float(params.get("split_margin", 1.0)),
            random_initialization=bool(params.get("random_initialization", False)),
        )
    if name in FAITHFUL_FAMILY:
        return _make_faithful_family(name, benchmark, rng, params)
    if name in {"hoo_reference", "hct_reference", "poo_hct_reference", "gpo_hct_reference"}:
        from lipucb.algorithms.audited_baselines import ReferenceTreeBandit
        nu, rho = _geocal_smoothness(benchmark)
        return ReferenceTreeBandit(name, benchmark.bounds, rng, int(params["horizon"]),
                                   nu, rho, float(params.get("sigma", .1)),
                                   float(params.get("delta", .05)))
    if name in {"grid_ucb_exact_cal", "grid_ucb_exact_rm", "hoo_matched_v2"}:
        from lipucb.algorithms.audited_baselines import ExactGridUCB, RefreshedMatchedTHOO
        if name == "hoo_matched_v2":
            if params.get("confidence_coefficient_hoo") is None:
                raise ValueError("hoo_matched_v2 requires a matched coefficient")
            algo = make_algorithm("hoo_cal", benchmark, rng, params)
            inner = algo._algo
            algo._algo = RefreshedMatchedTHOO(
                nu=inner.nu, rho=inner.rho, rounds=inner.rounds,
                domain=[[a,b] for a,b in benchmark.bounds],
                partition=DeterministicBinaryPartition, sigma=algo.sigma,
                beta_coefficient=algo.beta_coefficient)
            algo.implementation_version = RefreshedMatchedTHOO.implementation_version
        else:
            legacy = "grid_ucb_cal" if name.endswith("_cal") else "grid_ucb_rm"
            algo = make_algorithm(legacy, benchmark, rng, params)
            algo.__class__ = ExactGridUCB
        return algo
    if name == "hoo":
        return PyXABHOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            nu=float(params.get("nu", 1.0)),
            rho=float(params.get("rho", 0.5)),
            partition=_resolve_partition(params),
        )
    if name == "zooming":
        return PyXABZooming(
            bounds=benchmark.bounds,
            rng=rng,
            nu=float(params.get("nu", 1.0)),
            rho=float(params.get("rho", 0.9)),
            random_initialization=bool(params.get("random_initialization", False)),
            partition=_resolve_partition(params),
        )
    if name == "soo":
        return PyXABSOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            h_max=int(params.get("h_max", 100)),
            partition=_resolve_partition(params),
        )
    if name == "doo":
        return PyXABDOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            partition=_resolve_partition(params),
        )
    if name in {"sto_soo", "stosoo"}:
        k = params.get("k")
        return PyXABStoSOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            k=None if k is None else int(k),
            h_max=int(params.get("h_max", 100)),
            delta=float(params["delta"]) if params.get("delta") is not None else None,
            partition=_resolve_partition(params),
        )
    if name == "hct":
        return PyXABHCT(
            bounds=benchmark.bounds,
            rng=rng,
            nu=float(params.get("nu", 1.0)),
            rho=float(params.get("rho", 0.5)),
            c=float(params.get("hct_c", 0.1)),
            delta=float(params.get("delta", 0.01)),
            partition=_resolve_partition(params),
        )
    if name == "pct":
        return PyXABPCT(
            corrected_gpo=corrected_gpo,
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            numax=float(params.get("numax", 1.0)),
            rhomax=float(params.get("rhomax", 0.9)),
            partition=_resolve_partition(params),
        )
    if name == "poo":
        return PyXABPOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            numax=float(params.get("numax", 1.0)),
            rhomax=float(params.get("rhomax", 0.9)),
            partition=_resolve_partition(params),
        )
    if name == "hoo_geocal":
        nu, rho = _geocal_smoothness(benchmark)
        return PyXABHOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            nu=nu,
            rho=rho,
            partition=DeterministicBinaryPartition,
            fast=True,
        )
    if name == "zooming_geocal":
        nu, rho = _geocal_smoothness(benchmark)
        return PyXABZooming(
            bounds=benchmark.bounds,
            rng=rng,
            nu=nu,
            rho=rho,
            random_initialization=bool(params.get("random_initialization", False)),
            partition=DeterministicBinaryPartition,
        )
    if name == "hct_geocal":
        nu, rho = _geocal_smoothness(benchmark)
        return PyXABHCT(
            bounds=benchmark.bounds,
            rng=rng,
            nu=nu,
            rho=rho,
            c=float(params.get("hct_c", 0.1)),
            delta=float(params.get("delta", 0.01)),
            partition=DeterministicBinaryPartition,
        )
    if name == "poo_geocal":
        nu, rho = _geocal_smoothness(benchmark)
        return PyXABPOO(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            numax=nu,
            rhomax=max(float(params.get("rhomax", 0.9)), rho),
            partition=DeterministicBinaryPartition,
        )
    if name == "pct_geocal":
        nu, rho = _geocal_smoothness(benchmark)
        return PyXABPCT(
            corrected_gpo=corrected_gpo,
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            numax=nu,
            rhomax=max(float(params.get("rhomax", 0.9)), rho),
            partition=DeterministicBinaryPartition,
        )
    if name == "gg_ps_ucb":
        if benchmark.dimension != 1:
            raise ValueError("gg_ps_ucb supports one-dimensional benchmarks only")
        repeats = params.get("gg_repeats")
        return GGRepeatedSamplingPSUCB(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            lipschitz_constant=float(
                params.get("lipschitz_constant") or benchmark.lipschitz_constant
            ),
            sigma=float(params.get("sigma", params.get("noise_sigma", 0.1))),
            delta=float(params.get("delta", 0.05)),
            repeats=None if repeats is None else int(repeats),
        )
    if name == "gg_ps_plugin":
        if benchmark.dimension != 1:
            raise ValueError("gg_ps_plugin supports one-dimensional benchmarks only")
        repeats = params.get("gg_repeats")
        return GGPluginPS(
            bounds=benchmark.bounds,
            rng=rng,
            horizon=int(params["horizon"]),
            lipschitz_constant=float(
                params.get("lipschitz_constant") or benchmark.lipschitz_constant
            ),
            repeats=None if repeats is None else int(repeats),
            ps_rule=str(params.get("ps_rule", "algorithm1")),
        )
    if name in {
        "hoo_cal", "zooming_cal", "hct_cal", "poo_cal", "pct_cal",
        "sto_soo_cal", "grid_ucb_cal",
    }:
        sigma = float(params.get("sigma", params.get("noise_sigma", 0.1)))
        if sigma <= 0:
            raise ValueError(
                f"{name} requires sigma > 0; noiseless runs are outside the "
                "scope of the statistical calibration"
            )
        delta = float(params.get("delta", 0.05))
        horizon = int(params["horizon"])
        if name == "grid_ucb_cal":
            # Two independent axes: the confidence width (always calibrated
            # here) and the discretization. grid_rule="legacy" keeps the old
            # arm count so the width change can be measured on its own.
            grid_rule = str(params.get("grid_rule", "calibrated"))
            if grid_rule not in {"legacy", "calibrated"}:
                raise ValueError(f"unknown grid_rule: {grid_rule}")
            beta_coefficient = params.get("confidence_coefficient_grid")
            algo = GridUCB(
                bounds=benchmark.bounds,
                rng=rng,
                grid_size=_rate_matched_grid_size(
                    benchmark, horizon, None if grid_rule == "legacy" else sigma
                ),
                sigma=sigma,
                delta=delta,
                beta_coefficient=(
                    None if beta_coefficient is None else float(beta_coefficient)
                ),
                random_initialization=bool(
                    params.get("random_initialization", False)
                ),
            )
            algo.grid_rule = grid_rule
            return algo
        nu, rho = _geocal_smoothness(benchmark)
        if name == "hoo_cal":
            return PyXABHOO(
                bounds=benchmark.bounds, rng=rng, horizon=horizon, nu=nu, rho=rho,
                partition=DeterministicBinaryPartition, sigma=sigma,
                beta_coefficient=params.get("confidence_coefficient_hoo"),
            )
        if params.get("confidence_coefficient_hoo") is not None:
            # Zooming, HCT, POO, PCT and StoSOO compare the confidence width
            # against nu rho^depth to decide when to split, so beta also
            # controls the partition. A matched-beta comparison would silently
            # change their discretization as well, which is a different
            # experiment from the one being run.
            raise ValueError(
                f"{name} does not support a matched beta coefficient: its "
                "confidence width also drives tree expansion")
        if name == "zooming_cal":
            return PyXABZooming(
                bounds=benchmark.bounds, rng=rng, nu=nu, rho=rho,
                random_initialization=bool(
                    params.get("random_initialization", False)
                ),
                partition=DeterministicBinaryPartition, sigma=sigma,
            )
        if name == "hct_cal":
            return PyXABHCT(
                bounds=benchmark.bounds, rng=rng, nu=nu, rho=rho, delta=delta,
                partition=DeterministicBinaryPartition, sigma=sigma,
            )
        if name == "poo_cal":
            return PyXABPOO(
                bounds=benchmark.bounds, rng=rng, horizon=horizon, numax=nu,
                rhomax=max(float(params.get("rhomax", 0.9)), rho),
                partition=DeterministicBinaryPartition, sigma=sigma, delta=delta,
            )
        if name == "pct_cal":
            return PyXABPCT(
            corrected_gpo=corrected_gpo,
                bounds=benchmark.bounds, rng=rng, horizon=horizon, numax=nu,
                rhomax=max(float(params.get("rhomax", 0.9)), rho),
                partition=DeterministicBinaryPartition, sigma=sigma, delta=delta,
            )
        k = params.get("k")
        return PyXABStoSOO(
            bounds=benchmark.bounds, rng=rng, horizon=horizon,
            k=None if k is None else int(k),
            h_max=int(params.get("h_max", 100)), delta=delta,
            partition=DeterministicBinaryPartition, sigma=sigma,
        )
    if name == "grid_ucb_rm":
        return GridUCB(
            bounds=benchmark.bounds,
            rng=rng,
            grid_size=_rate_matched_grid_size(benchmark, int(params["horizon"])),
            exploration=float(params.get("exploration", 2.0)),
            random_initialization=bool(params.get("random_initialization", False)),
        )
    raise ValueError(f"unknown algorithm: {name}")
