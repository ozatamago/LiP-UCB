"""Plot the fully validated corrected bounded-noise comparison."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from probe_calibration_production import CALIBRATED, OUT, SUITE


def main():
    summary = json.loads((OUT / "bounded_summary.json").read_text())
    assert summary["validated_runs"] == 2520
    labels = [label for label, _, _ in CALIBRATED if label != "LiP-UCB"]
    intervals = [summary["benchmarks"][bench][label]["lip_over_method"]
                 for bench in SUITE for label in labels]
    lower = min(item["lo"] for item in intervals) / 1.25
    upper = max(item["hi"] for item in intervals) * 1.25
    fig, axes = plt.subplots(2, 4, figsize=(17, 8.5), sharey=True)
    for ax, benchmark in zip(axes.flat, SUITE):
        results = summary["benchmarks"][benchmark]
        for y, label in enumerate(labels):
            result = results[label]["lip_over_method"]
            center, lo, hi = result["ratio"], result["lo"], result["hi"]
            ax.errorbar(center, y, xerr=[[center - lo], [hi - center]],
                        fmt="o", color="#2563eb", ecolor="#334155",
                        markersize=4, markerfacecolor="white", capsize=3)
        ax.axvline(1, color="#dc2626", linestyle="--", linewidth=1)
        ax.set_xscale("log")
        ax.set_xlim(lower, upper)
        ticks = [x for x in (0.05, 0.1, 0.5, 1, 2, 5) if lower <= x <= upper]
        ax.set_xticks(ticks, labels=[f"{x:g}" for x in ticks])
        ax.set_yticks(np.arange(len(labels)), labels=labels)
        ax.set_ylim(len(labels) - 0.5, -0.5)
        ax.set_title(benchmark, fontsize=11)
        ax.grid(axis="x", alpha=0.15)
        ax.spines[["top", "right"]].set_visible(False)
    axes.flat[-1].axis("off")
    axes.flat[-1].text(
        0.0, 0.9,
        "Ratio < 1: lower regret for LiP-UCB\n"
        "Ratio > 1: lower regret for comparator\n\n"
        "Points: ratio of median cumulative regrets\n"
        "Bars: paired-seed 95% bootstrap intervals\n"
        "Intervals are not simultaneous.\n\n"
        "40 seeds per condition; T = 10,000\n"
        "Noise: {-0.1, +0.2}, probabilities {2/3, 1/3}\n"
        "Calibrated sub-Gaussian scale: 0.15",
        transform=axes.flat[-1].transAxes, va="top", fontsize=10, linespacing=1.6)
    fig.suptitle("Corrected asymmetric bounded-noise comparison", fontsize=16)
    fig.supxlabel("Median cumulative regret: LiP-UCB / comparator", fontsize=12)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95), w_pad=2, h_pad=2.5)
    for extension in ("png", "pdf"):
        fig.savefig(OUT / f"bounded_comparison.{extension}", dpi=180,
                    bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
