from __future__ import annotations

import csv
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np

from lipucb.experiment.metrics import (
    best_found_value,
    cumulative_regret,
    instantaneous_regret,
    simple_regret,
)
from lipucb.experiment.registry import make_algorithm, make_benchmark, make_noise


@dataclass(frozen=True)
class SingleRunConfig:
    algorithm: str
    benchmark: str
    noise: str
    horizon: int
    seed: int
    noise_sigma: float = 0.1
    grid_size: int = 101
    exploration: float = 2.0
    nu: float = 1.0
    rho: float | None = None
    lipschitz_constant: float | None = None
    delta: float = 0.05
    max_depth: int | None = None
    split_threshold: float = 1.0
    min_samples_split: int = 2
    lazy_tolerance: float = 1.0e-10
    split_margin: float = 1.0
    random_initialization: bool = False
    h_max: int = 100
    k: int | None = None
    hct_c: float = 0.1
    numax: float = 1.0
    rhomax: float = 0.9
    # sigma passed to the ALGORITHM; None means "use noise_sigma" (legacy
    # behavior). 0.0 is a valid explicit override and must NOT fall back.
    algo_sigma: float | None = None
    # "deterministic" selects DeterministicBinaryPartition for PyXAB
    # baselines; None keeps each library default (legacy behavior).
    partition: str | None = None
    # Seed the global numpy RNG (consumed by PyXAB internals) from `seed` so
    # runs are reproducible. Recorded in the manifest.
    seed_global_rng: bool = True
    # Repeat count for the GG-style repeated-sampling PS-UCB baseline; None
    # uses the balancing formula documented in gg_ps_ucb.py.
    gg_repeats: int | None = None
    # GridUCB discretization rule: "calibrated" uses K=(L sqrt(T)/sigma)^...,
    # "legacy" keeps the sigma-free rule so the confidence-width change can be
    # measured on its own. Only read by grid_ucb_cal.
    grid_rule: str = "calibrated"
    # --- Major Issue 4.2 ablations -------------------------------------
    # Retained scale of the single-scale ablation (variant B). Mandatory for
    # lip_ucb_single_scale and meaningless elsewhere.
    # Algorithm 2's selection rule is x_{t+1} in argmax fbar_t, i.e. ANY
    # maximiser. "first" (numpy's argmax) takes the leftmost, which on the
    # early plateau at the ceiling degenerates into a left-to-right sweep;
    # "random" picks uniformly among the maximisers and is equally admissible.
    # This is not a cosmetic choice -- see ablation_spec_4_2.md section 7.2bis.
    tie_break: str = "first"
    scale: int | None = None
    # Run a fixed scale even when Algorithm 2's depth M would not reach it at
    # this horizon. The horizon scan of variant B needs this: m must stay
    # fixed while T varies, and M grows with T.
    allow_scale_beyond_M: bool = False
    # Pin the argmax grid instead of deriving it from the horizon. The
    # horizon scan of variant B MUST pin it: FaithfulLiPUCB derives M from
    # the horizon and the default grid from M, so a bare scan would vary the
    # grid resolution together with the horizon and confound the two.
    grid_points_per_axis: int | None = None
    # None defers to the algorithm's own default (True, except for the coarse
    # conditions of variant E which break Corollary 13's hypothesis by
    # design).
    require_grid_condition: bool | None = None
    # Diagnostic F. Off by default: recording it copies the envelope once per
    # round, which would contaminate the runtime column.
    diagnostics: bool = False
    # Brute-force reference envelope for variant A; verification only.
    naive_envelope: bool = False
    # Variant C's local index: "cone_truncated" keeps the reference bound and
    # truncates it at the cell boundary; "flat" removes the x-dependence and
    # charges the Lipschitz step at r_m. Both are valid; see
    # NoPropagationLiPUCB for why the constant is 2 L r_m and not L r_m.
    local_index: str = "cone_truncated"
    # Which confidence allocation lip_ucb_tight_confidence uses: "paper",
    # "local_count", "per_scale" or "both". See TightConfidenceLiPUCB.
    confidence_rule: str | None = None
    # Multiplier on log(t+1) when confidence_rule="tuned". The practical form
    # used for GP-UCB: Srinivas et al. (2010) scale their theoretical beta_t
    # down by a factor 5, chosen by cross-validation.
    confidence_coefficient: float = 1.0
    # Same, for grid_ucb_cal, so both methods can be swept over one
    # parameterization. None keeps that method's theoretical width.
    confidence_coefficient_grid: float | None = None
    # Same multiplier for the calibrated HOO baseline, so that LiP-UCB,
    # GridUCB and HOO can be compared at a MATCHED exploration level instead
    # of at whichever constant each analysis produced.
    confidence_coefficient_hoo: float | None = None
    # Issue 4.3: zeta in the approximate-oracle statement. With
    # lip_ucb_exact_max, accept any x with fbar_t(x) >= max - zeta,
    # sampled by measure over that set.
    tolerance: float = 0.0
    validate_exact_max: bool = False
    # Shift the argmax grid so this coordinate is a candidate, removing
    # the permanent deficit f(x*) - max_G f while keeping the spacing.
    grid_anchor: float | None = None
    # Issue 4.2 diagnostic: maintain, alongside the real envelope, the
    # counterfactual one that never leaves a cell, and report their gap.
    propagation_gap: bool = False
    # beta_t = C log(t+1) for any member of the LiP-UCB family.
    beta_coefficient: float | None = None
    # gg_ps_plugin: "algorithm1" follows the printed algorithm; "remark4"
    # applies its optional candidate elimination, which is the reading that
    # favours the baseline. Both are reported. Verified against
    # arXiv:2108.10859 steps 4/6/7/8 and Remark 4.
    ps_rule: str = "algorithm1"
    output_dir: str | None = "results/raw"


