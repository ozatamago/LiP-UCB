"""Paper-style cumulative-regret figures for the corrected experiment suite.

Reproduces the structure of Figure 3 (core baselines) and Figure 3b /
Appendix C (extended baselines): one row of four benchmark columns per
figure, mean over seeds with a +/-1 sd band, one figure pair per noise
model. Baselines are the geometry-calibrated variants (hoo/zooming/hct/
pct/poo _geocal, rate-matched GridUCB, deterministic-partition SOO/DOO/
StoSOO for 2D) and LiP-UCB is the faithful Algorithm 2 with the
theorem-calibrated sigma per observation model.

Usage:
    python scripts/plot_corrected_results.py --seeds 5 \
        --output-dir results/figures/corrected_pilot_seeds0_4
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aggregate_paired_stats import _FILENAME, _algo_identity  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DIRS = [
    # First entry wins (collect_paths uses setdefault): the provenance re-run
    # supersedes the pre-manifest runs it replaces.
    ROOT / "results/raw/paper/e8_provenance",
    ROOT / "results/raw/paper/e1_faithful",
    ROOT / "results/raw/paper/faithful_algorithm2_t10000_seeds0_19_gaussian",
    ROOT / "results/raw/paper/e4_calibrated",
    ROOT / "results/raw/paper/e6_hard_bernoulli",
    ROOT / "results/raw/paper/extra_pyxab_plus_core_t10000_seeds0_19_gaussian",
    ROOT / "results/raw/paper/subgaussian/extended_rademacher_sigma_0_10",
    ROOT / "results/raw/paper/subgaussian/extended_uniform_sigma_0_10",
    ROOT / "results/raw/paper/subgaussian/extended_bernoulli",
    ROOT / "results/raw/paper/subgaussian/extended_bounded_zero_mean_sigma_0_10",
]
# Legacy dirs used ONLY for algorithms not present elsewhere (random).
SUPPLEMENTS = {
    "gaussian": ROOT / "results/raw/paper/noise_robustness_gaussian_sigma_0_10",
    "rademacher": ROOT / "results/raw/paper/subgaussian/core_rademacher_sigma_0_10",
    "uniform": ROOT / "results/raw/paper/subgaussian/core_uniform_sigma_0_10",
    "bernoulli": ROOT / "results/raw/paper/subgaussian/core_bernoulli",
    "bounded_zero_mean": ROOT
    / "results/raw/paper/subgaussian/core_bounded_zero_mean_sigma_0_10",
}
SUPPLEMENT_ALGOS = {"random"}

BENCHES = ["triangle_1d", "sine_1d", "single_peak_2d", "multi_peak_2d"]
BENCH_TITLES = {
    "triangle_1d": "Triangle 1D",
    "sine_1d": "Sine 1D",
    "single_peak_2d": "Single peak 2D",
    "multi_peak_2d": "Multi peak 2D",
}
NOISES = ["gaussian", "rademacher", "uniform", "bernoulli", "bounded_zero_mean"]
NOISE_TITLES = {
    "gaussian": "Gaussian noise ($\\sigma=0.1$)",
    "rademacher": "Rademacher noise ($\\tau=0.1$)",
    "uniform": "Uniform noise ($\\tau=0.1$)",
    "bernoulli": "Bernoulli noise",
    "bounded_zero_mean": "Bounded zero-mean noise ($\\tau=0.1$)",
}
FAITHFUL = {
    "gaussian": "lip_ucb_faithful",
    "rademacher": "lip_ucb_faithful",
    "uniform": "lip_ucb_faithful",
    "bernoulli": "lip_ucb_faithful[sigma=0.5]",
    "bounded_zero_mean": "lip_ucb_faithful[sigma=0.15]",
}
LABELS = {
    "random": "Random",
    "grid_ucb_rm": "GridUCB",
    "hoo_geocal": "HOO",
    "zooming_geocal": "Zooming",
    "hct_geocal": "HCT",
    "pct_geocal": "PCT",
    "poo_geocal": "POO",
    "soo": "SOO",
    "doo": "DOO",
    "sto_soo": "StoSOO",
}
COLORS = {
    "Random": "#4472C4",
    "GridUCB": "#ED7D31",
    "LiP-UCB": "#000000",
    "HOO": "#8C564B",
    "Zooming": "#D62728",
    "SOO": "#4472C4",
    "DOO": "#2CA02C",
    "StoSOO": "#FF7F0E",
    "HCT": "#228B22",
    "PCT": "#CC79A7",
    "POO": "#FF9DA7",
}


def collect_paths(noise: str) -> dict[tuple[str, str, int], Path]:
    paths: dict[tuple[str, str, int], Path] = {}

    def scan(root: Path, only: set[str] | None = None) -> None:
        for path in sorted(root.rglob("*.csv")):
            if any(p.startswith("_superseded") for p in path.parts):
                continue
            m = _FILENAME.match(path.name)
            if m is None or m["noise"] != noise or int(m["horizon"]) != 10000:
                continue
            key = (_algo_identity(m), m["bench"], int(m["seed"]))
            if only is not None and key[0] not in only:
                continue
            paths.setdefault(key, path)

    for root in DIRS:
        if root.exists():
            scan(root)
    sup = SUPPLEMENTS.get(noise)
    if sup is not None and sup.exists():
        scan(sup, only=SUPPLEMENT_ALGOS)
    return paths


def slot_identity(base: str, bench: str) -> str:
    # SOO/DOO/StoSOO always use the deterministic longest-side partition, as
    # the manuscript states for every benchmark. The 2D runs come from
    # e4_calibrated and the 1D runs from e8_provenance; both carry the tag.
    if base in {"soo", "doo", "sto_soo"}:
        return f"{base}[detepart]"
    return base


def load_curves(paths, identity, bench, seeds):
    curves = []
    for s in range(seeds):
        p = paths.get((identity, bench, s))
        if p is not None:
            curves.append(
                pd.read_csv(p, usecols=["cumulative_regret"])["cumulative_regret"].to_numpy()
            )
    return np.vstack(curves) if curves else None


def make_figure(noise, methods, comparison_label, seeds, out_path):
    paths = collect_paths(noise)
    plt.rcParams.update({"axes.labelsize": 14, "xtick.labelsize": 12,
                         "ytick.labelsize": 12})
    fig, axes = plt.subplots(1, 4, figsize=(28, 6.2))
    handles, labels = [], []
    for ax, bench in zip(axes, BENCHES):
        for base in methods:
            identity = FAITHFUL[noise] if base == "lip_ucb_faithful" else slot_identity(base, bench)
            label_base = "LiP-UCB" if base == "lip_ucb_faithful" else LABELS[base]
            arr = load_curves(paths, identity, bench, seeds)
            if arr is None:
                # Never drop a requested method silently: a missing slot means
                # the figure understates the comparison.
                print(f"  WARNING: no runs for {identity} / {bench} / {noise}"
                      f" -- curve omitted")
                continue
            if arr.shape[0] < seeds:
                print(f"  WARNING: {identity} / {bench} / {noise} has"
                      f" {arr.shape[0]}/{seeds} seeds")
            t = np.arange(1, arr.shape[1] + 1)
            mean, std = arr.mean(axis=0), arr.std(axis=0, ddof=1)
            lw = 2.4 if label_base == "LiP-UCB" else 1.6
            label = f"{label_base} (n={arr.shape[0]})"
            (line,) = ax.plot(t, mean, color=COLORS[label_base], lw=lw, label=label)
            ax.fill_between(t, mean - std, mean + std, color=COLORS[label_base],
                            alpha=0.12, lw=0)
            if label not in labels:
                handles.append(line)
                labels.append(label)
        ax.set_title(BENCH_TITLES[bench], fontsize=15)
        ax.set_xlabel("$t$")
        ax.grid(True, alpha=0.28)
    axes[0].set_ylabel("Cumulative regret")
    fig.suptitle(
        f"{NOISE_TITLES[noise]}, {comparison_label}, $T=10{{,}}000$, "
        f"seeds 0--{seeds - 1} / Cumulative regret",
        y=0.99, fontsize=16,
    )
    fig.legend(handles, labels, loc="lower center", ncol=min(len(labels), 9),
               fontsize=12, frameon=False)
    fig.tight_layout(rect=[0, 0.07, 1, 0.94])
    fig.savefig(out_path, dpi=110)
    plt.close(fig)
    print("saved", out_path)


CORE = ["random", "grid_ucb_rm", "lip_ucb_faithful", "hoo_geocal", "zooming_geocal"]
EXTENDED = ["soo", "poo_geocal", "doo", "hoo_geocal", "sto_soo",
            "zooming_geocal", "hct_geocal", "lip_ucb_faithful", "pct_geocal"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "results/figures/corrected_pilot_seeds0_4")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for noise in NOISES:
        make_figure(noise, CORE, "core baselines (geometry-calibrated)",
                    args.seeds, args.output_dir / f"{noise}_core.png")
        make_figure(noise, EXTENDED, "extended baselines (geometry-calibrated)",
                    args.seeds, args.output_dir / f"{noise}_extended.png")


if __name__ == "__main__":
    main()
