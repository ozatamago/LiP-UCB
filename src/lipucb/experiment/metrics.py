from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def instantaneous_regret(optimum_value: float, true_value: float) -> float:
    return float(optimum_value - true_value)


def cumulative_regret(regrets: Sequence[float]) -> np.ndarray:
    return np.cumsum(np.asarray(regrets, dtype=float))


def simple_regret(optimum_value: float, true_values: Sequence[float]) -> np.ndarray:
    values = np.asarray(true_values, dtype=float)
    if values.size == 0:
        return np.array([], dtype=float)
    best_so_far = np.maximum.accumulate(values)
    return optimum_value - best_so_far


def best_found_value(true_values: Sequence[float]) -> np.ndarray:
    values = np.asarray(true_values, dtype=float)
    if values.size == 0:
        return np.array([], dtype=float)
    return np.maximum.accumulate(values)