def _output_path(config: SingleRunConfig) -> Path | None:
    if config.output_dir is None:
        return None
    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    # Runs with a non-default algorithm sigma or partition get distinct
    # filenames so they can never silently overwrite legacy CSVs/manifests
    # that share the same (algorithm, benchmark, noise, horizon, seed).
    tags = ""
    if config.algo_sigma is not None:
        tags += f"_asig{str(config.algo_sigma).replace('.', 'p')}"
    if config.partition is not None:
        tags += f"_{config.partition[:4]}part"
    # 4.2 ablation axes. Without these the ten scales of variant B, and a
    # pinned grid versus a horizon-derived one, would share a filename.
    if config.scale is not None:
        tags += f"_m{config.scale}"
    if config.grid_points_per_axis is not None:
        tags += f"_q{config.grid_points_per_axis}"
    if config.ps_rule != "algorithm1":
        tags += f"_ps{config.ps_rule}"
    if config.tie_break != "first":
        tags += f"_tb{config.tie_break}"
    if config.local_index != "cone_truncated":
        tags += f"_li{config.local_index}"
    if config.confidence_rule is not None:
        tags += f"_cr{config.confidence_rule}"
    if config.confidence_coefficient != 1.0:
        tags += f"_C{str(config.confidence_coefficient).replace('.', 'p')}"
    if config.confidence_coefficient_grid is not None:
        tags += f"_Cg{str(config.confidence_coefficient_grid).replace('.', 'p')}"
    if config.confidence_coefficient_hoo is not None:
        tags += f"_Ch{str(config.confidence_coefficient_hoo).replace('.', 'p')}"
    if config.beta_coefficient is not None:
        tags += f"_Cb{str(config.beta_coefficient).replace('.', 'p')}"
    if config.grid_anchor is not None:
        tags += f"_a{str(config.grid_anchor).replace('.', 'p')}"
    if config.tolerance:
        tags += f"_z{str(config.tolerance).replace('.', 'p').replace('-', 'm')}"
    filename = (
        f"{config.algorithm}_{config.benchmark}_{config.noise}{tags}_"
        f"T{config.horizon}_seed{config.seed}.csv"
    )
    return output_dir / filename


