# LiP-UCB: Reproducible Experiments for Lipschitz Bandits

This repository contains the anonymous implementation and experiment code for a
study of Lipschitz bandit optimization. It provides a common runner for LiP-UCB,
classical baselines, and tree-based baselines from PyXAB; deterministic and
stochastic benchmark settings; YAML experiment configurations; per-round CSV
logging; tests; and scripts used to generate selected paper figures.

This README is written for double-blind peer review. It intentionally contains
no author names, affiliations, acknowledgements, or links to an identifiable
repository.

## Scope

The experiments study sequential maximization of an unknown reward function

\[
f: \mathcal{X} \rightarrow \mathbb{R},
\]

where \(\mathcal{X}\) is a compact box domain and \(f\) is Lipschitz continuous.
At round \(t\), an algorithm selects \(x_t\), observes a possibly noisy reward,
and updates its sampling policy. The repository reports:

- cumulative regret,
- simple regret,
- best true value found so far, and
- cumulative wall-clock runtime.

Regret is evaluated against the known optimum of each synthetic benchmark using
the latent, noise-free reward. The observed reward is used only to update the
algorithm.

## Implemented methods

The common experiment interface currently supports the following identifiers:

| Identifier | Method | Implementation |
| --- | --- | --- |
| `lip_ucb` | Sparse multiscale LiP-UCB | This repository |
| `random` | Uniform random search | This repository |
| `grid_ucb` | UCB on a finite Cartesian grid | This repository |
| `hoo` | Truncated Hierarchical Optimistic Optimization | PyXAB wrapper |
| `zooming` | Zooming algorithm | PyXAB wrapper |
| `soo` | Simultaneous Optimistic Optimization | PyXAB wrapper |
| `doo` | Deterministic Optimistic Optimization | PyXAB wrapper |
| `sto_soo` / `stosoo` | Stochastic SOO | PyXAB wrapper |
| `hct` | Hierarchical Clustering Tree | PyXAB wrapper |
| `pct` | Parallel Confidence Tree | PyXAB wrapper |
| `poo` | Parallel Optimistic Optimization | PyXAB wrapper |

The wrappers expose a shared `pull` / `receive_reward` interface while retaining
the underlying PyXAB implementations.

## Benchmarks

All benchmarks are defined on `[0, 1]^d` and have known maximum value 1.

| Identifier | Dimension | Description | Known maximizer |
| --- | ---: | --- | --- |
| `triangle_1d` | 1 | Piecewise-linear triangular reward | `x = 0.3` |
| `sine_1d` | 1 | Smooth multimodal sinusoidal reward | `x = 0.125` (one maximizer) |
| `single_peak_2d` | 2 | Single radial peak | `x = (0.3, 0.7)` |
| `multi_peak_2d` | 2 | Maximum over three radial peaks | three global maximizers |

## Observation models

| Identifier | Observation model |
| --- | --- |
| `none` | Deterministic observation |
| `gaussian` | Additive Gaussian noise with standard deviation `noise_sigma` |
| `rademacher` | Additive noise in `{-noise_sigma, +noise_sigma}` |
| `uniform` | Zero-mean uniform noise with standard deviation `noise_sigma` |
| `bounded_zero_mean` / `bounded` | Asymmetric bounded zero-mean additive noise |
| `bernoulli` | Bernoulli observation with success probability equal to the true reward |

For the additive models, the benchmark reward remains unchanged and only the
observed reward is perturbed. The random stream used by the algorithm and the
random stream used by the observation model are independently spawned from the
same run seed.

## Repository layout

```text
.
├── configs/
│   ├── algorithms/              # Method-specific reference parameters
│   └── experiments/             # Sweep definitions, including paper sweeps
├── paper/sections/              # Paper section sources currently tracked here
├── scripts/
│   ├── run_single.py            # One experiment run
│   ├── run_sweep.py             # Cartesian YAML sweep runner
│   ├── aggregate_results.py     # Legacy aggregation utility
│   └── plot_subgaussian_noise_results.py
├── src/lipucb/
│   ├── algorithms/              # Algorithms and PyXAB adapters
│   ├── benchmarks/              # Reward functions and observation noise
│   ├── experiment/              # Registry, runner, metrics, and logging
│   └── visualization/           # Plotting helpers
└── tests/                       # Unit and integration tests
```

Generated results are written below `results/` and are intentionally excluded
from version control because full experiment outputs are large.

## Environment setup

Python 3.11 or newer is recommended. The current development environment uses
Python 3.13, but the code does not intentionally depend on Python 3.13-specific
features.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The scripts add `src/` to `sys.path` when launched from the repository root.
Pytest receives the same path through `pyproject.toml`, so an editable package
installation is not required.

## Quick verification

Run the test suite before launching experiments:

```bash
python -m pytest -q
```

Preview a sweep without executing it:

```bash
python scripts/run_sweep.py \
  --config configs/experiments/main_1d_noiseless.yaml \
  --dry-run \
  --max-runs 3
```

The preview prints `planned_runs=<N>` followed by the fully expanded JSON
configuration for each selected run.

## Running a single experiment

The following command runs LiP-UCB for 1,000 rounds on the noiseless triangular
benchmark with seed 0:

```bash
python scripts/run_single.py \
  --algorithm lip_ucb \
  --benchmark triangle_1d \
  --noise none \
  --horizon 1000 \
  --seed 0 \
  --output-dir results/raw/example
```

For a Gaussian observation model with standard deviation 0.1:

```bash
python scripts/run_single.py \
  --algorithm lip_ucb \
  --benchmark sine_1d \
  --noise gaussian \
  --noise-sigma 0.1 \
  --horizon 1000 \
  --seed 0 \
  --output-dir results/raw/example_gaussian
```

