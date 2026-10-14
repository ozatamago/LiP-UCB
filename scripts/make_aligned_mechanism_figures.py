#!/usr/bin/env python3
"""Create aligned 2x2 mechanism figures for LiP-UCB and GG/PS.

The four panels in each figure share one plotting grid, one pair of axis
labels, and one two-column legend.  This avoids the competing alignment
systems created when four independently cropped raster frames are composed
as LaTeX subfigures.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(REPO_ROOT / "src"))

from make_gg_faithful_calibrated_figure import (  # noqa: E402
    _local_curve,
    _mean_lookup,
    run_faithful_replay,
)
from make_paper_gifs import (  # noqa: E402
    F_PLOT,
    LIP_PURE_OBS_T,
    X_PLOT,
    XSTAR,
    replay_lip_pure,
)
from lipucb.benchmarks.functions_1d import TwoPeak1D  # noqa: E402


ORANGE = "#E66100"
BLUE = "#1F77B4"
MAGENTA = "#D81B60"
RED = "#D62728"
GREEN = "#2CA02C"
GRAY = "#777777"
LIGHT_GRAY = "#999999"

OUTPUT_DIR = REPO_ROOT / "paper" / "manuscript_revision" / "figures"


plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 9.5,
        "axes.titlesize": 10.5,
        "xtick.labelsize": 9.0,
        "ytick.labelsize": 9.0,
        "legend.fontsize": 9.0,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)


def _new_grid(y_limits: tuple[float, float]) -> tuple[plt.Figure, np.ndarray]:
    """Return a common 2x2 grid with space reserved for shared labels."""

    figure, axes = plt.subplots(
        2,
        2,
        figsize=(10.8, 7.15),
        sharex=True,
        sharey=True,
    )
    figure.subplots_adjust(
        left=0.085,
        right=0.99,
        top=0.965,
        bottom=0.250,
        wspace=0.085,
        hspace=0.265,
    )
    for row, axis_row in enumerate(axes):
        for column, axis in enumerate(axis_row):
            axis.set_xlim(0.0, 1.0)
            axis.set_ylim(*y_limits)
            axis.grid(color="#D0D0D0", linewidth=0.55, alpha=0.65)
            axis.set_axisbelow(True)
            axis.tick_params(
                labelbottom=row == 1,
                labelleft=column == 0,
            )
    figure.supxlabel("$x$", x=0.5375, y=0.195, fontsize=11.0)
    return figure, axes


def _place_legend(
    figure: plt.Figure,
    handles: list[Line2D | Patch],
    labels: list[str],
    row_lengths: tuple[int, ...],
    anchor_y: float,
) -> None:
    """Place compact legend columns around a fixed central column."""

    if len(handles) != len(labels):
        raise ValueError("Legend handles and labels must match.")
    if len(handles) != sum(row_lengths):
        raise ValueError("Legend entries must match the requested row lengths.")

    columns = max(row_lengths)
    if columns != 3:
        raise ValueError("This layout expects three legend columns.")

    rows = len(row_lengths)
    offsets = [sum(row_lengths[:row]) for row in range(rows)]
    blank_handle = Line2D([], [], linestyle="", alpha=0.0)
    column_handles: list[list[Line2D | Patch]] = []
    column_labels: list[list[str]] = []
    for column in range(columns):
        handles_in_column: list[Line2D | Patch] = []
        labels_in_column: list[str] = []
        for row in range(rows):
            if column < row_lengths[row]:
                index = offsets[row] + column
                handles_in_column.append(handles[index])
                labels_in_column.append(labels[index])
            else:
                handles_in_column.append(blank_handle)
                labels_in_column.append(" ")
        column_handles.append(handles_in_column)
        column_labels.append(labels_in_column)

    font_size = 12.0
    row_spacing = 0.58
    column_spacing = 1.16
    common = {
        "ncols": 1,
        "borderaxespad": 0.0,
        "borderpad": 0.0,
        "frameon": False,
        "handlelength": 2.4,
        "handletextpad": 0.65,
        "labelspacing": row_spacing,
        "fontsize": font_size,
        "alignment": "left",
    }

    # Fix the middle column at the visual center of the grid.  Then place the
    # side columns at one row-gap from its edges, so horizontal and vertical
    # whitespace use the same typographic unit.
    center_x = 0.5375
    middle = figure.legend(
        column_handles[1],
        column_labels[1],
        loc="lower center",
        bbox_to_anchor=(center_x, anchor_y),
        **common,
    )
    middle._legend_box.align = "left"
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    middle_box = middle.get_window_extent(renderer=renderer)
    gap_pixels = column_spacing * font_size * figure.dpi / 72.0
    figure_left = figure.bbox.x0
    figure_width = figure.bbox.width
    left_anchor = (middle_box.x0 - gap_pixels - figure_left) / figure_width
    right_anchor = (middle_box.x1 + gap_pixels - figure_left) / figure_width

    left = figure.legend(
        column_handles[0],
        column_labels[0],
        loc="lower right",
        bbox_to_anchor=(left_anchor, anchor_y),
        **common,
    )
    right = figure.legend(
        column_handles[2],
        column_labels[2],
        loc="lower left",
        bbox_to_anchor=(right_anchor, anchor_y),
        **common,
    )
    left._legend_box.align = "left"
    right._legend_box.align = "left"


def create_lip_figure(output_path: Path) -> None:
    """Create the aligned LiP-UCB four-frame figure."""

    grid, snapshots, marked = replay_lip_pure()
    snapshots_by_t = {snapshot[0]: snapshot for snapshot in snapshots}
    selected_times = (12, 44, 150, 400)
    panel_labels = ("a", "b", "c", "d")

    figure, axes = _new_grid((0.15, 1.06))
    figure.supylabel("reward / upper bound", x=0.025, fontsize=11.0)

    for axis, panel_label, time in zip(
        axes.flat, panel_labels, selected_times, strict=True
    ):
        _, envelope, observations = snapshots_by_t[time]
        envelope_plot = np.interp(X_PLOT, grid, envelope)
        axis.fill_between(
            X_PLOT,
            F_PLOT,
            envelope_plot,
            color=LIGHT_GRAY,
            alpha=0.16,
            linewidth=0.0,
            zorder=1,
        )
        axis.plot(X_PLOT, F_PLOT, color="black", linewidth=1.8, zorder=3)
        axis.plot(X_PLOT, envelope_plot, color=ORANGE, linewidth=2.1, zorder=4)

        observation_x = np.asarray([item[0] for item in observations])
        observation_y = np.asarray([item[1] for item in observations])
        axis.scatter(
            observation_x,
            observation_y,
            s=13,
            facecolor=GRAY,
            edgecolor="black",
            linewidth=0.25,
            alpha=0.80,
            zorder=6,
        )
        if time >= LIP_PURE_OBS_T:
            axis.scatter(
                [marked[0]],
                [marked[1]],
                s=65,
                facecolor=MAGENTA,
                edgecolor="black",
                linewidth=0.7,
                zorder=8,
            )
        axis.axvline(
            XSTAR,
            color="black",
            linestyle=":",
            linewidth=1.1,
            alpha=0.80,
            zorder=2,
        )
        axis.set_title(f"({panel_label})  $t={time}$", loc="left", pad=9.0)

    handles: list[Line2D | Patch] = [
        Line2D([], [], color=ORANGE, linewidth=2.1),
        Line2D([], [], marker="o", linestyle="", markersize=5.0,
               markerfacecolor=GRAY, markeredgecolor="black",
               markeredgewidth=0.35),
        Line2D([], [], color="black", linewidth=1.8),
        Line2D([], [], marker="o", linestyle="", markersize=7.0,
               markerfacecolor=MAGENTA, markeredgecolor="black",
               markeredgewidth=0.55),
        Patch(facecolor=LIGHT_GRAY, alpha=0.25, edgecolor="none"),
        Line2D([], [], color="black", linestyle=":", linewidth=1.1),
    ]
    labels = [
        "upper bound",
        "true $f$",
        "noisy observation",
        "lucky suboptimal observation",
        "upper-bound gap",
        "true optimum $x^\\star$",
    ]
    legend_order = (0, 2, 1, 3, 4, 5)
    handles = [handles[index] for index in legend_order]
    labels = [labels[index] for index in legend_order]
    _place_legend(
        figure,
        handles,
        labels,
        row_lengths=(3, 3),
        anchor_y=0.100,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(
        output_path,
        bbox_inches=None,
        facecolor="white",
        metadata={"Title": "", "Author": "", "Subject": ""},
    )
    plt.close(figure)


def create_gg_figure(output_path: Path) -> None:
    """Create the aligned theorem-calibrated GG/PS four-frame figure."""

    horizon = 10_000
    batch_size = 465
    snapshots = run_faithful_replay(
        horizon=horizon,
        batch_size=batch_size,
        noise_sigma=1.0,
        seed=0,
    )
    snapshots_by_q = {snapshot.q: snapshot for snapshot in snapshots}
    selected_q = (2, 4, 6, 7)
    panel_labels = ("a", "b", "c", "d")
    benchmark = TwoPeak1D()
    grid = np.linspace(0.0, 1.0, 2001)
    truth = np.asarray([benchmark.evaluate([x]) for x in grid])

    figure, axes = _new_grid((0.43, 1.17))
    figure.supylabel("reward / upper bound", x=0.025, fontsize=11.0)

    for axis, panel_label, q in zip(
        axes.flat, panel_labels, selected_q, strict=True
    ):
        snapshot = snapshots_by_q[q]
        means = _mean_lookup(snapshot)
        best_mean = float(np.max(snapshot.means))
        latest_index = int(
            np.argmin(np.abs(snapshot.points - snapshot.latest_x))
        )

        axis.plot(grid, truth, color="black", linewidth=1.8, zorder=3)
        for candidate in snapshot.candidates:
            local_x, local_y = _local_curve(
                candidate,
                means,
                benchmark.lipschitz_constant,
            )
            local_truth = np.asarray(
                [benchmark.evaluate([x]) for x in local_x]
            )
            axis.fill_between(
                local_x,
                local_y,
                local_truth,
                where=local_y < local_truth,
                color=MAGENTA,
                alpha=0.16,
                linewidth=0.0,
                interpolate=True,
                zorder=1,
            )
            axis.plot(
                local_x,
                local_y,
                color=ORANGE,
                linewidth=2.1,
                zorder=4,
            )
        axis.axhline(
            best_mean,
            color=RED,
            linestyle="--",
            linewidth=1.4,
            zorder=2,
        )
        axis.axvline(
            benchmark.optimum[0],
            color="black",
            linestyle=":",
            linewidth=1.1,
            alpha=0.80,
            zorder=2,
        )
        axis.scatter(
            snapshot.points,
            snapshot.means,
            s=30,
            facecolor=BLUE,
            edgecolor="black",
            linewidth=0.45,
            zorder=6,
        )
        axis.scatter(
            [snapshot.points[latest_index]],
            [snapshot.means[latest_index]],
            s=76,
            facecolor=BLUE,
            edgecolor="black",
            linewidth=0.9,
            zorder=7,
        )

        if snapshot.candidates:
            axis.scatter(
                [candidate.x for candidate in snapshot.candidates],
                [candidate.score for candidate in snapshot.candidates],
                marker="^",
                s=55,
                facecolor=GREEN,
                edgecolor=GREEN,
                linewidth=0.6,
                zorder=8,
            )
        if snapshot.rejected_candidates:
            axis.scatter(
                [candidate.x for candidate in snapshot.rejected_candidates],
                [
                    candidate.score
                    for candidate in snapshot.rejected_candidates
                ],
                marker="x",
                s=44,
                color=GRAY,
                linewidth=1.35,
                zorder=8,
            )

        axis.set_title(
            f"({panel_label})  $q={snapshot.q}$, $n={snapshot.n}$",
            loc="left",
            pad=9.0,
        )

    handles: list[Line2D | Patch] = [
        Line2D([], [], color=ORANGE, linewidth=2.1),
        Line2D([], [], color="black", linestyle=":", linewidth=1.1),
        Line2D([], [], color="black", linewidth=1.8),
        Patch(facecolor=MAGENTA, alpha=0.20, edgecolor="none"),
        Line2D([], [], marker="o", linestyle="", markersize=5.2,
               markerfacecolor=BLUE, markeredgecolor="black",
               markeredgewidth=0.4),
        Line2D([], [], marker="^", linestyle="", markersize=6.5,
               markerfacecolor=GREEN, markeredgecolor=GREEN),
        Line2D([], [], color=RED, linestyle="--", linewidth=1.4),
        Line2D([], [], marker="x", linestyle="", markersize=6.0,
               markeredgewidth=1.3, color=GRAY),
    ]
    labels = [
        "interval-local curve $U_I$",
        "true $f$",
        "empirical mean",
        "best empirical mean",
        "true optimum $x^\\star$",
        "coverage violation",
        "stored candidate",
        "rejected candidate",
    ]
    legend_order = (0, 2, 4, 6, 1, 3, 5, 7)
    handles = [handles[index] for index in legend_order]
    labels = [labels[index] for index in legend_order]
    _place_legend(
        figure,
        handles,
        labels,
        row_lengths=(3, 3, 2),
        anchor_y=0.060,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(
        output_path,
        bbox_inches=None,
        facecolor="white",
        metadata={"Title": "", "Author": "", "Subject": ""},
    )
    plt.close(figure)


def main() -> None:
    create_lip_figure(OUTPUT_DIR / "lip_ucb_mechanism_aligned_grid.pdf")
    create_gg_figure(OUTPUT_DIR / "gg_faithful_mechanism_aligned_grid.pdf")
    print("Created aligned LiP-UCB and GG/PS mechanism figures.")


if __name__ == "__main__":
    main()
