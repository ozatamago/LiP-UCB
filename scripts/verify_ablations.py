"""Check that each 4.2 ablation removes exactly one ingredient -- and nothing else.

The machine-checkable form of the checklist in
``paper/manuscript_revision/ablation_spec_4_2.md`` section 10.

Same discipline as ``verify_calibration.py``: the script does not read the
parameters the runner *intended* to pass. It constructs every variant, runs
it, and reads the numbers back off the live objects and off the manifests that
a real run writes. The 4.1 miscalibration went unnoticed precisely because a
manifest recorded an intention that nothing verified.

Usage:
    lipucb/bin/python scripts/verify_ablations.py [--rounds 200]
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

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB  # noqa: E402
from lipucb.experiment.registry import (  # noqa: E402
    GRID_SENSITIVITY_MULTIPLIERS,
    make_algorithm,
    make_benchmark,
)
from lipucb.experiment.runner import SingleRunConfig, run_single  # noqa: E402

BENCH = "triangle_1d"
HORIZON = 10_000
SIGMA = 0.10
DELTA = 0.05


def _fail(msg: str) -> str:
    return f"FAIL  {msg}"


def _ok(msg: str) -> str:
    return f"ok    {msg}"


def _build(name: str, horizon: int = HORIZON, **params):
    bench = make_benchmark(BENCH)
    return make_algorithm(
        name,
        bench,
        np.random.default_rng(0),
        params={"horizon": horizon, "sigma": SIGMA, "delta": DELTA, **params},
    )


def _drive(algo, rounds: int, seed: int = 11):
    bench = make_benchmark(BENCH)
    rng = np.random.default_rng(seed)
    for t in range(1, rounds + 1):
        x = algo.pull(t)
        algo.receive_reward(
            t, bench.evaluate(x) + SIGMA * rng.standard_normal()
        )
    return algo


# ----------------------------------------------------------------------
# 1. One factor at a time
# ----------------------------------------------------------------------
SHARED = (
    "M", "S_M", "eps_star", "sigma", "delta", "lipschitz_constant",
    "tie_break", "grid_points_per_axis", "grid_spacing", "covering_radius",
)


def check_one_factor() -> list[str]:
    """Every variant must agree with the reference on everything but its factor."""
    out = []
    reference = _build("lip_ucb_faithful")
    variants = {
        "lip_ucb_no_recursive": ({}, set()),
        "lip_ucb_no_propagation": ({}, set()),
        "lip_ucb_single_scale": ({"scale": 4}, {"log_const"}),
    }
    for name, (extra, allowed) in variants.items():
        algo = _build(name, **extra)
        bad = [a for a in SHARED if getattr(algo, a) != getattr(reference, a)]
        bad += [] if algo.k == reference.k else ["k"]
        bad += [] if algo.radii == reference.radii else ["radii"]
        if not np.array_equal(algo._grid, reference._grid):
            bad.append("grid")
        if algo.log_const != reference.log_const and "log_const" not in allowed:
            bad.append("log_const")
        expected_change = allowed - {
            a for a in allowed if getattr(algo, a, None) == getattr(reference, a, None)
        }
        out.append(
            _ok(f"{name}: shares every parameter but {sorted(allowed) or 'none'}")
            if not bad
            else _fail(f"{name}: unexpectedly differs in {bad}")
        )
        if allowed and expected_change != allowed:
            out.append(
                _fail(f"{name}: {sorted(allowed - expected_change)} did NOT change")
            )
        if algo.ablation is None:
            out.append(_fail(f"{name}: no ablation tag on the object"))
    return out


# ----------------------------------------------------------------------
# 2. Variant A: exact fast envelope, 1-D only
# ----------------------------------------------------------------------
def check_no_recursive(rounds: int) -> list[str]:
    out = []
    fast = _build("lip_ucb_no_recursive", horizon=max(rounds, 2))
    slow = _build(
        "lip_ucb_no_recursive", horizon=max(rounds, 2), naive_envelope=True
    )
    bench = make_benchmark(BENCH)
    rf, rs = np.random.default_rng(11), np.random.default_rng(11)
    worst = 0.0
    same_path = True
    for t in range(1, rounds + 1):
        xf, xs = fast.pull(t), slow.pull(t)
        same_path &= bool(np.array_equal(xf, xs))
        a = bench.evaluate(xf) + SIGMA * rf.standard_normal()
        b = bench.evaluate(xs) + SIGMA * rs.standard_normal()
        fast.receive_reward(t, a)
        slow.receive_reward(t, b)
        worst = max(worst, float(np.abs(fast._envelope - slow._envelope).max()))
    out.append(
        _ok(f"A: fast envelope matches brute force over {rounds} rounds "
            f"(max |diff| = {worst:.3e})")
        if worst < 1e-12 and same_path
        else _fail(f"A: fast/naive disagree (max |diff| = {worst:.3e}, "
                   f"same trajectory = {same_path})")
    )

    # The defining property: without the running min the envelope may rise.
    variant = _drive(_build("lip_ucb_no_recursive"), 0)
    rose = False
    bench = make_benchmark(BENCH)
    rng = np.random.default_rng(5)
    for t in range(1, 121):
        x = variant.pull(t)
        before = variant._envelope.copy()
        variant.receive_reward(t, bench.evaluate(x) + SIGMA * rng.standard_normal())
        rose |= bool((variant._envelope > before + 1e-12).any())
    out.append(
        _ok("A: gbar_t alone loosens somewhere (the running min is really gone)")
        if rose
        else _fail("A: envelope never rose; the running min may still be in effect")
    )

    bench2d = make_benchmark("single_peak_2d")
    try:
        make_algorithm(
            "lip_ucb_no_recursive", bench2d, np.random.default_rng(0),
            params={"horizon": 1000, "sigma": SIGMA, "delta": DELTA},
        )
        out.append(_fail("A: a 2-D benchmark was accepted"))
    except ValueError as exc:
        out.append(
            _ok("A: 2-D rejected explicitly")
            if "one-dimensional" in str(exc)
            else _fail(f"A: 2-D rejected for the wrong reason: {exc}")
        )
    return out


# ----------------------------------------------------------------------
# 3. Variant B: union bound over k_m^d, mandatory scale, pinned grid
# ----------------------------------------------------------------------
def check_single_scale() -> list[str]:
    out = []
    reference = _build("lip_ucb_faithful")
    for scale in (0, reference.M // 2, reference.M):
        algo = _build("lip_ucb_single_scale", scale=scale)
        expected = math.log(math.pi**2 * algo.k[scale] / (3.0 * DELTA))
        ok = abs(algo.log_const - expected) < 1e-12
        out.append(
            _ok(f"B m={scale}: log_const from k_m^d = {algo.k[scale]} "
                f"({algo.log_const:.4f} < S_M's {reference.log_const:.4f})")
            if ok and algo.log_const < reference.log_const
            else _fail(f"B m={scale}: log_const {algo.log_const} != {expected}")
        )
        used = {m for m in range(algo.M + 1)
                if algo._cells_containing(np.asarray([0.37])) and m == scale}
        cells = algo._cells_containing(np.asarray([0.37]))
        out.append(
            _ok(f"B m={scale}: only scale {scale} is active ({len(cells)} cell(s))")
            if cells and all(m == scale for m, _, _ in cells)
            else _fail(f"B m={scale}: active scales {sorted({m for m,_,_ in cells})}")
        )

    try:
        _build("lip_ucb_single_scale")
        out.append(_fail("B: a missing scale was silently defaulted"))
    except ValueError as exc:
        out.append(
            _ok("B: a missing scale is an error, not a default")
            if "explicit `scale`" in str(exc)
            else _fail(f"B: wrong error for a missing scale: {exc}")
        )

    # Confound removal: k_m is horizon-independent; the grid must be pinned.
    families = [FaithfulLiPUCB.scale_family(1, 1.0, SIGMA, T)
                for T in (1_000, 3_000, 10_000, 30_000)]
    shortest = min(f["M"] for f in families)
    k_stable = all(
        f["k"][: shortest + 1] == families[0]["k"][: shortest + 1] for f in families
    )
    out.append(
        _ok(f"B: k_m is horizon-independent; M moves "
            f"{[f['M'] for f in families]}")
        if k_stable and len({f["M"] for f in families}) > 1
        else _fail("B: k_m changed with the horizon, or M did not")
    )
    pinned = [
        _build("lip_ucb_single_scale", horizon=T, scale=2,
               grid_points_per_axis=4097, require_grid_condition=False
               ).grid_points_per_axis
        for T in (1_000, 3_000, 10_000, 30_000)
    ]
    unpinned = [
        _build("lip_ucb_single_scale", horizon=T, scale=2).grid_points_per_axis
        for T in (1_000, 3_000, 10_000, 30_000)
    ]
    out.append(
        _ok(f"B: a pinned grid is horizon-invariant ({pinned[0]}); "
            f"unpinned it would vary {unpinned}")
        if len(set(pinned)) == 1 and len(set(unpinned)) > 1
        else _fail(f"B: grid pinning ineffective (pinned={pinned})")
    )
    return out


# ----------------------------------------------------------------------
# 4. Variant C and diagnostic F: the cone, and the cross-check
# ----------------------------------------------------------------------
def check_no_propagation(rounds: int) -> list[str]:
    out = []
    algo = _build("lip_ucb_no_propagation", diagnostics=True)
    _drive(algo, rounds)
    log = algo.propagation_log

    outside = sum(log["outside_count"])
    out.append(
        _ok("C/F cross-check: no bound came down outside a visited cell "
            "(0 events) -- the cone is really gone")
        if outside == 0
        else _fail(f"C/F cross-check: {outside} decreases outside a visited "
                   "cell; the ablation or the diagnostic is wrong")
    )
    counts = np.asarray(log["counts"])
    out.append(
        _ok(f"C: the diagnostic is not vacuous ({int(counts.sum())} decreases "
            "recorded inside cells)")
        if counts.sum() > 0
        else _fail("C: no decreases at all were recorded")
    )

    # Points covered by no visited cell keep fbar_0 = 1.
    fresh = _build("lip_ucb_no_propagation")
    fresh.pull(1)
    fresh.receive_reward(1, 0.7)
    far = np.abs(fresh._grid[:, 0] - 0.5) > 2.0 * max(fresh.radii) + 1e-12
    out.append(
        _ok("C: grid points covered by no cell stay at the ceiling 1")
        if far.any() and np.allclose(fresh._envelope[far], 1.0)
        else _fail("C: uncovered grid points moved off the ceiling")
    )

    # Band edges must be read off the cell radii, not hard-coded.
    ref = _build("lip_ucb_faithful", diagnostics=True)
    expected = [2.0 * ref.radii[m] for m in range(ref.M, -1, -1)]
    labels = ["self"] + [f"cell_{m}" for m in range(ref.M, 0, -1)] + ["beyond"]
    out.append(
        _ok(f"F: {len(labels)} bands with edges at 2 r_m, taken from self.radii")
        if ref.propagation_log["band_edges"] == expected
        and ref.propagation_log["bands"] == labels
        else _fail("F: band edges do not match 2 r_m")
    )

    # Diagnostics must not perturb what they measure.
    plain = _build("lip_ucb_faithful")
    logged = _build("lip_ucb_faithful", diagnostics=True)
    bench = make_benchmark(BENCH)
    same = True
    for t in range(1, 61):
        xp, xl = plain.pull(t), logged.pull(t)
        same &= bool(np.array_equal(xp, xl))
        v = bench.evaluate(xp)
        plain.receive_reward(t, v)
        logged.receive_reward(t, v)
    out.append(
        _ok("F: recording the diagnostic does not change the trajectory")
        if same
        else _fail("F: the diagnostic changed the trajectory")
    )
    out.append(
        _ok("F: diagnostics are off by default")
        if plain.diagnostics is False and plain.propagation_log is None
        else _fail("F: diagnostics are on by default")
    )
    return out


# ----------------------------------------------------------------------
# 5. Variant E: the grid conditions are recorded, not assumed
# ----------------------------------------------------------------------
def check_grid_sensitivity() -> list[str]:
    out = []
    default_q = FaithfulLiPUCB.default_grid_points_per_axis(1, 1.0, SIGMA, HORIZON)
    conditions = {"lip_ucb_faithful": 1.0, **GRID_SENSITIVITY_MULTIPLIERS}
    for name, multiplier in sorted(conditions.items(), key=lambda kv: kv[1]):
        algo = _build(name)
        q = round((default_q - 1) * multiplier) + 1
        expect_satisfied = multiplier >= 1.0
        ok = (
            algo.grid_points_per_axis == q
            and algo.grid_condition_satisfied is expect_satisfied
            and algo.require_grid_condition is expect_satisfied
        )
        out.append(
            _ok(f"E x{multiplier:<4}: q={q:<5} rho={algo.covering_radius:.3e} "
                f"condition={'satisfied' if expect_satisfied else 'VIOLATED '} "
                f"(opted out explicitly: {not algo.require_grid_condition})")
            if ok
            else _fail(f"E x{multiplier}: q={algo.grid_points_per_axis} "
                       f"(expected {q}), satisfied="
                       f"{algo.grid_condition_satisfied}")
        )
    # rho(G) = r_M by construction of q*; the identity that killed the first
    # band design, asserted here so it cannot silently stop holding.
    ref = _build("lip_ucb_faithful")
    out.append(
        _ok(f"E: rho(G) = r_M = {ref.covering_radius:.4e} (same expression, "
            "hence eps_M / (8 L))")
        if abs(ref.covering_radius - ref.radii[ref.M]) <= 1e-9 * ref.radii[ref.M]
        else _fail(f"E: rho(G)={ref.covering_radius:.4e} != r_M="
                   f"{ref.radii[ref.M]:.4e}")
    )
    return out


# ----------------------------------------------------------------------
# 6. Variant D: both readings of the source algorithm run
# ----------------------------------------------------------------------
def check_ps_rules() -> list[str]:
    out = []
    bench = make_benchmark(BENCH)
    for rule in ("algorithm1", "remark4"):
        algo = make_algorithm(
            "gg_ps_plugin", bench, np.random.default_rng(0),
            params={"horizon": 1_000, "ps_rule": rule},
        )
        out.append(
            _ok(f"D: ps_rule={rule} constructs (K={algo.repeats}, no sigma/delta)")
            if algo.ps_rule == rule
            and not hasattr(algo, "sigma")
            and not hasattr(algo, "delta")
            else _fail(f"D: ps_rule={rule} not honoured, or a confidence width crept in")
        )
    return out


# ----------------------------------------------------------------------
# 7. Manifests: the provenance a real run writes
# ----------------------------------------------------------------------
def check_manifests() -> list[str]:
    out = []
    cases = [
        ("lip_ucb_faithful", {}),
        ("lip_ucb_no_recursive", {}),
        ("lip_ucb_single_scale", {"scale": 3, "grid_points_per_axis": 1025}),
        ("lip_ucb_no_propagation", {}),
        ("lip_ucb_grid_q025", {}),
        ("gg_ps_plugin", {"ps_rule": "remark4"}),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for name, extra in cases:
            result = run_single(
                SingleRunConfig(
                    algorithm=name, benchmark=BENCH, noise="gaussian",
                    horizon=60, seed=0, noise_sigma=SIGMA, algo_sigma=SIGMA,
                    delta=DELTA, output_dir=tmp, **extra,
                )
            )
            path = Path(result["summary"]["manifest_path"])
            paths.append((name, extra, path))
        for name, extra, path in paths:
            if not path.exists():
                out.append(_fail(f"{name}: no manifest at {path.name}"))
                continue
            resolved = json.loads(path.read_text())["algorithm"]["resolved"]
            problems = []
            if name.startswith("lip_ucb"):
                for key, want in (("sigma", SIGMA), ("delta", DELTA)):
                    if resolved.get(key) != want:
                        problems.append(f"{key}={resolved.get(key)}")
                # The grid-sensitivity conditions are the REFERENCE class at a
                # rescaled grid, not a subclass, so they carry no ablation tag;
                # their factor is the recorded grid resolution below.
                tagged = name not in GRID_SENSITIVITY_MULTIPLIERS and (
                    name != "lip_ucb_faithful"
                )
                if tagged and resolved.get("ablation") is None:
                    problems.append("ablation tag missing")
                if "scale" in extra and resolved.get("scale") != extra["scale"]:
                    problems.append(f"scale={resolved.get('scale')}")
                if name == "lip_ucb_grid_q025" and resolved.get(
                    "grid_condition_satisfied"
                ) is not False:
                    problems.append("grid_condition_satisfied not False")
            if "ps_rule" in extra and resolved.get("ps_rule") != extra["ps_rule"]:
                problems.append(f"ps_rule={resolved.get('ps_rule')}")
            out.append(
                _ok(f"{name}: manifest records "
                    + ", ".join(
                        f"{k}={resolved[k]}"
                        for k in ("ablation", "scale", "log_const",
                                  "grid_points_per_axis", "grid_condition_satisfied",
                                  "ps_rule")
                        if k in resolved
                    ))
                if not problems
                else _fail(f"{name}: {'; '.join(problems)}")
            )
        # Filenames must separate the ablation axes.
        names = {p.name for _, _, p in paths}
        out.append(
            _ok(f"{len(names)} distinct manifest filenames for {len(paths)} runs")
            if len(names) == len(paths)
            else _fail("run filenames collide across ablation conditions")
        )
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=200)
    args = parser.parse_args()

    sections = [
        ("1. one factor at a time", check_one_factor()),
        ("2. variant A: exact envelope, 1-D only", check_no_recursive(args.rounds)),
        ("3. variant B: union bound, mandatory scale, pinned grid",
         check_single_scale()),
        ("4. variant C and diagnostic F", check_no_propagation(args.rounds)),
        ("5. variant E: grid conditions recorded", check_grid_sensitivity()),
        ("6. variant D: both readings of Algorithm 1", check_ps_rules()),
        ("7. manifest provenance", check_manifests()),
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
