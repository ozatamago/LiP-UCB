#!/usr/bin/env python3
"""Create a notation-consistent schematic of the noiseless PS algorithm."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


LIPSCHITZ_CONSTANT = 1.2
INITIAL_QUERY = 0.4
LABEL_FONT_SIZE = 14.0
WIDE_LABEL_FONT_SIZE = 17.0


def objective(x: np.ndarray | float) -> np.ndarray | float:
    """Smooth one-dimensional objective used only for the schematic."""
    x_array = np.asarray(x)
    values = (
        0.12
        + 0.29 * np.exp(-((x_array - 0.28) / 0.23) ** 2)
        + 0.10 * np.exp(-((x_array - 0.60) / 0.18) ** 2)
        - 0.06 * x_array
    )
    return values if isinstance(x, np.ndarray) else float(values)


def upper_envelope(
    grid: np.ndarray,
    query_points: list[float],
    query_values: list[float],
) -> np.ndarray:
    """Return the PS Lipschitz upper envelope on ``grid``."""
    cones = [
        value + LIPSCHITZ_CONSTANT * np.abs(grid - point)
        for point, value in zip(query_points, query_values, strict=True)
    ]
    return np.min(np.vstack(cones), axis=0)


def generate_query_sequence(
    grid: np.ndarray,
    num_evaluations: int = 4,
) -> tuple[list[float], list[float], list[np.ndarray], list[tuple[float, float]]]:
    """Generate PS evaluations and the next-query maxima of each envelope."""
    query_points = [INITIAL_QUERY]
    query_values = [objective(INITIAL_QUERY)]
    envelopes: list[np.ndarray] = []
    envelope_maxima: list[tuple[float, float]] = []

    for _ in range(num_evaluations):
        envelope = upper_envelope(grid, query_points, query_values)
        maximizer_index = int(np.argmax(envelope))
        next_point = float(grid[maximizer_index])
        envelopes.append(envelope)
        envelope_maxima.append((next_point, float(envelope[maximizer_index])))

        if len(query_points) < num_evaluations:
            query_points.append(next_point)
            query_values.append(objective(next_point))

    return query_points, query_values, envelopes, envelope_maxima


def validate_schematic(
    grid: np.ndarray,
    function_values: np.ndarray,
    envelopes: list[np.ndarray],
    envelope_maxima: list[tuple[float, float]],
) -> None:
    """Check the mathematical relationships displayed in the figure."""
    numerical_slope = np.max(np.abs(np.gradient(function_values, grid)))
    if numerical_slope > LIPSCHITZ_CONSTANT + 1e-3:
        raise ValueError(
            f"Objective slope {numerical_slope:.4f} exceeds L={LIPSCHITZ_CONSTANT:.4f}."
        )

    for time_index, envelope in enumerate(envelopes, start=1):
        if np.min(envelope - function_values) < -1e-8:
            raise ValueError(f"Envelope hat_f_{time_index} falls below f.")
        maximizer = envelope_maxima[time_index - 1][0]
        grid_maximizer = float(grid[int(np.argmax(envelope))])
        if abs(maximizer - grid_maximizer) > 1e-12:
            raise ValueError(f"Incorrect maximizer recorded for hat_f_{time_index}.")


def build_figure(output_pdf: Path, output_png: Path, *, wide: bool = False) -> None:
    """Render the corrected PS schematic to PDF and PNG."""
    grid = np.linspace(0.0, 1.0, 20_001)
    function_values = np.asarray(objective(grid))
    query_points, query_values, envelopes, maxima = generate_query_sequence(grid)
    validate_schematic(grid, function_values, envelopes, maxima)

    plt.rcParams.update(
        {
            # Typeset every mathematical label with the same LaTeX/Latin
            # Modern fonts used by the manuscript.  Matplotlib's DejaVu
            # mathtext gives variables such as x a visibly different shape.
            "text.usetex": True,
            "text.latex.preamble": r"\usepackage{lmodern}",
            "font.family": "serif",
            "font.serif": ["Latin Modern Roman"],
            "axes.linewidth": 1.2,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
    figure_size = (8.1, 4.8) if wide else (5.4, 4.8)
    label_font_size = WIDE_LABEL_FONT_SIZE if wide else LABEL_FONT_SIZE
    fig, ax = plt.subplots(figsize=figure_size)

    for time_index, envelope in enumerate(envelopes[:-1], start=1):
        ax.plot(
            grid,
            envelope,
            color="0.58",
            linewidth=1.35,
            linestyle=(0, (1.2, 2.0)),
            zorder=1,
        )

    ax.plot(
        grid,
        envelopes[-1],
        color="black",
        linewidth=2.0,
        zorder=3,
    )
    ax.plot(
        grid,
        function_values,
        color="#08A5E5",
        linewidth=3.0,
        zorder=2,
    )

    for time_index, (maximum_x, maximum_y) in enumerate(maxima, start=1):
        ax.plot(
            maximum_x,
            maximum_y,
            marker="o",
            markersize=6.3,
            markerfacecolor="white",
            markeredgecolor="black",
            markeredgewidth=1.2,
            zorder=5,
        )
        ax.vlines(
            maximum_x,
            -0.015,
            maximum_y,
            colors="0.35",
            linewidth=0.9,
            linestyles=(0, (1.2, 1.8)),
            zorder=0,
        )

    # The initial query x_1 is supplied externally rather than obtained as an
    # envelope maximizer, so add its vertical guide separately.
    ax.vlines(
        query_points[0],
        -0.015,
        query_values[0],
        colors="0.35",
        linewidth=0.9,
        linestyles=(0, (1.2, 1.8)),
        zorder=0,
    )

    ax.scatter(
        query_points,
        query_values,
        s=50,
        facecolor="black",
        edgecolor="black",
        zorder=6,
    )

    next_query_x, next_query_upper_bound = maxima[-1]
    ax.annotate(
        r"$x_5\in\mathop{\mathrm{argmax}}_{x\in\mathcal{X}}\;\widehat f_4(x)$",
        xy=(next_query_x, next_query_upper_bound),
        xytext=(0.550, 0.730),
        textcoords="data",
        fontsize=label_font_size,
        arrowprops={
            "arrowstyle": "->",
            "linewidth": 1.0,
            "color": "black",
            "shrinkA": 2.0,
            "shrinkB": 2.0,
            "connectionstyle": "arc3,rad=0.0",
            "relpos": (0.5, 0.0),
        },
        ha="right",
        va="bottom",
        zorder=8,
    )

    maximum_label_positions = {
        1: (0.970, 1.075),
        2: (0.040, 0.855),
        3: (0.540, 0.550),
    }
    for time_index in range(1, 4):
        label_x, label_y = maximum_label_positions[time_index]
        ax.text(
            label_x,
            label_y,
            rf"$\max_{{x\in\mathcal{{X}}}}\;\widehat f_{time_index}(x)$",
            fontsize=label_font_size,
            ha="right" if time_index in (1, 3) else "left",
            va="bottom",
            zorder=7,
        )

    ax.text(
        0.800,
        0.430,
        r"$\widehat f_4(x)$",
        fontsize=label_font_size,
        ha="left",
        va="center",
        zorder=7,
    )
    ax.text(
        0.17,
        0.255,
        r"$f(x)$",
        fontsize=label_font_size,
        color="#08A5E5",
        zorder=7,
    )

    point_label_offsets = {
        1: (-0.040, -0.060),
        2: (0.040, 0.015),
        3: (0.030, -0.035),
        4: (-0.042, -0.052),
    }
    for time_index, (point, value) in enumerate(
        zip(query_points, query_values, strict=True),
        start=1,
    ):
        offset_x, offset_y = point_label_offsets[time_index]
        ax.text(
            point + offset_x,
            value + offset_y,
            rf"$f_{time_index}$",
            fontsize=label_font_size,
            ha="center",
            va="center",
            zorder=7,
        )

    interior_tick_positions = [query_points[0], query_points[3], next_query_x]
    interior_tick_labels = [r"$x_1$", r"$x_4$", r"$x_5$"]
    ordering = np.argsort(interior_tick_positions)
    ax.set_xticks(np.asarray(interior_tick_positions)[ordering])
    ax.set_xticklabels(
        np.asarray(interior_tick_labels, dtype=object)[ordering],
        fontsize=label_font_size,
    )
    ax.tick_params(axis="x", length=0, pad=8)

    endpoint_label_y = -0.035
    endpoint_labels = (
        (-0.012, endpoint_label_y, r"$0$", "right"),
        (0.012, endpoint_label_y, r"$x_3$", "left"),
        (0.988, endpoint_label_y, r"$x_2$", "right"),
        (1.012, endpoint_label_y, r"$1$", "left"),
    )
    for label_x, label_y, label, horizontal_alignment in endpoint_labels:
        ax.text(
            label_x,
            label_y,
            label,
            fontsize=label_font_size,
            ha=horizontal_alignment,
            va="top",
            zorder=7,
        )

    ax.set_yticks([])
    ax.set_xlim(-0.035, 1.080)
    ax.set_ylim(-0.07, 1.22)

    for spine in ("left", "right", "top"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_position(("data", 0.0))

    fig.tight_layout(pad=0.45)
    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    output_png.parent.mkdir(parents=True, exist_ok=True)
    metadata = {
        "Title": "Noiseless Piyavskii-Shubert schematic",
        "Author": "Anonymous",
        "Subject": "Notation-consistent illustration of four PS evaluations",
        "Keywords": "Piyavskii-Shubert, Lipschitz optimization",
    }
    fig.savefig(output_pdf, bbox_inches="tight", metadata=metadata)
    fig.savefig(output_png, dpi=240, bbox_inches="tight", metadata={"Software": "Matplotlib"})
    plt.close(fig)

    print("Evaluated queries:")
    for index, (point, value) in enumerate(
        zip(query_points, query_values, strict=True),
        start=1,
    ):
        print(f"  x_{index}={point:.5f}, f_{index}={value:.5f}")
    print(f"Next query: x_5={next_query_x:.5f}, hat_f_4(x_5)={next_query_upper_bound:.5f}")


def parse_args() -> argparse.Namespace:
    """Parse command-line output paths."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--png", type=Path, required=True)
    parser.add_argument(
        "--wide",
        action="store_true",
        help="Use a 1.5x wider layout with larger labels.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    build_figure(arguments.pdf, arguments.png, wide=arguments.wide)
