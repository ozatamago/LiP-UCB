from __future__ import annotations

import argparse
import math
import os
from dataclasses import dataclass
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/private/tmp/matplotlib")
os.environ.setdefault("XDG_CACHE_HOME", "/private/tmp")

import matplotlib
import numpy as np
from PIL import Image

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


@dataclass(frozen=True)
class Observation:
    x: float
    observed_reward: float
    true_reward: float
    noise: float
    is_lucky: bool = False


@dataclass(frozen=True)
class CellStats:
    center: float
    radius: float
    n: int
    mean: float
    gamma: float


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Visualize how 1D Lipschitz cones correct a noisy suboptimal overestimate."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results/figures/lip_ucb_noisy_suboptimal_1d_same_noise"),
    )
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--noise-seed", type=int, default=None)
    parser.add_argument("--noise-sigma", type=float, default=0.14)
    parser.add_argument("--lucky-threshold", type=float, default=1.03)
    parser.add_argument("--max-noise-seed-tries", type=int, default=20000)
    parser.add_argument("--horizon", type=int, default=40)
    parser.add_argument("--selection", choices=["scheduled", "argmax"], default="argmax")
    parser.add_argument("--initial-x", type=float, default=0.72)
    parser.add_argument("--initial-repeats", type=int, default=1)
    parser.add_argument("--fps", type=float, default=3.0)
    parser.add_argument("--lipschitz", type=float, default=2.0)
    parser.add_argument("--delta", type=float, default=0.05)
    parser.add_argument("--cell-radius", type=float, default=0.045)
    parser.add_argument("--cell-spacing", type=float, default=0.045)
    parser.add_argument("--x-min", type=float, default=0.0)
    parser.add_argument("--x-max", type=float, default=1.0)
    parser.add_argument("--y-min", type=float, default=-0.45)
    parser.add_argument("--y-max", type=float, default=2.05)
    parser.add_argument("--grid-size", type=int, default=600)
    return parser.parse_args()


def reward_function(x: np.ndarray) -> np.ndarray:
    global_peak = np.maximum(0.0, 1.0 - 2.0 * np.abs(x - 0.28))
    suboptimal_peak = np.maximum(0.0, 0.82 - 2.0 * np.abs(x - 0.72))
    return np.maximum(global_peak, suboptimal_peak)


def scheduled_points(seed: int) -> list[float]:
    rng = np.random.default_rng(seed)
    center = 0.72
    points = [center]
    offsets = [
        0.010,
        -0.012,
        0.022,
        -0.024,
        0.035,
        -0.038,
        0.052,
        -0.055,
        0.070,
        -0.074,
        0.092,
        -0.096,
        0.120,
        -0.125,
    ]
    for offset in offsets:
        points.append(float(np.clip(center + offset + rng.normal(scale=0.002), 0.56, 0.88)))
    return points


def observe_point(x: float, rng: np.random.Generator, noise_sigma: float, is_lucky: bool = False) -> Observation:
    true_reward = float(reward_function(np.array([x]))[0])
    noise = float(rng.normal(loc=0.0, scale=noise_sigma))
    observed_reward = true_reward + noise
    return Observation(
        x=x,
        observed_reward=observed_reward,
        true_reward=true_reward,
        noise=noise,
        is_lucky=is_lucky,
    )


def make_observations(
    points: list[float],
    noise_seed: int,
    noise_sigma: float,
    lucky_threshold: float,
) -> list[Observation]:
    rng = np.random.default_rng(noise_seed)
    observations: list[Observation] = []
    for index, x in enumerate(points):
        true_reward = float(reward_function(np.array([x]))[0])
        noise = float(rng.normal(loc=0.0, scale=noise_sigma))
        observed_reward = true_reward + noise
        observations.append(
            Observation(
                x=x,
                observed_reward=observed_reward,
                true_reward=true_reward,
                noise=noise,
                is_lucky=index == 0 and observed_reward >= lucky_threshold,
            )
        )
    return observations


def cell_centers(args: argparse.Namespace) -> np.ndarray:
    centers = np.arange(args.x_min, args.x_max + 0.5 * args.cell_spacing, args.cell_spacing)
    anchor_points = [args.initial_x]
    for point in [0.28, 0.72]:
        if args.x_min <= point <= args.x_max:
            anchor_points.append(point)
    centers = np.unique(np.concatenate([centers, np.array(anchor_points)]))
    return np.sort(centers)


def gamma_radius(noise_sigma: float, delta: float, n: int) -> float:
    return float(noise_sigma * math.sqrt(2.0 * math.log(2.0 / delta) / n))


