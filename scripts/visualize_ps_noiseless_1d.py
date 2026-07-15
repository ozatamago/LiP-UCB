"""Create paper-ready illustrations of noiseless one-dimensional PS search."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np


@dataclass(frozen=True)
class PSStep:
    points: np.ndarray
    values: np.ndarray
    envelope: np.ndarray
    next_point: float
    next_upper: float


def objective(x: np.ndarray) -> np.ndarray:
    """Smooth noiseless objective on [0, 1]."""
    left_peak = 0.48 * np.exp(-((x - 0.27) / 0.09) ** 2)
    right_shoulder = 0.20 * np.exp(-((x - 0.61) / 0.10) ** 2)
    return 0.24 + left_peak + right_shoulder - 0.16 * x


def upper_envelope(
    x_grid: np.ndarray,
    points: np.ndarray,
    values: np.ndarray,
    lipschitz: float,
) -> np.ndarray:
    cones = values[:, None] + lipschitz * np.abs(x_grid[None, :] - points[:, None])
    return np.min(cones, axis=0)


def select_next_point(
    x_grid: np.ndarray,
    envelope: np.ndarray,
    sampled_points: np.ndarray,
) -> tuple[float, float]:
    available = np.ones(x_grid.shape, dtype=bool)
    for point in sampled_points:
        available &= ~np.isclose(x_grid, point, atol=1.0e-8)
    candidates = np.flatnonzero(available)
    index = candidates[np.argmax(envelope[candidates])]
    return float(x_grid[index]), float(envelope[index])


def run_ps(
    x_grid: np.ndarray,
    initial_point: float,
    horizon: int,
    lipschitz: float,
) -> list[PSStep]:
    points = [initial_point]
    values = [float(objective(np.array([initial_point]))[0])]
    history: list[PSStep] = []

    for _ in range(horizon):
        point_array = np.asarray(points, dtype=float)
        value_array = np.asarray(values, dtype=float)
        envelope = upper_envelope(x_grid, point_array, value_array, lipschitz)
        next_point, next_upper = select_next_point(x_grid, envelope, point_array)
        history.append(
            PSStep(
                points=point_array.copy(),
                values=value_array.copy(),
                envelope=envelope.copy(),
                next_point=next_point,
                next_upper=next_upper,
            )
        )
        points.append(next_point)
        values.append(float(objective(np.array([next_point]))[0]))

    return history


def annotate_observations(ax: plt.Axes, step: PSStep) -> None:
    for index, (point, value) in enumerate(zip(step.points, step.values, strict=True), start=1):
        if point < 0.03:
            horizontal_alignment = "left"
            x_offset = 5
        elif point > 0.97:
            horizontal_alignment = "right"
            x_offset = -5
        else:
            horizontal_alignment = "center"
            x_offset = 0
        ax.annotate(
            f"$x_{index}$",
            xy=(point, value),
            xytext=(x_offset, -21),
            textcoords="offset points",
            ha=horizontal_alignment,
            va="top",
            fontsize=12,
            annotation_clip=False,
        )


def draw_step(
    ax: plt.Axes,
    x_grid: np.ndarray,
    step: PSStep,
    step_number: int,
    previous_envelope: np.ndarray | None = None,
) -> None:
    ax.plot(x_grid, objective(x_grid), color="#009EDE", linewidth=2.8, label="$f(x)$")
    if previous_envelope is not None:
        ax.plot(
            x_grid,
            previous_envelope,
            color="#888888",
            linewidth=2.0,
            linestyle="--",
            label=f"$\\hat f_{{{step_number - 1}}}(x)$",
        )
    ax.plot(
        x_grid,
        step.envelope,
        color="#E66100",
        linewidth=2.8,
        label=f"$\\hat f_{{{step_number}}}(x)$",
    )
    ax.scatter(
        step.points,
        step.values,
        s=55,
        color="black",
        edgecolor="white",
        linewidth=0.7,
        zorder=5,
        label="exact observations",
    )
    ax.scatter(
        [step.next_point],
        [step.next_upper],
        s=115,
        marker="D",
        facecolor="white",
        edgecolor="#CC3311",
        linewidth=2.2,
        zorder=6,
        label=f"next query $x_{{{step_number + 1}}}$",
    )
    ax.axvline(
        step.next_point,
        color="#CC3311",
        linewidth=1.2,
        linestyle=":",
        alpha=0.75,
    )
    if step.next_point < 0.12:
        annotation_offset = (10, 12)
        annotation_alignment = "left"
    elif step.next_point > 0.88:
        annotation_offset = (-10, 12)
        annotation_alignment = "right"
    else:
        annotation_offset = (8, 12)
        annotation_alignment = "left"
    ax.annotate(
        f"$x_{{{step_number + 1}}}\\in\\arg\\max_x\\hat f_{{{step_number}}}(x)$",
        xy=(step.next_point, step.next_upper),
        xytext=annotation_offset,
        textcoords="offset points",
        fontsize=12,
        color="#8C1D0B",
        ha=annotation_alignment,
        annotation_clip=False,
    )
    annotate_observations(ax, step)
    ax.set_xlim(0.0, 1.0)
    y_max = max(float(np.max(step.envelope)), step.next_upper)
    ax.set_ylim(0.05, y_max + 0.16)
    ax.set_xlabel("$x$")
    ax.grid(True, alpha=0.2)


def create_progression(
    x_grid: np.ndarray,
    history: list[PSStep],
    output_stem: Path,
) -> None:
    selected_steps = [1, 2, 4, 5]
    fig, axes = plt.subplots(2, 2, figsize=(14.2, 9.4), sharex=True)

    for panel_index, (ax, step_number) in enumerate(
        zip(axes.flat, selected_steps, strict=True)
    ):
        previous = history[step_number - 2].envelope if step_number == 5 else None
        draw_step(ax, x_grid, history[step_number - 1], step_number, previous)
        panel_label = chr(ord("a") + panel_index)
        ax.set_title(f"({panel_label}) Noiseless PS after $t={step_number}$ observations", pad=10)

    axes[0, 0].set_ylabel("reward / upper bound")
    axes[1, 0].set_ylabel("reward / upper bound")
    handles, labels = axes[1, 1].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="lower center",
        ncol=5,
        frameon=False,
        fontsize=12,
        bbox_to_anchor=(0.5, 0.005),
    )
    fig.suptitle(
        "Noiseless Piyavskii--Shubert surrogate maximization",
        fontsize=18,
        y=0.995,
    )
    fig.tight_layout(rect=(0, 0.07, 1, 0.97))
    fig.savefig(output_stem.with_name(f"{output_stem.name}_progression.png"), dpi=240)
    fig.savefig(output_stem.with_name(f"{output_stem.name}_progression.pdf"))
    plt.close(fig)


def create_update_panel(
    x_grid: np.ndarray,
    history: list[PSStep],
    output_stem: Path,
) -> None:
    before = history[3]
    after = history[4]
    x5 = before.next_point
    y5 = float(objective(np.array([x5]))[0])

    fig, ax = plt.subplots(figsize=(10.2, 5.8))
    ax.plot(x_grid, objective(x_grid), color="#009EDE", linewidth=3.0, label="$f(x)$")
    ax.plot(
        x_grid,
        before.envelope,
        color="#777777",
        linewidth=2.4,
        linestyle="--",
        label="$\\hat f_4(x)$ before observing $x_5$",
    )
    ax.plot(
        x_grid,
        after.envelope,
        color="#E66100",
        linewidth=3.0,
        label="$\\hat f_5(x)$ after observing $y_5=f(x_5)$",
    )
    ax.scatter(
        before.points,
        before.values,
        s=60,
        color="black",
        edgecolor="white",
        linewidth=0.7,
        zorder=5,
        label="$y_i=f(x_i),\\ i\\leq4$",
    )
    ax.scatter(
        [x5],
        [before.next_upper],
        s=125,
        marker="D",
        facecolor="white",
        edgecolor="#CC3311",
        linewidth=2.2,
        zorder=6,
        label="$x_5\\in\\arg\\max_x\\hat f_4(x)$",
    )
    ax.scatter(
        [x5],
        [y5],
        s=80,
        color="#CC3311",
        edgecolor="white",
        linewidth=0.8,
        zorder=7,
        label="$y_5=f(x_5)$",
    )
    ax.vlines(
        x5,
        y5,
        before.next_upper,
        color="#CC3311",
        linewidth=1.5,
        linestyle=":",
    )
    ax.annotate(
        "surrogate tightened\nby the fifth exact observation",
        xy=(x5, y5),
        xytext=(45, 35),
        textcoords="offset points",
        arrowprops={"arrowstyle": "->", "color": "#8C1D0B"},
        fontsize=12,
        color="#8C1D0B",
    )
    annotate_observations(ax, after)
    ax.set(
        xlim=(0.0, 1.0),
        ylim=(0.05, 1.85),
        xlabel="$x$",
        ylabel="reward / upper bound",
        title="Noiseless PS update from $\\hat f_4$ to $\\hat f_5$",
    )
    ax.grid(True, alpha=0.2)
    ax.legend(loc="upper right", fontsize=11, framealpha=0.95)
    fig.tight_layout()
    fig.savefig(output_stem.with_name(f"{output_stem.name}_f4_f5.png"), dpi=240)
    fig.savefig(output_stem.with_name(f"{output_stem.name}_f4_f5.pdf"))
    plt.close(fig)


def create_complete_illustration(
    x_grid: np.ndarray,
    history: list[PSStep],
    lipschitz: float,
    output_stem: Path,
) -> None:
    """Draw the complete noiseless PS history through the sixth query."""
    before = history[3]
    after = history[4]
    x5 = before.next_point
    y5 = float(objective(np.array([x5]))[0])
    x6 = after.next_point

    fig, ax = plt.subplots(figsize=(13.2, 8.2))
    true_values = objective(x_grid)

    # Show the five Lipschitz cones whose pointwise minimum forms f_hat_5.
    for index, (point, value) in enumerate(
        zip(after.points, after.values, strict=True),
        start=1,
    ):
        cone = value + lipschitz * np.abs(x_grid - point)
        ax.plot(
            x_grid,
            cone,
            color="#B8B8B8",
            linewidth=1.0,
            alpha=0.34,
            zorder=1,
            label="individual Lipschitz cones" if index == 1 else None,
        )

    # Retain the previous envelopes so the sequential maximizers are explicit.
    for step_number in (1, 2, 3):
        step = history[step_number - 1]
        ax.plot(
            x_grid,
            step.envelope,
            color="#999999",
            linewidth=1.25,
            linestyle=":",
            alpha=0.58,
            zorder=2,
            label="earlier PS envelopes" if step_number == 1 else None,
        )

    ax.plot(
        x_grid,
        before.envelope,
        color="#666666",
        linewidth=2.3,
        linestyle="--",
        zorder=3,
        label="$\\hat f_4(x)$",
    )
    ax.plot(
        x_grid,
        after.envelope,
        color="#E66100",
        linewidth=3.2,
        zorder=4,
        label="$\\hat f_5(x)$",
    )
    ax.plot(
        x_grid,
        true_values,
        color="#009EDE",
        linewidth=3.3,
        zorder=5,
        label="$f(x)$",
    )

    # Mark the maxima that generated x_2, ..., x_6.
    display_y_max = 2.65
    for step_number, step in enumerate(history, start=1):
        is_current = step_number == 5
        edge_color = "#CC3311" if is_current else "#333333"
        marker_size = 105 if is_current else 62
        ax.scatter(
            [step.next_point],
            [step.next_upper],
            s=marker_size,
            marker="D" if is_current else "o",
            facecolor="white",
            edgecolor=edge_color,
            linewidth=2.0 if is_current else 1.2,
            zorder=9,
            label="$x_6\\in\\arg\\max_x\\hat f_5(x)$" if is_current else None,
        )
        if not is_current and step.next_upper <= display_y_max:
            annotation_positions = {
                1: (-16, 18, "right"),
                2: (16, 18, "left"),
                3: (16, 18, "left"),
                4: (-18, 18, "right"),
            }
            x_offset, y_offset, horizontal_alignment = annotation_positions[step_number]
            ax.annotate(
                f"$\\max_x\\,\\hat f_{step_number}(x)$",
                xy=(step.next_point, step.next_upper),
                xytext=(x_offset, y_offset),
                textcoords="offset points",
                ha=horizontal_alignment,
                va="bottom",
                fontsize=13,
                color=edge_color,
                annotation_clip=False,
            )
        elif not is_current:
            clipped_y = display_y_max - 0.03
            ax.scatter(
                [step.next_point],
                [clipped_y],
                s=70,
                marker="^",
                facecolor="white",
                edgecolor="#333333",
                linewidth=1.3,
                zorder=9,
            )
            ax.annotate(
                f"$\\max_x\\,\\hat f_{step_number}(x)={step.next_upper:.2f}$"
                "\n(above displayed range)",
                xy=(step.next_point, clipped_y),
                xytext=(-12, -8),
                textcoords="offset points",
                ha="right",
                va="top",
                fontsize=11,
                color="#333333",
            )

    # Exact noiseless observations y_i=f(x_i), including the fifth update.
    ax.scatter(
        before.points,
        before.values,
        s=72,
        color="black",
        edgecolor="white",
        linewidth=0.8,
        zorder=10,
        label="$y_i=f(x_i),\\ i=1,\\ldots,4$",
    )
    ax.scatter(
        [x5],
        [y5],
        s=92,
        color="#CC3311",
        edgecolor="white",
        linewidth=0.9,
        zorder=11,
        label="$y_5=f(x_5)$",
    )

    all_points = after.points
    all_values = after.values
    for index, (point, value) in enumerate(
        zip(all_points, all_values, strict=True),
        start=1,
    ):
        color = "#8C1D0B" if index == 5 else "black"
        if point < 0.05:
            xytext = (9, -15)
            alignment = "left"
        elif point > 0.95:
            xytext = (-9, -15)
            alignment = "right"
        else:
            xytext = (0, -24)
            alignment = "center"
        ax.annotate(
            f"$y_{index}$",
            xy=(point, value),
            xytext=xytext,
            textcoords="offset points",
            ha=alignment,
            va="top",
            fontsize=13,
            color=color,
            annotation_clip=False,
        )

    # Vertical guides and x labels reproduce the sequential construction.
    axis_transform = ax.get_xaxis_transform()
    for index, point in enumerate(all_points, start=1):
        color = "#CC3311" if index == 5 else "#777777"
        ax.axvline(point, color=color, linewidth=1.0, linestyle=":", alpha=0.65, zorder=0)
        horizontal_alignment = "left" if point < 0.04 else "right" if point > 0.96 else "center"
        x_offset = 5 if point < 0.04 else -5 if point > 0.96 else 0
        ax.annotate(
            f"$x_{index}$",
            xy=(point, 0.0),
            xycoords=axis_transform,
            xytext=(x_offset, -28),
            textcoords="offset points",
            ha=horizontal_alignment,
            va="top",
            fontsize=13,
            color=color,
            annotation_clip=False,
        )

    ax.axvline(x6, color="#CC3311", linewidth=1.5, linestyle=":", alpha=0.8, zorder=0)
    ax.annotate(
        "$x_6$",
        xy=(x6, 0.0),
        xycoords=axis_transform,
        xytext=(0, -28),
        textcoords="offset points",
        ha="center",
        va="top",
        fontsize=13,
        color="#8C1D0B",
        annotation_clip=False,
    )

    ax.annotate(
        "$x_5\\in\\arg\\max_x\\hat f_4(x)$",
        xy=(x5, before.next_upper),
        xytext=(0.35, 2.34),
        textcoords="data",
        arrowprops={"arrowstyle": "->", "color": "#8C1D0B", "linewidth": 1.3},
        fontsize=13,
        color="#8C1D0B",
    )
    ax.annotate(
        "exact fifth observation tightens the envelope",
        xy=(x5, y5),
        xytext=(0.43, 2.02),
        textcoords="data",
        arrowprops={"arrowstyle": "->", "color": "#8C1D0B", "linewidth": 1.3},
        fontsize=12,
        color="#8C1D0B",
    )
    envelope_label_x = 0.80
    envelope_label_y = float(np.interp(envelope_label_x, x_grid, after.envelope))
    ax.annotate(
        "$\\hat f_5(x)$",
        xy=(envelope_label_x, envelope_label_y),
        xytext=(10, 13),
        textcoords="offset points",
        fontsize=15,
        color="#E66100",
        ha="left",
        va="bottom",
    )

    ax.set_xlim(-0.015, 1.015)
    ax.set_ylim(0.02, display_y_max)
    ax.set_xlabel("$x$", fontsize=15, labelpad=25)
    ax.set_ylabel("function value / Lipschitz upper bound", fontsize=14)
    ax.set_title(
        "Noiseless one-dimensional Piyavskii--Shubert search through $t=5$",
        fontsize=18,
        pad=14,
    )
    ax.set_xticks([0.0, 1.0], labels=["$0$", "$1$"])
    ax.tick_params(labelsize=12)
    ax.grid(False)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.13),
        ncol=4,
        frameon=False,
        fontsize=11,
    )
    fig.subplots_adjust(left=0.08, right=0.98, top=0.91, bottom=0.23)

    png_path = output_stem.with_name(f"{output_stem.name}_complete.png")
    pdf_path = output_stem.with_name(f"{output_stem.name}_complete.pdf")
    fig.savefig(png_path, dpi=260, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--initial-point", type=float, default=0.36)
    parser.add_argument("--lipschitz", type=float, default=5.6)
    parser.add_argument("--grid-size", type=int, default=20001)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results/figures/paper/ps_noiseless_1d"),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    x_grid = np.linspace(0.0, 1.0, args.grid_size)
    numerical_slope = float(np.max(np.abs(np.gradient(objective(x_grid), x_grid))))
    if numerical_slope > args.lipschitz:
        raise ValueError(
            f"L={args.lipschitz} is smaller than the numerical slope {numerical_slope:.4f}"
        )

    history = run_ps(x_grid, args.initial_point, horizon=5, lipschitz=args.lipschitz)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output_stem = args.output_dir / "ps_noiseless_1d"
    create_progression(x_grid, history, output_stem)
    create_update_panel(x_grid, history, output_stem)
    create_complete_illustration(x_grid, history, args.lipschitz, output_stem)

    print(f"numerical_max_slope: {numerical_slope:.6f}")
    for index, step in enumerate(history, start=1):
        print(
            f"t={index}: next_x={step.next_point:.6f}, "
            f"max_envelope={step.next_upper:.6f}"
        )
    print(output_stem.with_name(f"{output_stem.name}_progression.png"))
    print(output_stem.with_name(f"{output_stem.name}_f4_f5.png"))
    print(output_stem.with_name(f"{output_stem.name}_complete.png"))


if __name__ == "__main__":
    main()