def _write_history_csv(path: Path, history: list[dict[str, Any]]) -> None:
    fieldnames = [
        "t",
        "x",
        "reward",
        "true_reward",
        "cumulative_regret",
        "simple_regret",
        "best_value",
        "runtime_sec",
    ]
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in history:
            writer.writerow(
                {
                    "t": row["t"],
                    "x": json.dumps(row["x"]),
                    "reward": row["reward"],
                    "true_reward": row["true_reward"],
                    "cumulative_regret": row["cumulative_regret"],
                    "simple_regret": row["simple_regret"],
                    "best_value": row["best_value"],
                    "runtime_sec": row["runtime_sec"],
                }
            )


_ALGO_METADATA_ATTRS = (
    "implementation_version",
    "confidence_noise_proxy",
    "calibrated",
    "lipschitz_constant",
    "sigma",
    "delta",
    "max_depth",
    "split_threshold",
    "min_samples_split",
    "split_margin",
    "grid_size",
    "exploration",
    "horizon",
    "eps_star",
    "M",
    "S_M",
    "grid_points_per_axis",
    "grid_spacing",
    "covering_radius",
    "grid_condition_satisfied",
    "repeats",
    # 4.1 calibration provenance: the noise scale each baseline ACTUALLY uses,
    # plus the two GridUCB axes. Recording the value the runner *intended* to
    # pass is what let the miscalibration go unnoticed, so these are read back
    # off the constructed algorithm object.
    "c",
    "grid_rule",
    "tie_break",
    "nu_geometric",
    # 4.2 ablations: which single factor was removed, and the parameters that
    # define it. Read off the constructed object, never off the config.
    "ablation",
    "scale",
    "single_scale_cells",
    "log_const",
    "naive_envelope",
    "diagnostics",
    "require_grid_condition",
    "scale_beyond_M",
    "local_index",
    "confidence_rule",
    "confidence_coefficient",
    "beta_coefficient",
    "tolerance",
    "grid_anchor",
    "ps_rule",
)


_PYXAB_METADATA_ATTRS = ("nu", "rho", "c", "delta", "numax", "rhomax", "n")


def _algorithm_metadata(algorithm: Any) -> dict[str, Any]:
    """Whitelisted, JSON-safe snapshot of the resolved algorithm parameters."""

    def _collect(obj: Any, attrs: tuple[str, ...]) -> dict[str, Any]:
        found: dict[str, Any] = {}
        for attr in attrs:
            if hasattr(obj, attr):
                value = getattr(obj, attr)
                if isinstance(value, (bool, int, float, str)) or value is None:
                    found[attr] = value
                elif isinstance(value, (np.integer, np.floating)):
                    found[attr] = value.item()
        return found

    meta = _collect(algorithm, _ALGO_METADATA_ATTRS)
    # PyXAB wrappers hold the library object in _algo; record the parameters
    # the LIBRARY actually uses (nu/rho/c/delta/...) plus the partition class
    # so geocal variants have faithful provenance.
    inner = getattr(algorithm, "_algo", None)
    if inner is not None:
        pyxab = _collect(inner, _PYXAB_METADATA_ATTRS)
        partition = getattr(inner, "partition", None)
        if partition is not None:
            pyxab["partition"] = type(partition).__name__
        pyxab["algo_class"] = type(inner).__name__
        # POO/PCT/GPO construct their base learner themselves and never
        # forward c/delta, so the wrapper's own values say nothing about what
        # runs. Read the calibration off the class that was actually handed to
        # `algo=`, and off a live instance once one exists.
        base = getattr(inner, "algo", None)
        if base is not None:
            base_meta: dict[str, Any] = {"class": getattr(base, "__qualname__", None)}
            for attr, key in (("CALIBRATED_C", "c"), ("CALIBRATED_DELTA", "delta")):
                if hasattr(base, attr):
                    base_meta[key] = getattr(base, attr)
            pyxab["base_algo"] = base_meta
        # POO keeps its learners in V_algo; GPO (used by PCT) keeps the live
        # one in curr_algo.
        instances = getattr(inner, "V_algo", None) or None
        live = instances[0] if instances else getattr(inner, "curr_algo", None)
        if live is not None:
            pyxab["base_instance"] = _collect(live, _PYXAB_METADATA_ATTRS)
        if pyxab:
            meta["pyxab"] = pyxab
    return meta


