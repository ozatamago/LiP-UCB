"""Plot sub-Gaussian noise sweep results for paper figures."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml


CONFIGS = [
    Path("configs/experiments/paper/noise_robustness_gaussian_sigma_0_10.yaml"),
    Path("configs/experiments/paper/extra_pyxab_plus_core_t10000_seeds0_19_gaussian.yaml"),
    Path("configs/experiments/paper/subgaussian/core_rademacher_sigma_0_10.yaml"),
    Path("configs/experiments/paper/subgaussian/extended_rademacher_sigma_0_10.yaml"),
    Path("configs/experiments/paper/subgaussian/core_uniform_sigma_0_10.yaml"),
    Path("configs/experiments/paper/subgaussian/extended_uniform_sigma_0_10.yaml"),
    Path("configs/experiments/paper/subgaussian/core_bernoulli.yaml"),
    Path("configs/experiments/paper/subgaussian/extended_bernoulli.yaml"),
    Path("configs/experiments/paper/subgaussian/core_bounded_zero_mean_sigma_0_10.yaml"),
    Path("configs/experiments/paper/subgaussian/extended_bounded_zero_mean_sigma_0_10.yaml"),
]

BENCHMARK_LABELS = {
    "triangle_1d": "Triangle 1D",
    "sine_1d": "Sine 1D",
    "single_peak_2d": "Single peak 2D",
    "multi_peak_2d": "Multi peak 2D",
}

ALGORITHM_LABELS = {
    "random": "Random",
    "grid_ucb": "GridUCB",
    "lip_ucb": "LiP-UCB",
    "hoo": "HOO",
    "zooming": "Zooming",
    "soo": "SOO",
    "doo": "DOO",
    "sto_soo": "StoSOO",
    "hct": "HCT",
    "pct": "PCT",
    "poo": "POO",
}

COLORS = {
    "random": "#4472C4",
    "grid_ucb": "#ED7D31",
    "lip_ucb": "#000000",
    "hoo": "#8C564B",
    "zooming": "#D62728",
    "soo": "#4472C4",
    "doo": "#2CA02C",
    "sto_soo": "#FF7F0E",
    "hct": "#228B22",
    "pct": "#CC79A7",
    "poo": "#FF9DA7",
}

LINEWIDTHS = {
    "lip_ucb": 2.4,
}

NOISE_TITLES = {
    "gaussian": "Gaussian noise",
    "rademacher": "Rademacher noise",
    "uniform": "Uniform noise",
    "bernoulli": "Bernoulli noise",
    "bounded_zero_mean": "Bounded zero-mean noise",
}


def load_config(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)
    if not isinstance(config, dict):
        raise ValueError(f"Config is empty or invalid: {path}")
    return config


def read_runs(
    result_dir: Path,
    algorithm: str,
    benchmark: str,
    noise: str,
    horizon: int,
) -> tuple[np.ndarray, np.ndarray]:
    pattern = f"{algorithm}_{benchmark}_{noise}_T{horizon}_seed*.csv"
    files = sorted(result_dir.glob(pattern))
    if not files:
        raise FileNotFoundError(f"No files matched {result_dir / pattern}")

    time_values: np.ndarray | None = None
    regret_values = []
    for path in files:
        frame = pd.read_csv(path, usecols=["t", "cumulative_regret"])
        t = frame["t"].to_numpy()
        regret = frame["cumulative_regret"].to_numpy()
        if time_values is None:
            time_values = t
        elif len(time_values) != len(t) or not np.array_equal(time_values, t):
            raise ValueError(f"Inconsistent time grid in {path}")
        regret_values.append(regret)

    if time_values is None:
        raise RuntimeError("No runs were loaded")
    return time_values, np.vstack(regret_values)


def plot_config(
    config_path: Path,
    output_dir: Path,
    title_fontsize: float,
    panel_title_fontsize: float,
    legend_fontsize: float,
    output_suffix: str,
) -> Path:
    config = load_config(config_path)
    result_dir = Path(config["output_dir"])
    horizon = int(config["horizon"])
    seeds = int(config["seeds"])
    algorithms = list(config["algorithms"])
    benchmarks = list(config["benchmarks"])
    noise = str(config["noises"][0])
    sigma = config.get("noise_sigma")
    is_extended = any(algorithm in algorithms for algorithm in ("soo", "doo", "sto_soo"))

    comparison_label = "extended baselines" if is_extended else "core baselines"
    sigma_label = "" if noise == "bernoulli" else f" ($\\tau={sigma}$)"
    title = (
        f"{NOISE_TITLES.get(noise, noise)}{sigma_label}, {comparison_label}, "
        f"$T={horizon:,}$, seeds 0--{seeds - 1} / Cumulative regret"
    )

    plt.rcParams.update(
        {
            "font.size": 13,
            "axes.titlesize": panel_title_fontsize,
            "axes.labelsize": 14,
            "legend.fontsize": legend_fontsize,
            "xtick.labelsize": 12,
            "ytick.labelsize": 12,
        }
    )

    figure_height = 6.2 if not is_extended else 7.2
    fig, axes = plt.subplots(
        1,
        len(benchmarks),
        figsize=(28, figure_height),
        sharex=True,
    )
    if len(benchmarks) == 1:
        axes = [axes]

    handles = []
    labels = []
    for ax, benchmark in zip(axes, benchmarks):
        for algorithm in algorithms:
            t, values = read_runs(result_dir, algorithm, benchmark, noise, horizon)
            mean = values.mean(axis=0)
            std = values.std(axis=0)
            color = COLORS.get(algorithm)
            linewidth = LINEWIDTHS.get(algorithm, 1.8)
            label = f"{ALGORITHM_LABELS.get(algorithm, algorithm)} (n={values.shape[0]})"
            (line,) = ax.plot(t, mean, color=color, linewidth=linewidth, label=label)
            ax.fill_between(t, mean - std, mean + std, color=color, alpha=0.12, linewidth=0)
            if ax is axes[0]:
                handles.append(line)
                labels.append(label)

        ax.set_title(BENCHMARK_LABELS.get(benchmark, benchmark), pad=11)
        ax.set_xlabel("$t$")
        ax.grid(True, alpha=0.28)

    axes[0].set_ylabel("Cumulative regret")
    legend_columns = 5
    legend_bottom = 0.075 if not is_extended else 0.060
    plot_bottom = 0.17 if not is_extended else 0.22
    if is_extended:
        # Matplotlib fills multi-row figure legends column by column. Interleave
        # the handles so the visible rows preserve the algorithm order.
        row_split = 5
        ordered_handles = []
        ordered_labels = []
        for column in range(row_split):
            ordered_handles.append(handles[column])
            ordered_labels.append(labels[column])
            second_row_index = column + row_split
            if second_row_index < len(handles):
                ordered_handles.append(handles[second_row_index])
                ordered_labels.append(labels[second_row_index])
        handles = ordered_handles
        labels = ordered_labels
    fig.suptitle(title, y=0.985, fontsize=title_fontsize)
    fig.legend(
        handles,
        labels,
        loc="lower center",
        bbox_to_anchor=(0.5, legend_bottom),
        ncol=legend_columns,
        frameon=False,
        handlelength=1.8,
        columnspacing=1.2,
        handletextpad=0.5,
    )
    fig.tight_layout(rect=(0, plot_bottom, 1, 1.025))

    output_dir.mkdir(parents=True, exist_ok=True)
    stem = config_path.stem
    suffix = f"_{output_suffix}" if output_suffix else ""
    png_path = output_dir / f"{stem}_cumulative_regret{suffix}.png"
    pdf_path = output_dir / f"{stem}_cumulative_regret{suffix}.pdf"
    fig.savefig(png_path, dpi=220, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    return png_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results/figures/paper/subgaussian"),
        help="Directory where PNG/PDF figures are written.",
    )
    parser.add_argument(
        "--config",
        action="append",
        type=Path,
        default=None,
        help="Config to plot. Can be passed multiple times. Defaults to all sub-Gaussian configs.",
    )
    parser.add_argument("--title-fontsize", type=float, default=22.5)
    parser.add_argument("--panel-title-fontsize", type=float, default=22.5)
    parser.add_argument("--legend-fontsize", type=float, default=18.0)
    parser.add_argument("--output-suffix", default="paper_final_tau_tight_legend")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config_paths = args.config if args.config is not None else CONFIGS
    for config_path in config_paths:
        output_path = plot_config(
            config_path,
            args.output_dir,
            title_fontsize=args.title_fontsize,
            panel_title_fontsize=args.panel_title_fontsize,
            legend_fontsize=args.legend_fontsize,
            output_suffix=args.output_suffix,
        )
        print(output_path)


if __name__ == "__main__":
    main()
