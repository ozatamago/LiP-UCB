#!/usr/bin/env bash
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-./lipucb/bin/python}"

CONFIGS=(
  configs/experiments/paper/subgaussian/core_rademacher_sigma_0_10.yaml
  configs/experiments/paper/subgaussian/extended_rademacher_sigma_0_10.yaml
  configs/experiments/paper/subgaussian/core_uniform_sigma_0_10.yaml
  configs/experiments/paper/subgaussian/extended_uniform_sigma_0_10.yaml
  configs/experiments/paper/subgaussian/core_bernoulli.yaml
  configs/experiments/paper/subgaussian/extended_bernoulli.yaml
  configs/experiments/paper/subgaussian/core_bounded_zero_mean_sigma_0_10.yaml
  configs/experiments/paper/subgaussian/extended_bounded_zero_mean_sigma_0_10.yaml
)

for config in "${CONFIGS[@]}"; do
  echo "Running ${config}"
  "${PYTHON_BIN}" scripts/run_sweep.py --config "${config}"
done