def active_cell_stats(
    observations: list[Observation],
    centers: np.ndarray,
    radius: float,
    noise_sigma: float,
    delta: float,
) -> list[CellStats]:
    stats = []
    for center in centers:
        rewards = [observation.observed_reward for observation in observations if abs(observation.x - center) <= radius]
        if not rewards:
            continue
        n = len(rewards)
        stats.append(
            CellStats(
                center=float(center),
                radius=radius,
                n=n,
                mean=float(np.mean(rewards)),
                gamma=gamma_radius(noise_sigma, delta, n),
            )
        )
    return stats


def propagated_envelopes(
    cells: list[CellStats],
    x_grid: np.ndarray,
    lipschitz: float,
) -> tuple[np.ndarray, np.ndarray]:
    lower = np.full_like(x_grid, -np.inf, dtype=float)
    upper = np.full_like(x_grid, np.inf, dtype=float)
    for cell in cells:
        distance = np.abs(x_grid - cell.center)
        lower_constraint = cell.mean - cell.gamma - lipschitz * cell.radius - lipschitz * distance
        upper_constraint = cell.mean + cell.gamma + lipschitz * cell.radius + lipschitz * distance
        lower = np.maximum(lower, lower_constraint)
        upper = np.minimum(upper, upper_constraint)
    return lower, upper


