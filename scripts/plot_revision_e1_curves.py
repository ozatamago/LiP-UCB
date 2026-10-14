"""Plot cumulative-regret trajectories from complete E1 history blocks."""

from __future__ import annotations

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from probe_calibration_production import ALGO_SIGMA, CALIBRATED, NOISES, OUT, SUITE

METHODS = [item[0] for item in CALIBRATED]
TIMES = np.unique(np.r_[1, np.arange(25, 10001, 25)])


def read_cell(spec):
    root, benchmark, noise, label = spec
    directory = Path(root) / "raw/e1" / label.replace(" ", "_")
    histories = []
    for seed in range(40):
        matches = list(directory.glob(
            f"*_{benchmark}_{noise}_*T10000_seed{seed}.manifest.json"))
        if len(matches) != 1:
            raise ValueError(f"Missing or ambiguous history: {spec}, seed={seed}")
        metadata = json.loads(matches[0].read_text())
        assert metadata["config"]["effective_algo_sigma"] == ALGO_SIGMA[noise]
        assert metadata["config"]["noise_sigma"] == NOISES[noise]
        path = Path(str(matches[0]).replace(".manifest.json", ".csv"))
        values, wanted = [], set(TIMES.tolist())
        with path.open() as stream:
            reader = csv.reader(stream)
            header = next(reader)
            position = header.index("cumulative_regret")
            for count, row in enumerate(reader, 1):
                if count in wanted:
                    assert int(row[0]) == count
                    values.append(float(row[position]))
        assert count == 10000 and len(values) == len(TIMES)
        histories.append(values)
    array = np.asarray(histories)
    assert np.isfinite(array).all()
    return benchmark, noise, label, array


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=OUT)
    args = parser.parse_args()
    root = args.root
    rows = json.loads((root / "prod_e1.json").read_text())
    cells = {}
    for tag, label, benchmark, noise, seed, regret in rows:
        if tag == "e1":
            cells.setdefault((benchmark, noise, label), {})[seed] = regret
    complete, missing = [], []
    for noise in NOISES:
        for benchmark in SUITE:
            target = complete if all(set(cells.get((benchmark, noise, label), {}))
                                     == set(range(40)) for label in METHODS) else missing
            target.append((benchmark, noise))
    (root / "curve_coverage.json").write_text(json.dumps(
        {"complete_conditions": complete, "missing_conditions": missing}, indent=2))
    jobs = [(str(root), benchmark, noise, label)
            for benchmark, noise in complete for label in METHODS]
    results = {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for benchmark, noise, label, array in pool.map(read_cell, jobs):
            expected = [cells[benchmark, noise, label][seed] for seed in range(40)]
            np.testing.assert_allclose(array[:, -1], expected, rtol=1e-12, atol=1e-9)
            results[benchmark, noise, label] = array
    cache = {f"{bench}|{noise}|{label}": values
             for (bench, noise, label), values in results.items()}
    np.savez_compressed(root / "regret_trajectories.npz", times=TIMES, **cache)
    colors = plt.get_cmap("tab10").colors
    for noise in NOISES:
        if not all((bench, noise) in complete for bench in SUITE):
            continue
        fig, axes = plt.subplots(2, 4, figsize=(17, 8.5))
        for ax, benchmark in zip(axes.flat, SUITE):
            for index, label in enumerate(METHODS):
                values = results[benchmark, noise, label]
                q1, median, q3 = np.percentile(values, [25, 50, 75], axis=0)
                ax.plot(TIMES, median, label=label, color=colors[index],
                        linewidth=2.3 if label == "LiP-UCB" else 1.2,
                        linestyle="--" if label == "GridUCB coarse" else "-")
                ax.fill_between(TIMES, q1, q3, color=colors[index], alpha=0.10)
            ax.set_title(benchmark, fontsize=11)
            ax.set_xlim(0, 10000)
            ax.set_ylim(bottom=0)
            ax.ticklabel_format(axis="x", style="sci", scilimits=(4, 4))
            ax.grid(alpha=0.15)
            ax.spines[["top", "right"]].set_visible(False)
        axes.flat[-1].axis("off")
        handles, labels = axes.flat[0].get_legend_handles_labels()
        axes.flat[-1].legend(handles, labels, loc="upper left", frameon=False)
        axes.flat[-1].text(0.02, 0.05,
            "Lines: median over 40 seeds\nBands: interquartile range\n"
            "Each panel has its own vertical scale.",
            transform=axes.flat[-1].transAxes, fontsize=10)
        fig.suptitle(f"Cumulative regret — {noise} (sub-Gaussian scale {ALGO_SIGMA[noise]:g})",
                     fontsize=15)
        fig.supxlabel("Round t")
        fig.supylabel("Cumulative pseudo-regret")
        fig.tight_layout(rect=(0.015, 0.03, 1, 0.95))
        for extension in ("png", "pdf"):
            fig.savefig(root / f"regret_curves_{noise}.{extension}", dpi=180,
                        bbox_inches="tight")
        plt.close(fig)
    print(f"Plotted {len(complete)}/35 complete conditions; {len(missing)} missing.")


if __name__ == "__main__":
    main()
