"""Regression tests for the algo_sigma override and the provenance manifest."""

from __future__ import annotations

import json
from pathlib import Path

from lipucb.experiment.runner import SingleRunConfig, run_single


def _run(tmp_path: Path, **overrides):
    config = SingleRunConfig(
        algorithm="lip_ucb",
        benchmark="triangle_1d",
        noise="gaussian",
        horizon=5,
        seed=0,
        noise_sigma=0.1,
        output_dir=str(tmp_path),
        **overrides,
    )
    return run_single(config)


def _manifest(result) -> dict:
    return json.loads(Path(result["summary"]["manifest_path"]).read_text())


def test_default_none_falls_back_to_noise_sigma(tmp_path) -> None:
    result = _run(tmp_path)
    manifest = _manifest(result)
    assert result["config"]["effective_algo_sigma"] == 0.1
    assert manifest["algorithm"]["resolved"]["sigma"] == 0.1


def test_zero_is_a_valid_override_not_a_fallback(tmp_path) -> None:
    result = _run(tmp_path, algo_sigma=0.0)
    manifest = _manifest(result)
    assert result["config"]["effective_algo_sigma"] == 0.0
    assert manifest["algorithm"]["resolved"]["sigma"] == 0.0


def test_explicit_override_reaches_algorithm(tmp_path) -> None:
    result = _run(tmp_path, algo_sigma=0.5)
    manifest = _manifest(result)
    assert result["config"]["effective_algo_sigma"] == 0.5
    assert manifest["algorithm"]["resolved"]["sigma"] == 0.5
    # noise generation is untouched by the override
    assert result["config"]["noise_sigma"] == 0.1


def test_manifest_contents(tmp_path) -> None:
    result = _run(tmp_path)
    manifest_path = Path(result["summary"]["manifest_path"])
    assert manifest_path.exists()
    assert manifest_path.suffix == ".json"
    manifest = json.loads(manifest_path.read_text())
    assert manifest["config"]["seed"] == 0
    assert manifest["config"]["seed_global_rng"] is True
    assert manifest["global_numpy_seed"] is not None
    assert manifest["benchmark"]["lipschitz_constant"] == 1.0
    assert manifest["algorithm"]["resolved"]["lipschitz_constant"] == 1.0
    assert "pyxab" in manifest["environment"]
    assert "numpy" in manifest["environment"]


def test_manifest_sits_next_to_csv(tmp_path) -> None:
    result = _run(tmp_path)
    csv_path = Path(result["summary"]["output_path"])
    manifest_path = Path(result["summary"]["manifest_path"])
    assert manifest_path.parent == csv_path.parent
    assert manifest_path.stem.startswith(csv_path.stem.split(".")[0])