def _environment_metadata() -> dict[str, Any]:
    env: dict[str, Any] = {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
    }
    try:
        from importlib.metadata import version

        env["pyxab"] = version("PyXAB")
    except Exception:
        env["pyxab"] = None
    env.update(_git_provenance())
    return env


# Source subtrees whose state determines whether a run is reproducible from the
# recorded commit. Everything else (results, figures, papers) may differ freely.
_SOURCE_PATHS = ("src", "scripts", "tests")


def _git_provenance() -> dict[str, Any]:
    """Commit id plus an honest dirty flag for the source tree.

    Recording a bare ``git rev-parse HEAD`` is misleading: it names a commit
    that need not contain the code being executed. In particular ``git
    describe --dirty`` does NOT notice untracked files, which is exactly how a
    brand-new algorithm module can run while the manifest claims a commit that
    lacks it. We therefore inspect ``git status --porcelain`` over the source
    subtrees and report modified/untracked paths explicitly, so a manifest can
    never imply reproducibility it does not have.
    """
    repo = Path(__file__).resolve().parents[3]

    def git(*args: str, strip: bool = True) -> str:
        out = subprocess.run(
            ["git", *args],
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        ).stdout
        # `--porcelain` encodes the status in the first two columns, so an
        # unstaged modification starts with a space; stripping would shift the
        # first line's path by one character.
        return out.strip() if strip else out

    prov: dict[str, Any] = {
        "git_commit": None,
        "git_describe": None,
        "git_source_dirty": None,
        "git_dirty_paths": None,
    }
    try:
        prov["git_commit"] = git("rev-parse", "HEAD")
    except Exception:
        return prov
    try:
        prov["git_describe"] = git("describe", "--always", "--dirty")
    except Exception:
        pass
    try:
        status = git("status", "--porcelain", "--", *_SOURCE_PATHS, strip=False)
        paths = [line[3:] for line in status.splitlines() if line.strip()]
        prov["git_source_dirty"] = bool(paths)
        prov["git_dirty_paths"] = sorted(paths)[:50]
    except Exception:
        pass
    return prov


