"""Paper-format cumulative-regret curves for the 4.1 calibration trial.

Mirrors the structure of the manuscript's experiment figures (see
``scripts/plot_corrected_results.py``): cumulative regret against t, mean over
seeds with a +/-1 sd band, LiP-UCB drawn in black, legend underneath. The only
change is that each figure has two panels -- the same baselines before and
after their confidence width is rescaled -- so the two can be read against the
same LiP-UCB curve.

Only ``triangle_1d`` is covered: these are trial runs, not the paper's
results.

Usage:
    lipucb/bin/python scripts/plot_calibration_trial_curves.py [--seeds 3]
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lipucb.experiment.runner import SingleRunConfig, run_single  # noqa: E402

RAW = ROOT / "results/raw/trial_calibration"
OUT = ROOT / "results/figures/calibration_trial"
BENCH = "triangle_1d"
HORIZON = 10_000

# Observation models covered by the trial.
NOISES = [
    ("gaussian", 0.10, "Gaussian noise ($\\sigma=0.1$)"),
    ("bernoulli", 0.50, "Bernoulli noise ($\\sigma=0.5$)"),
]

# (display label, before-algorithm, after-algorithm, extra config)
CORE = [
    ("Random",  "random",       "random",        {}),
    ("GridUCB", "grid_ucb_rm",  "grid_ucb_cal",  {}),
    ("HOO",     "hoo_geocal",   "hoo_cal",       {}),
    ("Zooming", "zooming_geocal", "zooming_cal", {}),
]
EXTENDED = [
    ("HCT",    "hct_geocal", "hct_cal", {}),
    ("PCT",    "pct_geocal", "pct_cal", {}),
    ("POO",    "poo_geocal", "poo_cal", {}),
    ("StoSOO", "sto_soo",    "sto_soo_cal", {"partition": "deterministic"}),
]
LIP = "lip_ucb_faithful"

# Matplotlib default cycle colours, as the manuscript figures use.
COLOURS = {
    "Random": "#1f77b4",
    "GridUCB": "#ff7f0e",
    "HOO": "#8c564b",
    "Zooming": "#d62728",
    "HCT": "#2ca02c",
    "PCT": "#9467bd",
    "POO": "#e377c2",
    "StoSOO": "#7f7f7f",
    "LiP-UCB": "#000000",
}


def stem(algorithm, noise, sigma, seed, partition=None):
    tag = f"_asig{str(sigma).replace('.', 'p')}"
    if partition is not None:
        tag += f"_{partition[:4]}part"
    return f"{algorithm}_{BENCH}_{noise}{tag}_T{HORIZON}_seed{seed}"


def ensure_run(algorithm, noise, sigma, seed, extra):
    path = RAW / f"{stem(algorithm, noise, sigma, seed, extra.get('partition'))}.csv"
    if path.exists():
        return path
    run_single(
        SingleRunConfig(
            algorithm=algorithm, benchmark=BENCH, noise=noise, horizon=HORIZON,
            seed=seed, noise_sigma=0.1 if noise != "gaussian" else sigma,
            algo_sigma=sigma, delta=0.05, output_dir=str(RAW), **extra,
        )
    )
    return path


def load_curve(path):
    ts, regrets = [], []
    with path.open() as f:
        for row in csv.DictReader(f):
            ts.append(int(row["t"]))
            regrets.append(float(row["cumulative_regret"]))
    return np.asarray(ts), np.asarray(regrets)


def curves(algorithm, noise, sigma, seeds, extra):
    ts = None
    stack = []
    for seed in range(seeds):
        path = ensure_run(algorithm, noise, sigma, seed, extra)
        ts, regret = load_curve(path)
        stack.append(regret)
    arr = np.vstack(stack)
    return ts, arr.mean(axis=0), arr.std(axis=0, ddof=1 if seeds > 1 else 0)


def draw(ax, ts, mean, sd, label, colour, thick=False):
    ax.plot(ts, mean, color=colour, lw=2.4 if thick else 1.6, label=label,
            zorder=5 if thick else 3)
    ax.fill_between(ts, mean - sd, mean + sd, color=colour, alpha=0.18, lw=0,
                    zorder=2)


def make_figure(noise, sigma, noise_title, methods, kind, seeds):
    # Two rows: the top keeps the manuscript's full scale so magnitudes stay
    # comparable; the bottom repeats it with the y-axis cropped, because at
    # full scale the calibrated curves collapse into an unreadable band near
    # zero and the ordering against LiP-UCB -- the whole point -- is invisible.
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.2), sharex=True)
    handles_seen = {}

    lip_ts, lip_mean, lip_sd = curves(LIP, noise, sigma, seeds, {})
    finals = {}

    for col, which in enumerate(("before", "after")):
        for row in (0, 1):
            ax = axes[row][col]
            for label, before, after, extra in methods:
                algorithm = before if which == "before" else after
                use_extra = extra if which == "before" else {}
                ts, mean, sd = curves(algorithm, noise, sigma, seeds, use_extra)
                draw(ax, ts, mean, sd, label, COLOURS[label])
                handles_seen[label] = ax.lines[-1]
                finals.setdefault(which, {})[label] = mean[-1]
            draw(ax, lip_ts, lip_mean, lip_sd, "LiP-UCB", COLOURS["LiP-UCB"],
                 thick=True)
            handles_seen["LiP-UCB"] = ax.lines[-1]
            ax.set_xlim(0, HORIZON)
            ax.grid(alpha=0.25, lw=0.6)
            ax.set_axisbelow(True)

        axes[0][col].set_title(
            "Before calibration" if which == "before"
            else "After calibration (this revision)",
            fontsize=12,
        )
        axes[1][col].set_xlabel("$t$")

    # Full scale shared across the top row.
    top_max = max(max(v.values()) for v in finals.values())
    for col in (0, 1):
        axes[0][col].set_ylim(0, top_max * 1.05)
    # Detail row: twice LiP-UCB's final regret. That is exactly the band in
    # which "does this baseline beat LiP-UCB?" is decided; anything further
    # away runs off the top, which is the point of cropping.
    detail = 2.0 * lip_mean[-1]
    for col in (0, 1):
        axes[1][col].set_ylim(0, detail)
    axes[0][0].set_ylabel("Cumulative regret")
    axes[1][0].set_ylabel("Cumulative regret (detail)")
    for col in (0, 1):
        axes[1][col].annotate(
            "y-axis cropped", xy=(0.985, 0.94), xycoords="axes fraction",
            ha="right", va="top", fontsize=9, color="#52514e", style="italic",
        )

    fig.suptitle(
        f"{noise_title}, {kind} baselines, Triangle 1D, "
        f"$T={HORIZON:,}$, seeds 0--{seeds - 1} / Cumulative regret",
        fontsize=13,
    )
    order = [m[0] for m in methods] + ["LiP-UCB"]
    fig.legend(
        [handles_seen[k] for k in order],
        [f"{k} (n={seeds})" for k in order],
        loc="lower center", ncol=len(order), frameon=False, fontsize=10.5,
        bbox_to_anchor=(0.5, -0.005),
    )
    fig.tight_layout(rect=[0, 0.06, 1, 0.95])

    OUT.mkdir(parents=True, exist_ok=True)
    name = f"trial_{noise}_{kind}"
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {OUT/name}.png")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=3)
    args = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    for noise, sigma, title in NOISES:
        make_figure(noise, sigma, title, CORE, "core", args.seeds)
        make_figure(noise, sigma, title, EXTENDED, "extended", args.seeds)


if __name__ == "__main__":
    main()