def recursive_envelopes(
    previous_lower: np.ndarray,
    previous_upper: np.ndarray,
    propagated_lower: np.ndarray,
    propagated_upper: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    return np.maximum(previous_lower, propagated_lower), np.minimum(previous_upper, propagated_upper)


def acquisition_sequence(
    args: argparse.Namespace,
    noise_seed: int,
    x_grid: np.ndarray,
) -> tuple[list[Observation], list[np.ndarray], list[np.ndarray], list[list[CellStats]]]:
    rng = np.random.default_rng(noise_seed)
    centers = cell_centers(args)
    lower = np.full_like(x_grid, -np.inf, dtype=float)
    upper = np.full_like(x_grid, np.inf, dtype=float)
    observations: list[Observation] = []
    lower_history: list[np.ndarray] = []
    upper_history: list[np.ndarray] = []
    cell_history: list[list[CellStats]] = []

    for t in range(1, args.horizon + 1):
        if t <= args.initial_repeats:
            x_t = args.initial_x
        else:
            x_t = float(x_grid[int(np.argmax(upper))])

        observations.append(observe_point(x_t, rng, args.noise_sigma, is_lucky=t <= args.initial_repeats))
        cells = active_cell_stats(observations, centers, args.cell_radius, args.noise_sigma, args.delta)
        raw_lower, raw_upper = propagated_envelopes(cells, x_grid, args.lipschitz)
        lower, upper = recursive_envelopes(lower, upper, raw_lower, raw_upper)
        lower_history.append(lower.copy())
        upper_history.append(upper.copy())
        cell_history.append(cells)

    return observations, lower_history, upper_history, cell_history


def scheduled_sequence(
    args: argparse.Namespace,
    noise_seed: int,
    x_grid: np.ndarray,
) -> tuple[list[Observation], list[np.ndarray], list[np.ndarray], list[list[CellStats]]]:
    if args.initial_x == 0.72:
        points = scheduled_points(args.seed)[: args.horizon]
    else:
        points = [args.initial_x] * min(args.initial_repeats, args.horizon)
        rng = np.random.default_rng(args.seed)
        while len(points) < args.horizon:
            points.append(float(rng.uniform(args.x_min, args.x_max)))
    rng = np.random.default_rng(noise_seed)
    centers = cell_centers(args)
    lower = np.full_like(x_grid, -np.inf, dtype=float)
    upper = np.full_like(x_grid, np.inf, dtype=float)
    observations: list[Observation] = []
    lower_history: list[np.ndarray] = []
    upper_history: list[np.ndarray] = []
    cell_history: list[list[CellStats]] = []

    for t, point in enumerate(points, start=1):
        observations.append(observe_point(point, rng, args.noise_sigma, is_lucky=t <= args.initial_repeats))
        cells = active_cell_stats(observations, centers, args.cell_radius, args.noise_sigma, args.delta)
        raw_lower, raw_upper = propagated_envelopes(cells, x_grid, args.lipschitz)
        lower, upper = recursive_envelopes(lower, upper, raw_lower, raw_upper)
        lower_history.append(lower.copy())
        upper_history.append(upper.copy())
        cell_history.append(cells)

    return observations, lower_history, upper_history, cell_history


def build_sequence(
    args: argparse.Namespace,
    noise_seed: int,
    x_grid: np.ndarray,
) -> tuple[list[Observation], list[np.ndarray], list[np.ndarray], list[list[CellStats]]]:
    if args.selection == "argmax":
        return acquisition_sequence(args, noise_seed, x_grid)
    return scheduled_sequence(args, noise_seed, x_grid)


def find_noise_seed(args: argparse.Namespace, x_grid: np.ndarray, suboptimal_x: float) -> int:
    if args.noise_seed is not None:
        return int(args.noise_seed)

    true_value = float(reward_function(np.array([suboptimal_x]))[0])
    for noise_seed in range(args.seed, args.seed + args.max_noise_seed_tries):
        observations, _, upper_history, _ = build_sequence(args, noise_seed, x_grid)
        initial_upper = float(np.interp(suboptimal_x, x_grid, upper_history[0]))
        upper = upper_history[-1]
        final_upper = float(np.interp(suboptimal_x, x_grid, upper))
        true_values = reward_function(x_grid)
        upper_margin = float(np.min(upper - true_values))
        initial_best = max(observation.observed_reward for observation in observations[: args.initial_repeats])
        if (
            initial_best >= args.lucky_threshold
            and final_upper <= true_value + 0.35
            and initial_upper - final_upper >= 0.20
            and upper_margin >= -1.0e-9
        ):
            return noise_seed

    raise RuntimeError(
        "Could not find a noise seed that creates and corrects a lucky suboptimal observation. "
        "Try increasing --max-noise-seed-tries or --noise-sigma."
    )


def render_frame(
    frame_path: Path,
    active: list[Observation],
    x_grid: np.ndarray,
    true_values: np.ndarray,
    upper_values: np.ndarray,
    lower_values: np.ndarray,
    cells: list[CellStats],
    args: argparse.Namespace,
) -> None:
    fig, ax = plt.subplots(figsize=(9.2, 5.0), dpi=150)

    for cell in cells:
        upper_cone = cell.mean + cell.gamma + args.lipschitz * cell.radius + args.lipschitz * np.abs(x_grid - cell.center)
        lower_cone = cell.mean - cell.gamma - args.lipschitz * cell.radius - args.lipschitz * np.abs(x_grid - cell.center)
        ax.plot(x_grid, upper_cone, color="#E66100", linewidth=0.55, alpha=0.13)
        ax.plot(x_grid, lower_cone, color="#0072B2", linewidth=0.55, alpha=0.13)

    ax.plot(x_grid, true_values, color="black", linewidth=2.0, label="true reward")
    ax.plot(x_grid, upper_values, color="#E66100", linewidth=2.6, label="upper envelope")
    ax.plot(x_grid, lower_values, color="#0072B2", linewidth=2.4, label="lower envelope")
    ax.fill_between(x_grid, lower_values, upper_values, color="#999999", alpha=0.10, linewidth=0)

    xs = np.array([observation.x for observation in active], dtype=float)
    true_obs = np.array([observation.true_reward for observation in active], dtype=float)
    observed = np.array([observation.observed_reward for observation in active], dtype=float)

    ax.scatter(xs, true_obs, s=42, color="white", edgecolors="black", linewidths=0.8, zorder=5, label="true values at samples")
    ax.scatter(xs, observed, s=33, color="#7A7A7A", edgecolors="black", linewidths=0.5, zorder=6, label="noisy observations")

    lucky = active[0]
    latest = active[-1]
    ax.scatter(
        [lucky.x],
        [lucky.observed_reward],
        s=110,
        color="#D81B60",
        edgecolors="black",
        linewidths=0.8,
        zorder=8,
        label="lucky suboptimal observation",
    )
    ax.scatter(
        [latest.x],
        [latest.true_reward],
        s=105,
        color="#00B7EB",
        edgecolors="black",
        linewidths=0.8,
        zorder=9,
        label="new nearby sample",
    )

    suboptimal_x = args.initial_x
    suboptimal_true = float(reward_function(np.array([suboptimal_x]))[0])
    suboptimal_upper = float(np.interp(suboptimal_x, x_grid, upper_values))
    ax.scatter(
        [suboptimal_x],
        [suboptimal_true],
        s=150,
        color="#19D27D",
        edgecolors="black",
        linewidths=0.8,
        marker="*",
        zorder=10,
        label="suboptimal initial point",
    )
    ax.vlines(
        suboptimal_x,
        suboptimal_true,
        suboptimal_upper,
        color="#00B7EB",
        linewidth=2.4,
        alpha=0.95,
        zorder=4,
    )
    ax.axvline(0.28, color="#19D27D", linestyle="--", linewidth=1.2, alpha=0.6)

    ax.set_xlim(args.x_min, args.x_max)
    ax.set_ylim(args.y_min, args.y_max)
    ax.set_xlabel("x")
    ax.set_ylabel("reward / envelopes")
    ax.set_title(
        f"1D LiP-UCB global envelopes after a noisy suboptimal observation: t={len(active)}\n"
        f"cell-aggregated gamma, upper at initial point {suboptimal_upper:.3f}, active cells={len(cells)}"
    )
    ax.grid(True, alpha=0.25)
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9, ncol=1)
    fig.tight_layout()
    fig.savefig(frame_path)
    plt.close(fig)


