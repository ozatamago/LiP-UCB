#!/usr/bin/env python3
"""Cumulative regret: LiP-UCB against the two valid no-propagation rules.

The whole difference here is 1-8%, on curves that rise to ~550. Overlaid at
full scale the three curves are one line, so the figure would show nothing --
the honest form is two rows on one x-axis:

  row 1  cumulative regret against t, so the magnitudes are on record;
  row 2  the SAME data as a ratio to LiP-UCB, indexed to a common base of 1,
         which is where the 1-8% lives.

A ratio panel rather than a second y-axis: two scales on one plot is the
chart mistake this data invites.

The two rules separate two different things, and the figure exists to show
that separation:

  cone_truncated  keeps the reference bound and cuts it off at the cell
                  boundary -> the gap to LiP-UCB is the value of propagation
                  OUTSIDE the cell;
  flat            also drops the cone's shape inside the cell (charging the
                  Lipschitz step at r_m) -> its extra gap is the value of the
                  cone's shape WITHIN a cell.

Usage:
    lipucb/bin/python scripts/make_variant_c_figure.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results/raw/variant_c_curves"
OUT = ROOT / "paper/manuscript_revision/figures"

BENCHMARKS = (("triangle_1d", "Triangle 1D"), ("two_peak_1d", "Two-peak 1D"))
HORIZONS = (1_000, 3_000, 10_000, 30_000)
CURVE_T = 30_000
SEEDS = 3
PINNED_GRID = 2049

# LiP-UCB is the reference every other curve is measured against, so it keeps
# the manuscript's emphasis black rather than a categorical slot. The two
# ablations take categorical slots 1 and 2 (validated: CVD dE 24.7).
REFERENCE = ("lip_ucb_faithful", "cone_truncated")
ARMS = [
    (REFERENCE, "LiP-UCB (reference)", "#0b0b0b", 2.4, "-"),
    (("lip_ucb_no_propagation", "cone_truncated"),
     "no propagation, cone truncated at the cell", "#2a78d6", 1.8, "-"),
    (("lip_ucb_no_propagation", "flat"),
     "no propagation, flat local index", "#eb6834", 1.8, (0, (5, 1.6))),
]

GRID = "#d8d7d2"
INK = "#0b0b0b"
MUTED = "#52514e"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "pdf.fonttype": 42,
})


def load(path):
    ts, regrets = [], []
    with path.open() as f:
        for row in csv.DictReader(f):
            ts.append(int(row["t"]))
            regrets.append(float(row["cumulative_regret"]))
    return np.asarray(ts), np.asarray(regrets)


def stack(algo, local_index, bench, horizon):
    ts, rows = None, []
    for seed in range(SEEDS):
        matches = sorted(RAW.glob(
            f"{algo}_{bench}_gaussian*_T{horizon}_seed{seed}.csv"))
        wanted = [
            p for p in matches
            if (f"li{local_index}" in p.name) == (local_index != "cone_truncated")
        ]
        if not wanted:
            raise FileNotFoundError(
                f"{algo}/{local_index}/{bench}/T={horizon}/seed={seed}")
        ts, regret = load(wanted[0])
        rows.append(regret)
    return ts, np.vstack(rows)


def main() -> int:
    if not RAW.exists():
        print(f"no runs in {RAW}; run scratchpad/curves_c.py first")
        return 1

    # sharey per row: the two benchmarks reach nearly the same regret (534 vs
    # 540), so separate y-axes would invite a false comparison of panel
    # heights.
    fig, axes = plt.subplots(
        2, 2, figsize=(10.6, 6.4), sharex="col", sharey="row",
        gridspec_kw={"height_ratios": [1.45, 1.0]},
    )

    for col, (bench, title) in enumerate(BENCHMARKS):
        top, bottom = axes[0][col], axes[1][col]
        ref_ts, ref = stack(*REFERENCE, bench, CURVE_T)
        ref_mean = ref.mean(axis=0)

        for (algo, local_index), _label, colour, width, dashes in ARMS:
            ts, rows = stack(algo, local_index, bench, CURVE_T)
            mean, sd = rows.mean(axis=0), rows.std(axis=0, ddof=1)
            top.plot(ts, mean, color=colour, lw=width, ls=dashes,
                     solid_capstyle="round", zorder=4)
            top.fill_between(ts, mean - sd, mean + sd, color=colour,
                             alpha=0.14, lw=0, zorder=2)
            # Ratio to the reference. Skip the opening rounds: the
            # denominator is then a handful of rounds, so the ratio is noise,
            # and its excursion would set the panel's scale.
            start = 500
            bottom.plot(ts[start:], (mean / ref_mean)[start:], color=colour,
                        lw=width, ls=dashes, solid_capstyle="round", zorder=4)

        bottom.axhline(1.0, color=INK, lw=1.0, zorder=3)
        for axis in (top, bottom):
            axis.set_xlim(0, CURVE_T)
            axis.grid(color=GRID, lw=0.6)
            axis.set_axisbelow(True)
            for side in ("top", "right"):
                axis.spines[side].set_visible(False)
        top.set_title(f"{title}", fontsize=10.5)
        bottom.set_xlabel("round $t$")
        bottom.set_ylim(0.97, 1.16)

        # Final ratios as direct labels: three curves, so name them in place
        # rather than making the reader match colours in the legend.
        for (algo, local_index), _l, colour, _w, _d in ARMS[1:]:
            _, rows = stack(algo, local_index, bench, CURVE_T)
            final = rows.mean(axis=0)[-1] / ref_mean[-1]
            bottom.annotate(
                f"{final:.2f}×", xy=(CURVE_T, final),
                xytext=(-2, 6 if local_index == "flat" else -12),
                textcoords="offset points", ha="right", fontsize=9.5,
                color=colour, fontweight="bold",
            )

    axes[0][0].set_ylabel("cumulative regret $R_t$")
    axes[1][0].set_ylabel("$R_t$ / LiP-UCB")
    axes[1][0].annotate(
        "from $t=500$; earlier the denominator is a handful of rounds",
        xy=(0.03, 0.06), xycoords="axes fraction", fontsize=8.5, color=MUTED,
        style="italic",
    )
    for col in (0, 1):
        axes[0][col].annotate(
            "mean of 3 seeds, band $\\pm$1 sd", xy=(0.03, 0.95),
            xycoords="axes fraction", va="top", fontsize=9, color=MUTED,
            style="italic",
        )

    handles = [
        Line2D([], [], color=colour, lw=width, ls=dashes, label=label)
        for _key, label, colour, width, dashes in ARMS
    ]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, -0.015), fontsize=9.5)
    fig.suptitle(
        "Removing the propagated cone costs 1–8%, and the part that leaves the "
        "cell costs almost nothing\n"
        f"$T={CURVE_T:,}$, Gaussian noise $\\sigma=0.1$, $\\delta=0.05$, "
        f"argmax grid pinned at $q={PINNED_GRID}$, random tie-break",
        fontsize=11.5, y=0.985,
    )
    fig.tight_layout(rect=[0, 0.055, 1, 0.925])

    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"variant_c_regret.{ext}", dpi=200,
                    bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {OUT / 'variant_c_regret.png'}")

    # The table the figure summarises, so figure and numbers cannot disagree.
    print(f"\n{'benchmark':12s} {'T':>6s} {'LiP-UCB':>9s} "
          f"{'cone-trunc':>11s} {'flat':>9s}   ratios")
    for bench, _title in BENCHMARKS:
        for horizon in HORIZONS:
            finals = {}
            for (algo, local_index), _l, _c, _w, _d in ARMS:
                _, rows = stack(algo, local_index, bench, horizon)
                finals[local_index if algo.endswith("propagation") else "ref"] = (
                    rows[:, -1].mean()
                )
            print(f"{bench:12s} {horizon:6d} {finals['ref']:9.1f} "
                  f"{finals['cone_truncated']:11.1f} {finals['flat']:9.1f}   "
                  f"{finals['cone_truncated']/finals['ref']:.2f}× / "
                  f"{finals['flat']/finals['ref']:.2f}×")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
