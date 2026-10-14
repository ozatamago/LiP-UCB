"""Plot cumulative regret for GG plug-in PS and faithful LiP-UCB.

The comparison uses the 20-seed E7 separation runs on ``two_peak_1d`` with
Gaussian noise sigma=1.  One figure uses K=465, which is calibrated to
T0=10,000, and marks the stored continuation beyond that window.  The second
figure uses the horizon-calibrated value K=ceil(100,000**(2/3))=2,155.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
GG_K465_DIR = ROOT / "results/raw/paper/e7_separation/gg_k465"
GG_K2155_DIR = ROOT / "results/raw/paper/e7_separation/gg_k2155"
LIP_DIR = ROOT / "results/raw/paper/e7_separation/lip_faithful"
OUT_DIR = ROOT / "results/figures/paper"
T0 = 10_000
T_MAX = 100_000

COLORS = {
    "GG (K=465)": "#D55E00",
    "GG (K=2,155)": "#D55E00",
    "LiP-UCB": "#0072B2",
}


def seed_from_path(path: Path) -> int:
    return int(path.stem.rsplit("seed", 1)[1])


def load_curves(directory: Path) -> np.ndarray:
    paths = sorted(directory.glob("*.csv"), key=seed_from_path)
    if len(paths) != 20:
        raise RuntimeError(f"Expected 20 CSV files in {directory}, found {len(paths)}")

    curves = []
    expected_t = np.arange(1, T_MAX + 1)
    for path in paths:
        frame = pd.read_csv(path, usecols=["t", "cumulative_regret"])
        t = frame["t"].to_numpy(dtype=int)
        if not np.array_equal(t, expected_t):
            raise RuntimeError(f"Unexpected time index in {path}")
        curves.append(frame["cumulative_regret"].to_numpy(dtype=float))
    return np.stack(curves)


def summarize(curves: np.ndarray, indices: np.ndarray) -> tuple[np.ndarray, ...]:
    selected = curves[:, indices]
    return (
        np.median(selected, axis=0),
        np.quantile(selected, 0.25, axis=0),
        np.quantile(selected, 0.75, axis=0),
    )


def plot_panel(
    ax: plt.Axes,
    curves_by_method: dict[str, np.ndarray],
    horizon: int,
    title: str,
) -> None:
    # Retain dense early behavior and downsample the long, smooth tail.
    indices = np.unique(
        np.concatenate(
            [
                np.arange(min(1_000, horizon)),
                np.linspace(0, horizon - 1, 1_200, dtype=int),
                np.array([horizon - 1]),
            ]
        )
    )
    t = indices + 1

    for method, curves in curves_by_method.items():
        median, q25, q75 = summarize(curves, indices)
        color = COLORS[method]
        ax.fill_between(t, q25, q75, color=color, alpha=0.18, linewidth=0)
        ax.plot(t, median, color=color, linewidth=2.2, label=method)

        endpoint = float(median[-1])
        ax.annotate(
            f"{endpoint:,.0f}",
            xy=(horizon, endpoint),
            xytext=(-5, 7 if method.startswith("LiP") else -13),
            textcoords="offset points",
            ha="right",
            va="center",
            color=color,
            fontsize=8.5,
            fontweight="semibold",
        )

    ax.set_xlim(0, horizon)
    ax.set_ylim(bottom=0)
    ax.set_title(title, loc="left", fontsize=10.5)
    ax.set_xlabel("Round $t$")
    ax.grid(axis="y", color="#B0B0B0", alpha=0.35, linewidth=0.6)
    ax.ticklabel_format(axis="both", style="sci", scilimits=(4, 4), useMathText=True)


def main() -> None:
    gg_k465 = load_curves(GG_K465_DIR)
    gg_k2155 = load_curves(GG_K2155_DIR)
    lip = load_curves(LIP_DIR)
    curves_k465 = {"GG (K=465)": gg_k465, "LiP-UCB": lip}

    plt.rcParams.update(
        {
            "font.size": 9.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.15), constrained_layout=True)

    plot_panel(
        axes[0],
        curves_k465,
        T0,
        r"(a) Calibrated window: $T_0=10^4$",
    )
    plot_panel(
        axes[1],
        curves_k465,
        T_MAX,
        r"(b) Stored continuation to $T=10^5$",
    )
    axes[0].set_ylabel(r"Cumulative regret $R_t$")
    axes[1].axvline(T0, color="#555555", linestyle="--", linewidth=1.0)
    axes[1].annotate(
        r"GG calibration horizon $T_0$",
        xy=(T0, 0),
        xytext=(7, 10),
        textcoords="offset points",
        rotation=90,
        ha="left",
        va="bottom",
        color="#555555",
        fontsize=8,
    )

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.08),
        ncol=2,
        frameon=False,
    )
    fig.text(
        0.5,
        -0.015,
        "Lines: median; shaded bands: interquartile range over 20 seeds. "
        r"Two-peak 1D, Gaussian noise $\sigma=1$.",
        ha="center",
        fontsize=8.5,
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    png_path = OUT_DIR / "gg_vs_lip_ucb_cumulative_regret_k465.png"
    pdf_path = OUT_DIR / "gg_vs_lip_ucb_cumulative_regret_k465.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(
        pdf_path,
        bbox_inches="tight",
        metadata={"Title": "", "Author": "", "Subject": "", "Keywords": ""},
    )
    plt.close(fig)

    curves_k2155 = {"GG (K=2,155)": gg_k2155, "LiP-UCB": lip}
    fig, ax = plt.subplots(figsize=(4.6, 3.25), constrained_layout=True)
    plot_panel(
        ax,
        curves_k2155,
        T_MAX,
        r"Horizon-calibrated comparison: $T=10^5$",
    )
    ax.set_ylabel(r"Cumulative regret $R_t$")
    ax.legend(loc="upper left", frameon=False)
    fig.text(
        0.5,
        -0.02,
        "Lines: median; shaded bands: interquartile range over 20 seeds. "
        r"Two-peak 1D, Gaussian noise $\sigma=1$.",
        ha="center",
        fontsize=8.5,
    )

    calibrated_png_path = (
        OUT_DIR / "gg_vs_lip_ucb_cumulative_regret_t100000_k2155.png"
    )
    calibrated_pdf_path = (
        OUT_DIR / "gg_vs_lip_ucb_cumulative_regret_t100000_k2155.pdf"
    )
    fig.savefig(calibrated_png_path, dpi=300, bbox_inches="tight")
    fig.savefig(
        calibrated_pdf_path,
        bbox_inches="tight",
        metadata={"Title": "", "Author": "", "Subject": "", "Keywords": ""},
    )
    plt.close(fig)
    print(png_path)
    print(pdf_path)
    print(calibrated_png_path)
    print(calibrated_pdf_path)


if __name__ == "__main__":
    main()
