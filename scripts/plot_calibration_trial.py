"""Dumbbell figure: baseline regret before and after the 4.1 calibration.

The data's job is "before -> after per item", so the form is a dumbbell, and
the polarity (improved / worsened) is carried by a diverging blue<->red pair.
The LiP-UCB reference line is what the figure is actually about: after
calibration the main comparators cross below it.

Source numbers: paper/manuscript_revision/calibration_trial_results.md
(triangle_1d, T=10,000, 3 seeds). These are TRIAL runs, not the paper's
results.

Usage:
    lipucb/bin/python scripts/plot_calibration_trial.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# --- palette (dataviz reference instance, light surface) -------------------
SURFACE = "#fcfcfb"
TEXT_PRIMARY = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
TEXT_MUTED = "#898781"
AXIS = "#c3c2b7"
BETTER = "#2a78d6"   # diverging cool pole
WORSE = "#e34948"    # diverging warm pole
SAME = "#898781"     # diverging neutral pole: no measurable change
NEUTRAL = "#f0efec"  # reference band fill

# (method, before, before_sd, after, after_sd)
GAUSSIAN = [
    ("StoSOO",              2705.4, 2.2,  2439.3, 4.4),
    ("POO",                  766.6, 23.5,  838.1, 19.3),
    ("HCT",                  173.2, 21.2,  252.9, 15.5),
    ("GridUCB  width+grid", 1288.4, 11.1,  205.4, 16.8),
    ("GridUCB  width only", 1288.4, 11.1,  181.5, 2.9),
    ("PCT",                  166.2, 9.1,   178.6, 19.9),
    ("Zooming",             1162.5, 2.0,   152.1, 1.8),
    ("HOO",                  752.2, 13.7,  109.3, 8.7),
]
BERNOULLI = [
    ("StoSOO",              2714.9, 2.8,  2714.9, 2.8),
    ("POO",                  974.6, 41.2, 1267.8, 6.5),
    ("PCT",                  197.5, 53.7, 1018.7, 35.3),
    ("HCT",                  119.0, 38.8,  910.5, 94.2),
    ("Zooming",             1134.5, 24.9,  735.3, 4.8),
    ("GridUCB  width+grid", 1278.0, 51.5,  715.5, 26.7),
    ("GridUCB  width only", 1278.0, 51.5,  628.2, 4.8),
    ("HOO",                  744.2, 27.5,  433.8, 27.9),
]
PANELS = [
    ("Gaussian noise  ($\\sigma$ = 0.10)", GAUSSIAN, 229.8, 8.3),
    ("Bernoulli observations  ($\\sigma$ = 0.50)", BERNOULLI, 1025.0, 30.4),
]


def draw_panel(ax, title, rows, lip_mean, lip_sd):
    ax.set_facecolor(SURFACE)
    ys = range(len(rows))

    # Region where a baseline beats LiP-UCB.
    ax.axvspan(1, lip_mean, color=NEUTRAL, zorder=0)
    ax.axvline(lip_mean, color=TEXT_PRIMARY, lw=2, zorder=3)

    for y, (name, before, before_sd, after, after_sd) in zip(ys, rows):
        # A width that is mathematically unchanged (StoSOO at sigma=0.5, where
        # the 2*sigma factor is exactly 1) must not read as "worse".
        unchanged = abs(after - before) / before < 5e-3
        colour = SAME if unchanged else (BETTER if after < before else WORSE)
        # Connector carries the direction; arrow head marks "after".
        if not unchanged:
            ax.annotate(
                "", xy=(after, y), xytext=(before, y),
                arrowprops=dict(arrowstyle="-|>", color=colour, lw=2,
                                shrinkA=4, shrinkB=0, mutation_scale=13),
                zorder=4,
            )
        ax.errorbar(before, y, xerr=before_sd, fmt="none",
                    ecolor=TEXT_MUTED, elinewidth=1, capsize=2, zorder=4)
        ax.errorbar(after, y, xerr=after_sd, fmt="none",
                    ecolor=colour, elinewidth=1, capsize=2, zorder=5)
        # Before: hollow. After: filled. Identity is never colour-alone.
        ax.plot(before, y, "o", ms=8, mfc=SURFACE, mec=TEXT_MUTED, mew=1.8,
                zorder=6)
        ax.plot(after, y, "o", ms=9, mfc=colour, mec=SURFACE, mew=2, zorder=7)

        # Offset in points, not in data units: a small before/after gap would
        # otherwise put the label on top of the arrow head.
        right = after >= before
        # Anchor past the error-bar cap so the value never sits on the whisker.
        anchor = after + after_sd if right else after - after_sd
        ax.annotate(
            f"{after:,.0f}", xy=(anchor, y),
            xytext=(11 if right else -11, 0), textcoords="offset points",
            va="center", ha="left" if right else "right",
            fontsize=9.5, color=TEXT_PRIMARY, zorder=8,
        )

    ax.set_yticks(list(ys))
    ax.set_yticklabels([r[0] for r in rows], fontsize=10, color=TEXT_SECONDARY)
    ax.set_ylim(-0.75, len(rows) - 0.25)
    ax.set_xscale("log")
    # Left margin sized so the smallest value's left-placed label clears the
    # y tick labels (HOO at 109 in the Gaussian panel).
    ax.set_xlim(58, 4600)
    ax.set_xticks([100, 200, 500, 1000, 2000, 4000])
    ax.set_xticklabels(["100", "200", "500", "1,000", "2,000", "4,000"],
                       fontsize=9.5, color=TEXT_MUTED)
    ax.set_xlabel("cumulative regret at T = 10,000  (log scale)",
                  fontsize=10, color=TEXT_SECONDARY)
    ax.set_title(title, fontsize=11.5, color=TEXT_PRIMARY, pad=30, loc="left")

    # Blended transform: x in data units, y in axes fraction, so the label
    # sits above the plot area instead of being clipped by ylim.
    blended = ax.get_xaxis_transform()
    ax.annotate(
        f"LiP-UCB  {lip_mean:,.0f}",
        xy=(lip_mean, 1.0), xytext=(0, 6), xycoords=blended,
        textcoords="offset points", ha="center", va="bottom",
        fontsize=10, color=TEXT_PRIMARY, fontweight="bold", zorder=9,
        annotation_clip=False,
    )
    ax.annotate(
        "\u2190 beats LiP-UCB", xy=(0.012, 0.012), xycoords="axes fraction",
        fontsize=9, color=TEXT_MUTED, ha="left", va="bottom", style="italic",
        zorder=8,
    )

    ax.grid(axis="x", color=AXIS, lw=0.6, alpha=0.5, zorder=1)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(length=0)


def main() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.4))
    fig.patch.set_facecolor(SURFACE)
    for ax, (title, rows, lip, lip_sd) in zip(axes, PANELS):
        draw_panel(ax, title, rows, lip, lip_sd)

    fig.suptitle(
        "Noise calibration removes LiP-UCB's lead on triangle_1d",
        fontsize=14.5, color=TEXT_PRIMARY, x=0.007, ha="left", y=0.985,
        fontweight="bold",
    )
    fig.text(
        0.007, 0.925,
        "Cumulative regret of each baseline before and after its confidence "
        "width is rescaled to the true sub-Gaussian parameter. "
        "Arrow points to the calibrated value.",
        fontsize=10, color=TEXT_SECONDARY, ha="left",
    )

    handles = [
        Line2D([], [], marker="o", ls="none", ms=8, mfc=SURFACE,
               mec=TEXT_MUTED, mew=1.8, label="before (stock width)"),
        Line2D([], [], marker="o", ls="none", ms=9, mfc=BETTER, mec=SURFACE,
               mew=2, label="after – regret decreased"),
        Line2D([], [], marker="o", ls="none", ms=9, mfc=WORSE, mec=SURFACE,
               mew=2, label="after – regret increased"),
        Line2D([], [], marker="o", ls="none", ms=9, mfc=SAME, mec=SURFACE,
               mew=2, label="after – width unchanged"),
        Line2D([], [], color=TEXT_PRIMARY, lw=2, label="LiP-UCB (calibrated)"),
    ]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.007, 0.855),
               ncol=5, frameon=False, fontsize=9.5,
               labelcolor=TEXT_SECONDARY, handletextpad=0.5, columnspacing=1.8)

    fig.text(
        0.007, 0.012,
        "Trial runs: triangle_1d only, 3 seeds, error bars ±1 SD. "
        "Not the paper's results – the production comparison covers "
        "4 benchmarks × 5 observation models × 20 seeds.",
        fontsize=8.5, color=TEXT_MUTED, ha="left",
    )

    fig.tight_layout(rect=[0, 0.035, 1, 0.845])
    out = Path("results/figures/calibration_trial")
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(out / f"calibration_trial_triangle_1d.{ext}", dpi=200,
                    facecolor=SURFACE, bbox_inches="tight")
    print(f"wrote {out}/calibration_trial_triangle_1d.png (and .pdf)")


if __name__ == "__main__":
    main()
