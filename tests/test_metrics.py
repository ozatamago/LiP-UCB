import numpy as np
import pytest

from lipucb.metrics import (
    best_found_value,
    cumulative_regret,
    instantaneous_regret,
    simple_regret,
)


def test_regret_metrics() -> None:
    true_values = [0.2, 0.6, 0.4, 0.9]
    regrets = [instantaneous_regret(1.0, value) for value in true_values]

    assert regrets == pytest.approx([0.8, 0.4, 0.6, 0.1])
    np.testing.assert_allclose(cumulative_regret(regrets), [0.8, 1.2, 1.8, 1.9])
    np.testing.assert_allclose(simple_regret(1.0, true_values), [0.8, 0.4, 0.4, 0.1])
    np.testing.assert_allclose(best_found_value(true_values), [0.2, 0.6, 0.6, 0.9])