def _write_manifest(
    output_path: Path,
    config_dict: dict[str, Any],
    benchmark_dict: dict[str, Any],
    algorithm: Any,
    global_numpy_seed: int | None,
) -> Path:
    manifest_path = output_path.with_suffix(".manifest.json")
    manifest = {
        "config": config_dict,
        "benchmark": benchmark_dict,
        "algorithm": {
            "name": getattr(algorithm, "name", type(algorithm).__name__),
            "class": type(algorithm).__name__,
            "resolved": _algorithm_metadata(algorithm),
        },
        "global_numpy_seed": global_numpy_seed,
        "environment": _environment_metadata(),
    }
    with manifest_path.open("w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    return manifest_path


def run_single(
    config: SingleRunConfig,
    before_update: Callable[[int, np.ndarray, Any], None] | None = None,
    after_update: Callable[[int, np.ndarray, float, Any], None] | None = None,
) -> dict[str, Any]:
    """Run one configuration.

    ``before_update(t, x, algorithm)`` is called after the algorithm chooses
    ``x`` at round ``t`` and before it sees the reward, i.e. while its state
    is still the one the choice was made from; ``after_update(t, x, reward,
    algorithm)`` is called once the reward has been absorbed.  Both exist so
    diagnostics can be measured on exactly the path a reported run took,
    instead of in a separate loop whose seeding can drift from this one.
    Neither may draw from the algorithm's generator.
    """
    if config.horizon <= 0:
        raise ValueError("horizon must be positive")

    algorithm_seed, noise_seed = np.random.SeedSequence(config.seed).spawn(2)
    algorithm_rng = np.random.default_rng(algorithm_seed)
    noise_rng = np.random.default_rng(noise_seed)

    # PyXAB internals (e.g., BinaryPartition's random split axis) draw from
    # the GLOBAL legacy numpy RNG, which the per-run generators above do not
    # control. Seed it deterministically from config.seed so runs are
    # reproducible; the seed is recorded in the manifest.
    global_numpy_seed: int | None = None
    if config.seed_global_rng:
        global_numpy_seed = int(
            np.random.SeedSequence(config.seed).generate_state(1, dtype=np.uint32)[0]
        )
        np.random.seed(global_numpy_seed)

    effective_algo_sigma = (
        config.noise_sigma if config.algo_sigma is None else config.algo_sigma
    )
    benchmark = make_benchmark(config.benchmark)
    noise = make_noise(config.noise, sigma=config.noise_sigma)
    algorithm = make_algorithm(
        config.algorithm,
        benchmark,
        algorithm_rng,
        params={
            "exploration": config.exploration,
            "grid_size": config.grid_size,
            "horizon": config.horizon,
            "lipschitz_constant": config.lipschitz_constant,
            "noise_sigma": config.noise_sigma,
            "sigma": effective_algo_sigma,
            "algo_sigma": config.algo_sigma,
            "partition": config.partition,
            "gg_repeats": config.gg_repeats,
            "grid_rule": config.grid_rule,
            "tie_break": config.tie_break,
            "scale": config.scale,
            "allow_scale_beyond_M": config.allow_scale_beyond_M,
            "grid_points_per_axis": config.grid_points_per_axis,
            "require_grid_condition": config.require_grid_condition,
            "diagnostics": config.diagnostics,
            "naive_envelope": config.naive_envelope,
            "local_index": config.local_index,
            "confidence_rule": config.confidence_rule,
            "confidence_coefficient": config.confidence_coefficient,
            "confidence_coefficient_grid": config.confidence_coefficient_grid,
            "confidence_coefficient_hoo": config.confidence_coefficient_hoo,
            "tolerance": config.tolerance,
            "grid_anchor": config.grid_anchor,
            "propagation_gap": config.propagation_gap,
            "beta_coefficient": config.beta_coefficient,
            "validate_exact_max": config.validate_exact_max,
            "ps_rule": config.ps_rule,
            "nu": config.nu,
            "rho": config.rho
            if config.rho is not None
            else (0.9 if config.algorithm == "zooming" else 0.5),
            "delta": config.delta,
            "max_depth": config.max_depth,
            "split_threshold": config.split_threshold,
            "min_samples_split": config.min_samples_split,
            "lazy_tolerance": config.lazy_tolerance,
            "split_margin": config.split_margin,
            "random_initialization": config.random_initialization,
            "h_max": config.h_max,
            "k": config.k,
            "hct_c": config.hct_c,
            "numax": config.numax,
            "rhomax": config.rhomax,
        },
    )

    points: list[list[float]] = []
    true_values: list[float] = []
    observed_rewards: list[float] = []
    regrets: list[float] = []
    runtime_sec: list[float] = []

    start = time.perf_counter()
    for t in range(1, config.horizon + 1):
        x = algorithm.pull(t)
        if before_update is not None:
            before_update(t, x, algorithm)
        true_value = benchmark.evaluate(x)
        observed_reward = noise.observe(true_value, noise_rng)
        algorithm.receive_reward(t, observed_reward)
        if after_update is not None:
            after_update(t, x, float(observed_reward), algorithm)

        points.append(x.tolist())
        true_values.append(true_value)
        observed_rewards.append(float(observed_reward))
        regrets.append(instantaneous_regret(benchmark.optimum_value, true_value))
        runtime_sec.append(time.perf_counter() - start)

    cumulative = cumulative_regret(regrets)
    simple = simple_regret(benchmark.optimum_value, true_values)
    best_values = best_found_value(true_values)
    best_index = int(np.argmax(np.asarray(true_values, dtype=float)))
    history_rows = [
        {
            "t": t,
            "x": points[t - 1],
            "reward": observed_rewards[t - 1],
            "true_reward": true_values[t - 1],
            "cumulative_regret": float(cumulative[t - 1]),
            "simple_regret": float(simple[t - 1]),
            "best_value": float(best_values[t - 1]),
            "runtime_sec": runtime_sec[t - 1],
        }
        for t in range(1, config.horizon + 1)
    ]
    output_path = _output_path(config)
    if output_path is not None:
        _write_history_csv(output_path, history_rows)

    result = {
        "config": {
            "algorithm": config.algorithm,
            "benchmark": config.benchmark,
            "noise": config.noise,
            "horizon": config.horizon,
            "seed": config.seed,
            "noise_sigma": config.noise_sigma,
            "grid_size": config.grid_size,
            "exploration": config.exploration,
            "nu": config.nu,
            "rho": config.rho,
            "lipschitz_constant": config.lipschitz_constant,
            "delta": config.delta,
            "max_depth": config.max_depth,
            "split_threshold": config.split_threshold,
            "min_samples_split": config.min_samples_split,
            "lazy_tolerance": config.lazy_tolerance,
            "split_margin": config.split_margin,
            "random_initialization": config.random_initialization,
            "h_max": config.h_max,
            "k": config.k,
            "hct_c": config.hct_c,
            "numax": config.numax,
            "rhomax": config.rhomax,
            "algo_sigma": config.algo_sigma,
            "effective_algo_sigma": effective_algo_sigma,
            "partition": config.partition,
            "seed_global_rng": config.seed_global_rng,
            "gg_repeats": config.gg_repeats,
            "grid_rule": config.grid_rule,
            "tie_break": config.tie_break,
            "scale": config.scale,
            "allow_scale_beyond_M": config.allow_scale_beyond_M,
            "grid_points_per_axis": config.grid_points_per_axis,
            "require_grid_condition": config.require_grid_condition,
            "diagnostics": config.diagnostics,
            "naive_envelope": config.naive_envelope,
            "local_index": config.local_index,
            "confidence_rule": config.confidence_rule,
            "confidence_coefficient": config.confidence_coefficient,
            "confidence_coefficient_grid": config.confidence_coefficient_grid,
            "confidence_coefficient_hoo": config.confidence_coefficient_hoo,
            "tolerance": config.tolerance,
            "grid_anchor": config.grid_anchor,
            "propagation_gap": config.propagation_gap,
            "beta_coefficient": config.beta_coefficient,
            "validate_exact_max": config.validate_exact_max,
            "ps_rule": config.ps_rule,
            "output_dir": config.output_dir,
        },
        "benchmark": {
            "name": benchmark.name,
            "dimension": benchmark.dimension,
            "bounds": benchmark.bounds,
            "lipschitz_constant": benchmark.lipschitz_constant,
            "optimum": benchmark.optimum.tolist(),
            "optimum_value": benchmark.optimum_value,
        },
        "summary": {
            "best_x": points[best_index],
            "best_true_value": true_values[best_index],
            "final_simple_regret": float(simple[-1]),
            "final_cumulative_regret": float(cumulative[-1]),
            "output_path": str(output_path) if output_path is not None else None,
            # Present only when the diagnostic was requested; the measurement
            # belongs with the run that produced it, not in a side channel.
            "propagation_report": (
                algorithm.propagation_report()
                if hasattr(algorithm, "propagation_report")
                and getattr(algorithm, "propagation_gap", False) else None),
        },
        "history": {
            "x": points,
            "reward": observed_rewards,
            "true_reward": true_values,
            "instantaneous_regret": regrets,
            "cumulative_regret": cumulative.tolist(),
            "simple_regret": simple.tolist(),
            "best_value": best_values.tolist(),
            "runtime_sec": runtime_sec,
        },
    }

    # The resolved parameters are read off the constructed object, never off
    # the config, and are returned even when nothing is written to disk so a
    # caller that persists runs in its own format cannot lose them.
    result["algorithm"] = {
        "name": getattr(algorithm, "name", type(algorithm).__name__),
        "class": type(algorithm).__name__,
        "resolved": _algorithm_metadata(algorithm),
    }
    result["global_numpy_seed"] = global_numpy_seed

    if output_path is not None:
        manifest_path = _write_manifest(
            output_path,
            result["config"],
            result["benchmark"],
            algorithm,
            global_numpy_seed,
        )
        result["summary"]["manifest_path"] = str(manifest_path)

    return result