Use `--no-save` for a diagnostic run that prints the result as JSON without
writing a CSV file. Run `python scripts/run_single.py --help` for all method
parameters.

## Running YAML sweeps

`scripts/run_sweep.py` forms the Cartesian product of `algorithms`,
`benchmarks`, `noises`, and `seeds` in a YAML file. An integer value for `seeds`
means seeds `0, ..., seeds - 1`; a YAML list selects explicit seeds.

Example:

```bash
python scripts/run_sweep.py \
  --config configs/experiments/main_1d_noiseless.yaml
```

The four core experiment entry points are:

```bash
python scripts/run_sweep.py --config configs/experiments/main_1d_noiseless.yaml
python scripts/run_sweep.py --config configs/experiments/main_1d_noisy.yaml
python scripts/run_sweep.py --config configs/experiments/main_2d_noiseless.yaml
python scripts/run_sweep.py --config configs/experiments/main_2d_noisy.yaml
```

Each of these configurations uses 20 seeds and a horizon of 10,000. Use
`--max-runs N` to execute only the first `N` expanded runs when checking a new
environment.

The `configs/experiments/paper/` directory contains the exact configuration
families used for longer paper-oriented studies:

- multi-seed noiseless comparisons,
- Gaussian-noise robustness sweeps,
- bounded and discrete sub-Gaussian observation models,
- horizon-scaling experiments,
- additional PyXAB baselines, and
- selected horizon-100,000 runs.

These configurations can require substantial CPU time and disk space. Inspect
them with `--dry-run` before execution.

## Output format

A run writes one CSV file named

```text
<algorithm>_<benchmark>_<noise>_T<horizon>_seed<seed>.csv
```

Each row corresponds to one bandit round and contains:

| Column | Meaning |
| --- | --- |
| `t` | One-indexed round |
| `x` | Selected point encoded as a JSON list |
| `reward` | Noisy reward observed by the algorithm |
| `true_reward` | Latent benchmark reward at `x` |
| `cumulative_regret` | Sum of latent instantaneous regrets through round `t` |
| `simple_regret` | Optimum value minus the best latent reward observed so far |
| `best_value` | Best latent reward observed so far |
| `runtime_sec` | Cumulative wall-clock time since the start of the run |

The runner currently rewrites a file if the same output directory, method,
benchmark, noise model, horizon, and seed are executed again. Preserve completed
outputs or choose a separate `output_dir` when comparing modified code.

## Aggregation and figures

The repository includes a legacy aggregation script for the original core CSV
layout:

```bash
python scripts/aggregate_results.py \
  --raw-dir results/raw \
  --output results/aggregated/aggregate.csv
```

This utility currently recognizes `random`, `grid_ucb`, `hoo`, and `zooming`
with `none`, `gaussian`, or `bernoulli` filename labels. It should not be used to
aggregate `lip_ucb` or the extended PyXAB baselines without first extending its
filename registry.

After running one or more sub-Gaussian paper configurations, reproduce their
cumulative-regret figures with:

```bash
python scripts/plot_subgaussian_noise_results.py \
  --config configs/experiments/paper/subgaussian/core_rademacher_sigma_0_10.yaml \
  --output-dir results/figures/paper/subgaussian
```

The plotting script writes both PNG and PDF files. Calling it without `--config`
attempts to plot all configured Gaussian, Rademacher, uniform, Bernoulli, and
bounded zero-mean comparisons and therefore requires all corresponding result
directories to be present.

## Reproducibility notes

- A run is identified by method, benchmark, observation model, horizon, and
  seed.
- Algorithm and noise random-number generators are independent deterministic
  children of the run seed.
- Reported regret uses the known noise-free benchmark reward, not the noisy
  observation.
- CSV files record every round, including the selected point and cumulative
  runtime.
- YAML files under `configs/experiments/paper/` are the authoritative record of
  paper-oriented sweep parameters.
- The runner is sequential; it does not currently parallelize sweep entries.
- The runner does not currently skip or resume an existing partial CSV.
- Runtime values depend on hardware, operating system, Python version, and
  background load and should not be treated as bitwise reproducible.

For a strict reproduction, record the repository commit, Python version,
dependency versions, hardware, selected YAML file, and generated file manifest.

## Known limitations

- The included benchmarks are synthetic one- and two-dimensional functions;
  conclusions should not be generalized to arbitrary high-dimensional or
  real-world optimization problems without additional evidence.
- Several comparison methods are adapters around PyXAB and therefore inherit
  behavior and numerical details from the installed PyXAB version.
- `requirements.txt` currently lists dependencies without exact version pins.
  Store an environment lock file or package inventory for archival
  reproducibility.
- Full raw results are not tracked in Git because of their size.

## Anonymous-review checklist

Before creating an anonymous mirror or supplementary ZIP:

1. Run `python -m pytest -q` in a fresh environment.
2. Dry-run every YAML file cited by the paper.
3. Verify that the cited commands produce the expected CSV and figure files.
4. Search tracked files, notebook outputs, PDF metadata, and generated logs for
   names, affiliations, email addresses, usernames, and absolute local paths.
5. Exclude `.git/`, virtual environments, caches, raw results not required for
   review, and operating-system metadata.
6. Pin the anonymous artifact to the exact commit evaluated in the paper.
7. Keep the identifiable repository URL out of the anonymous README and paper.

## License

The original software in this repository is released under the MIT License.
See `LICENSE` for the full license text.

Third-party packages and their licenses remain governed by their respective
terms. In particular, PyXAB is distributed under the MIT License. The license
for this repository does not replace or modify third-party license terms.

## Citation

Citation information will be added after the double-blind review period. During
review, please refer to the accompanying anonymous manuscript.