def save_gif(frame_paths: list[Path], output_path: Path, fps: float) -> None:
    images = [Image.open(path).convert("P", palette=Image.Palette.ADAPTIVE) for path in frame_paths]
    duration_ms = max(1, int(round(1000.0 / fps)))
    images[0].save(
        output_path,
        save_all=True,
        append_images=images[1:],
        duration=duration_ms,
        loop=0,
        optimize=False,
    )


def render_contact_sheet(frame_paths: list[Path], output_path: Path, columns: int = 5) -> None:
    chosen = frame_paths[: min(15, len(frame_paths))]
    images = [Image.open(path).convert("RGB") for path in chosen]
    width, height = images[0].size
    rows = math.ceil(len(images) / columns)
    sheet = Image.new("RGB", (columns * width, rows * height), "white")
    for index, image in enumerate(images):
        row = index // columns
        col = index % columns
        sheet.paste(image, (col * width, row * height))
    sheet.save(output_path)


def main() -> None:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = args.output_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    x_grid = np.linspace(args.x_min, args.x_max, args.grid_size)
    true_values = reward_function(x_grid)
    suboptimal_x = args.initial_x
    noise_seed = find_noise_seed(args, x_grid, suboptimal_x)
    observations, lower_history, upper_history, cell_history = build_sequence(args, noise_seed, x_grid)
    initial_upper = float(np.interp(suboptimal_x, x_grid, upper_history[0]))
    frame_paths: list[Path] = []
    for t in range(1, len(observations) + 1):
        active = observations[:t]
        lower_values = lower_history[t - 1]
        upper_values = upper_history[t - 1]
        cells = cell_history[t - 1]
        frame_path = frames_dir / f"frame_{t:03d}.png"
        render_frame(frame_path, active, x_grid, true_values, upper_values, lower_values, cells, args)
        frame_paths.append(frame_path)

    gif_path = args.output_dir / "lip_ucb_noisy_suboptimal_1d_upper_envelope.gif"
    contact_sheet_path = args.output_dir / "contact_sheet_first_15.png"
    save_gif(frame_paths, gif_path, args.fps)
    render_contact_sheet(frame_paths, contact_sheet_path)

    center_grid = np.array([suboptimal_x])
    final_upper = float(np.interp(suboptimal_x, x_grid, upper_history[-1]))
    true_value = reward_function(center_grid)[0]
    final_upper_margin = float(np.min(upper_history[-1] - true_values))
    final_lower_margin = float(np.min(true_values - lower_history[-1]))
    max_gamma = max(cell.gamma for cell in cell_history[-1])
    min_gamma = min(cell.gamma for cell in cell_history[-1])
    print(f"frames: {len(frame_paths)}")
    print(f"gif: {gif_path}")
    print(f"contact_sheet: {contact_sheet_path}")
    print(f"noise_sigma: {args.noise_sigma:.6f}")
    print(f"selection: {args.selection}")
    print(f"selected_noise_seed: {noise_seed}")
    print(f"initial_x: {args.initial_x:.6f}")
    print(f"initial_repeats: {args.initial_repeats}")
    print(f"first_observation_noise: {observations[0].noise:.6f}")
    print(f"first_observation_value: {observations[0].observed_reward:.6f}")
    print(f"best_initial_observation_value: {max(observation.observed_reward for observation in observations[: args.initial_repeats]):.6f}")
    print(f"delta: {args.delta:.6f}")
    print(f"cell_radius: {args.cell_radius:.6f}")
    print(f"active_cells: {len(cell_history[-1])}")
    print(f"gamma_range: [{min_gamma:.6f}, {max_gamma:.6f}]")
    print(f"initial_upper_at_initial_point: {initial_upper:.6f}")
    print(f"final_upper_at_initial_point: {final_upper:.6f}")
    print(f"true_value_at_initial_point: {true_value:.6f}")
    print(f"min_upper_minus_true_on_grid: {final_upper_margin:.6f}")
    print(f"min_true_minus_lower_on_grid: {final_lower_margin:.6f}")


if __name__ == "__main__":
    main()
