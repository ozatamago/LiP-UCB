"""Check algebraic and scale-selection identities used by the proof document.

These finite numerical checks are not a proof or a formal verification.
No objective evaluations or manuscript experiments are modified.
"""
from __future__ import annotations

import json
import math
import random
from fractions import Fraction
from pathlib import Path


def leq(left: float, right: float) -> bool:
    """Compare nonnegative values with a relative tolerance for floating point."""
    return left <= right * (1.0 + 2e-11) + 1e-290


def main() -> None:
    rng = random.Random(20260929)
    trials = 30000
    branches = {"coarse": 0, "balanced": 0, "large_noise": 0, "zero_noise": 0}
    for index in range(trials):
        dimension = rng.randint(1, 10)
        horizon = rng.randint(2, 1_000_000)
        lipschitz = 10.0 ** rng.uniform(-10.0, 6.0)
        sigma = 0.0 if index % 7 == 0 else 10.0 ** rng.uniform(-10.0, 6.0)
        confidence_log = rng.uniform(3.0, 500.0)
        geometric_scale = lipschitz * horizon ** (-1.0 / dimension)
        raw_statistical_scale = (
            lipschitz ** dimension * sigma ** 2 / horizon
        ) ** (1.0 / (dimension + 2))
        baseline_scale = max(geometric_scale, raw_statistical_scale)
        clipped_scale = min(1.0, baseline_scale)
        depth = math.ceil(math.log2(2.0 / clipped_scale))
        finest_scale = 2.0 ** (-depth)
        assert leq(finest_scale, clipped_scale / 2)
        assert finest_scale > clipped_scale / 4 * (1.0 - 2e-11)
        statistical_scale = (
            lipschitz ** dimension * sigma ** 2 * confidence_log / horizon
        ) ** (1.0 / (dimension + 2))
        target = max(geometric_scale, statistical_scale)
        geometric_term = geometric_scale * horizon
        statistical_term = statistical_scale * horizon
        assert leq(baseline_scale, target)
        assert leq(horizon * finest_scale / 4, (geometric_term + statistical_term) / 8)
        if target >= 1.0:
            branches["coarse"] += 1
            assert leq(horizon, geometric_term + statistical_term)
            continue
        scale_index = math.floor(math.log2(1.0 / target))
        selected_scale = 2.0 ** (-scale_index)
        assert 0 <= scale_index <= depth
        assert leq(target, selected_scale)
        assert leq(selected_scale, 2.0 * target)
        assert leq(selected_scale * horizon, 2 * (geometric_term + statistical_term))
        variance_term = math.sqrt(
            lipschitz ** dimension * sigma ** 2 * confidence_log * horizon
            / selected_scale ** dimension
        )
        assert leq(variance_term, statistical_term)
        if sigma == 0.0:
            branches["zero_noise"] += 1
            assert variance_term == statistical_term == 0.0
            assert leq(finest_scale * horizon, geometric_term / 2)
        else:
            extra_term = sigma * math.sqrt(confidence_log * horizon)
            if extra_term <= lipschitz * horizon:
                branches["balanced"] += 1
                assert leq(extra_term, statistical_term)
            else:
                branches["large_noise"] += 1
                assert leq(lipschitz * horizon, statistical_term)

    # Exact counterexample to replacing a generic nearest-distance sum by a constant.
    dyadic_level_sums = [
        str(2 ** (level - 1) * Fraction(1, 2 ** level))
        for level in range(1, 17)
    ]
    assert all(value == "1/2" for value in dyadic_level_sums)

    # Verify the finite-family lower-bound cardinality and universal constant.
    for dimension in range(1, 11):
        for horizon in [1, 2, 3, 7, 16, 127, 1024, 8192]:
            side_count = math.ceil((2 * horizon) ** (1.0 / dimension))
            while side_count ** dimension < 2 * horizon:
                side_count += 1
            assert side_count ** dimension >= 2 * horizon
            constant = 1.0 / (8.0 * 2.0 ** (1.0 / dimension))
            for lipschitz in [1e-6, 0.25, 1.0, 4.0, 1e6]:
                raw_bound = horizon / 2 * min(1.0, lipschitz / (2 * side_count))
                reported_bound = constant * min(
                    horizon, lipschitz * horizon ** ((dimension - 1) / dimension)
                )
                assert leq(reported_bound, raw_bound)

    report = {
        "status": "passed",
        "seed": 20260929,
        "scale_parameter_trials": trials,
        "branches": branches,
        "exact_dyadic_level_sums": dyadic_level_sums,
        "lower_bound_grid_cases": 10 * 8 * 5,
        "scope": "Algebraic checks only; not formal verification and not a regret experiment.",
    }
    destination = Path(__file__).with_name("algebra_check.json")
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
