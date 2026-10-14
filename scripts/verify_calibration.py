"""Check that the 4.1 calibration reached the objects that actually run.

This is the machine-checkable form of the checklist in
``paper/manuscript_revision/calibration_spec_4_1.md`` section 7.

The miscalibration this revision fixes was invisible because the run manifest
recorded ``effective_algo_sigma`` -- a value the runner computed and passed
along, with nothing verifying that the algorithm used it. So this script does
not read intentions: it constructs each algorithm, runs it, and reads the
noise scale back off the live library objects.

Usage:
    lipucb/bin/python scripts/verify_calibration.py [--rounds 200]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402

from lipucb.experiment.registry import make_algorithm, make_benchmark  # noqa: E402
from lipucb.experiment.runner import SingleRunConfig, run_single  # noqa: E402

# Sub-Gaussian parameter per observation model (spec section 2).
SIGMA = {
    "gaussian": 0.10,
    "rademacher": 0.10,
    "uniform": 0.10,
    "bounded_zero_mean": 0.15,
    "bernoulli": 0.50,
}

CAL_ALGOS = [
    "grid_ucb_cal", "hoo_cal", "zooming_cal", "hct_cal",
    "poo_cal", "pct_cal", "sto_soo_cal",
]


def _fail(msg: str) -> str:
    return f"FAIL  {msg}"


def _ok(msg: str) -> str:
    return f"ok    {msg}"


def observed_noise_scale(algo, name: str) -> tuple[str, float | None]:
    """Read the noise scale off the object that computes the width."""
    inner = getattr(algo, "_algo", None)
    if name == "grid_ucb_cal":
        return "GridUCB.sigma", algo.sigma
    if name == "hoo_cal":
        root = inner.partition.get_root()
        return "HOO node SIGMA", getattr(type(root), "SIGMA", None)
    if name == "zooming_cal":
        return "Zooming.sigma", getattr(inner, "sigma", None)
    if name == "hct_cal":
        # c = sqrt(2) sigma
        return "HCT.c / sqrt(2)", inner.c / math.sqrt(2.0)
    if name in {"poo_cal", "pct_cal"}:
        instances = list(getattr(inner, "V_algo", None) or [])
        live = instances[0] if instances else getattr(inner, "curr_algo", None)
        if live is None:
            return "inner HCT (none built)", None
        return "inner HCT.c / sqrt(2)", live.c / math.sqrt(2.0)
    if name == "sto_soo_cal":
        root = inner.partition.get_root()
        return "StoSOO node SIGMA", getattr(type(root), "SIGMA", None)
    raise ValueError(name)


def drive(algo, rounds: int) -> None:
    rng = np.random.default_rng(0)
    for t in range(1, rounds + 1):
        algo.pull(t)
        algo.receive_reward(t, float(rng.uniform(0.0, 1.0)))


def check_live_objects(rounds: int) -> list[str]:
    lines = []
    for noise, sigma in SIGMA.items():
        for name in CAL_ALGOS:
            bm = make_benchmark("triangle_1d")
            algo = make_algorithm(
                name, bm, np.random.default_rng(0),
                params={"horizon": 2000, "sigma": sigma, "delta": 0.05},
            )
            drive(algo, rounds)
            where, got = observed_noise_scale(algo, name)
            tag = f"{noise:18s} {name:14s} {where:24s}"
            if got is None:
                lines.append(_fail(f"{tag} no value found"))
            elif abs(got - sigma) > 1e-9:
                lines.append(_fail(f"{tag} got {got:.6g}, expected {sigma:.6g}"))
            else:
                lines.append(_ok(f"{tag} {got:.6g}"))
    return lines


def check_uncalibrated_untouched(rounds: int) -> list[str]:
    """The *_geocal entries must keep their stock widths for comparison."""
    lines = []
    pairs = [
        ("hoo_geocal", "HOO node SIGMA", 1.0),
        ("zooming_geocal", "Zooming implicit", None),
        ("hct_geocal", "HCT.c", 0.1),
    ]
    for name, where, expected in pairs:
        bm = make_benchmark("triangle_1d")
        algo = make_algorithm(
            name, bm, np.random.default_rng(0),
            params={"horizon": 2000, "sigma": 0.1, "delta": 0.05},
        )
        inner = algo._algo
        if name == "hoo_geocal":
            got = getattr(type(inner.partition.get_root()), "SIGMA", 1.0)
        elif name == "hct_geocal":
            got = inner.c
        else:
            got = None
            lines.append(_ok(f"{name:16s} {where:24s} (stock, no sigma knob)"))
            continue
        if expected is not None and abs(got - expected) > 1e-9:
            lines.append(_fail(f"{name:16s} {where:24s} got {got}, expected {expected}"))
        else:
            lines.append(_ok(f"{name:16s} {where:24s} {got}"))
    return lines


def check_grid_rule() -> list[str]:
    lines = []
    expected = {
        ("triangle_1d", "legacy"): 22,
        ("triangle_1d", "calibrated"): 100,
        ("sine_1d", "calibrated"): 341,
        ("single_peak_2d", "calibrated"): 32,
    }
    for (bench, rule), want in expected.items():
        bm = make_benchmark(bench)
        algo = make_algorithm(
            "grid_ucb_cal", bm, np.random.default_rng(0),
            params={"horizon": 10_000, "sigma": 0.1, "delta": 0.05, "grid_rule": rule},
        )
        tag = f"{bench:16s} grid_rule={rule:11s}"
        if algo.grid_size != want:
            lines.append(_fail(f"{tag} grid_size={algo.grid_size}, expected {want}"))
        else:
            lines.append(_ok(f"{tag} grid_size={algo.grid_size}"))
    return lines


def check_manifests() -> list[str]:
    """Every calibrated run must record its noise scale in the manifest."""
    lines = []
    with tempfile.TemporaryDirectory() as tmp:
        for name in CAL_ALGOS:
            run_single(
                SingleRunConfig(
                    algorithm=name, benchmark="triangle_1d", noise="gaussian",
                    horizon=60, seed=0, noise_sigma=0.1, output_dir=tmp,
                )
            )
        for path in sorted(Path(tmp).glob("*.manifest.json")):
            m = json.loads(path.read_text())
            resolved = m["algorithm"]["resolved"]
            pyxab = resolved.get("pyxab", {})
            recorded = {
                k: v for k, v in resolved.items()
                if k in {"sigma", "c", "grid_rule", "nu_geometric"}
            }
            if "base_instance" in pyxab:
                recorded["inner_c"] = pyxab["base_instance"].get("c")
            if "base_algo" in pyxab:
                recorded["base_algo_c"] = pyxab["base_algo"].get("c")
            if not recorded:
                lines.append(_fail(f"{path.name}: no calibration fields recorded"))
            else:
                lines.append(_ok(f"{resolved.get('class', path.stem)[:24]:24s} {recorded}"))
    return lines


def check_zero_sigma_rejected() -> list[str]:
    lines = []
    for name in CAL_ALGOS:
        bm = make_benchmark("triangle_1d")
        try:
            make_algorithm(
                name, bm, np.random.default_rng(0),
                params={"horizon": 100, "sigma": 0.0, "delta": 0.05},
            )
        except ValueError:
            lines.append(_ok(f"{name:14s} rejects sigma=0"))
        else:
            lines.append(_fail(f"{name:14s} accepted sigma=0"))
    return lines


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=200)
    args = parser.parse_args()

    sections = [
        ("1. noise scale reaches the live object", check_live_objects(args.rounds)),
        ("2. uncalibrated variants untouched", check_uncalibrated_untouched(args.rounds)),
        ("3. GridUCB discretization axis", check_grid_rule()),
        ("4. manifest provenance", check_manifests()),
        ("5. noiseless runs are out of scope", check_zero_sigma_rejected()),
    ]
    failures = 0
    for title, lines in sections:
        print(f"\n--- {title} ---")
        for line in lines:
            print(line)
            failures += line.startswith("FAIL")
    print(f"\n{'FAILED' if failures else 'ALL CHECKS PASSED'}: {failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
