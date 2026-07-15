from __future__ import annotations

import argparse
import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/private/tmp/matplotlib")
os.environ.setdefault("XDG_CACHE_HOME", "/private/tmp")

import matplotlib
import numpy as np
from PIL import Image

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import cm  # noqa: E402


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


@dataclass(frozen=True)
class Observation:
    point: np.ndarray
    observed_reward: float
    true_reward: float
    noise: float
    is_lucky: bool = False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Visualize how local Lipschitz cones correct a noisy suboptimal overestimate."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results/figures/lip_ucb_noisy_suboptimal_2d_same_noise"),
    )
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--noise-seed", type=int, default=None)
    parser.add_argument("--noise-sigma", type=float, default=0.14)
    parser.add_argument("--lucky-threshold", type=float, default=1.03)
    parser.add_argument("--max-noise-seed-tries", type=int, default=20000)
    parser.add_argument("--fps", type=float, default=3.0)
    parser.add_argument("--grid-size", type=int, default=85)
    parser.add_argument("--lipschitz", type=float, default=2.0)
    parser.add_argument("--confidence", type=float, default=0.025)
    parser.add_argument("--azim", type=float, default=-58.0)
    parser.add_argument("--elev", type=float, default=29.0)
    parser.add_argument("--x-min", type=float, default=0.60)
    parser.add_argument("--x-max", type=float, default=0.84)
    parser.add_argument("--y-min", type=float, default=0.56)
    parser.add_argument("--y-max", type=float, default=0.80)
    return parser.parse_args()


def reward_function(points: np.ndarray) -> np.ndarray:
    global_center = np.array([0.28, 0.30], dtype=float)
    suboptimal_center = np.array([0.72, 0.68], dtype=float)
    global_peak = np.maximum(0.0, 1.0 - 2.0 * np.linalg.norm(points - global_center, axis=1))
    suboptimal_peak = np.maximum(0.0, 0.82 - 2.0 * np.linalg.norm(points - suboptimal_center, axis=1))
    return np.maximum(global_peak, suboptimal_peak)


def make_grid(args: argparse.Namespace) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    xs = np.linspace(args.x_min, args.x_max, args.grid_size)
    ys = np.linspace(args.y_min, args.y_max, args.grid_size)
    grid_x, grid_y = np.meshgrid(xs, ys)
    points = np.column_stack([grid_x.ravel(), grid_y.ravel()])
    return grid_x, grid_y, points


def scheduled_points(seed: int) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    center = np.array([0.72, 0.68], dtype=float)
    points = [center.copy()]
    radii = [0.018, 0.030, 0.045, 0.060, 0.078, 0.096]
    counts = [5, 6, 7, 8, 9, 10]
    for radius, count in zip(radii, counts):
        offset = rng.uniform(0.0, 2.0 * math.pi)
        for index in range(count):
            angle = offset + 2.0 * math.pi * index / count
            jitter = rng.normal(scale=0.003, size=2)
            point = center + radius * np.array([math.cos(angle), math.sin(angle)]) + jitter
            points.append(np.clip(point, [0.60, 0.56], [0.84, 0.80]))
    return points[:34]


def make_observations(
    points: list[np.ndarray],
    noise_seed: int,
    noise_sigma: float,
    lucky_threshold: float,
) -> list[Observation]:
    rng = np.random.default_rng(noise_seed)
    observations: list[Observation] = []
    for index, point in enumerate(points):
        true_reward = float(reward_function(point.reshape(1, 2))[0])
        noise = float(rng.normal(loc=0.0, scale=noise_sigma))
        observed_reward = true_reward + noise
        observations.append(
            Observation(
                point=point,
                observed_reward=observed_reward,
                true_reward=true_reward,
                noise=noise,
                is_lucky=index == 0 and observed_reward >= lucky_threshold,
            )
        )
    return observations


def find_noise_seed(args: argparse.Namespace, points: list[np.ndarray], center: np.ndarray) -> int:
    if args.noise_seed is not None:
        return int(args.noise_seed)

    true_value = float(reward_function(center.reshape(1, 2))[0])
    for noise_seed in range(args.seed, args.seed + args.max_noise_seed_tries):
        observations = make_observations(points, noise_seed, args.noise_sigma, args.lucky_threshold)
        initial_upper = upper_envelope(
            observations[:1],
            center.reshape(1, 2),
            (1, 1),
            args.lipschitz,
            args.confidence,
        )[0, 0]
        final_upper = upper_envelope(
            observations,
            center.reshape(1, 2),
            (1, 1),
            args.lipschitz,
            args.confidence,
        )[0, 0]
        if observations[0].observed_reward >= args.lucky_threshold and final_upper <= true_value + 0.12:
            return noise_seed

    raise RuntimeError(
        "Could not find a noise seed that creates and corrects a lucky suboptimal observation. "
        "Try increasing --max-noise-seed-tries or --noise-sigma."
    )


def upper_envelope(
    observations: list[Observation],
    points: np.ndarray,
    shape: tuple[int, int],
    lipschitz: float,
    confidence: float,
) -> np.ndarray:
    values = np.full(points.shape[0], np.inf, dtype=float)
    clean_confidence = clean_confidence_radius(observations, confidence)
    for observation in observations:
        distances = np.linalg.norm(points - observation.point, axis=1)
        cone = observation.observed_reward + clean_confidence + lipschitz * distances
        values = np.minimum(values, cone)
    return values.reshape(shape)


def clean_confidence_radius(observations: list[Observation], base_confidence: float) -> float:
    return max(base_confidence, max(-observation.noise for observation in observations) + 1.0e-9)


def render_frame(
    frame_path: Path,
    observations: list[Observation],
    grid_x: np.ndarray,
    grid_y: np.ndarray,
    true_z: np.ndarray,
    upper_z: np.ndarray,
    args: argparse.Namespace,
) -> None:
    fig = plt.figure(figsize=(7.4, 6.1), dpi=140)
    ax = fig.add_subplot(111, projection="3d")

    ax.plot_surface(
        grid_x,
        grid_y,
        upper_z,
        cmap=cm.inferno,
        linewidth=0,
        alpha=0.78,
        antialiased=True,
    )
    ax.plot_wireframe(
        grid_x,
        grid_y,
        true_z,
        color="white",
        linewidth=0.55,
        alpha=0.38,
        rstride=5,
        cstride=5,
    )

    obs_points = np.array([observation.point for observation in observations], dtype=float)
    obs_values = np.array([observation.observed_reward for observation in observations], dtype=float)
    true_values = np.array([observation.true_reward for observation in observations], dtype=float)
    lucky = observations[0]
    latest = observations[-1]

    ax.scatter(
        obs_points[:, 0],
        obs_points[:, 1],
        true_values,
        s=24,
        c="white",
        edgecolors="black",
        linewidths=0.55,
        depthshade=False,
        label="nearby observations",
    )
    ax.scatter(
        [lucky.point[0]],
        [lucky.point[1]],
        [lucky.observed_reward],
        s=94,
        c="#ff2e63",
        edgecolors="black",
        linewidths=0.7,
        marker="o",
        depthshade=False,
        label="lucky noisy observation",
    )
    ax.scatter(
        [latest.point[0]],
        [latest.point[1]],
        [latest.true_reward],
        s=82,
        c="#00e5ff",
        edgecolors="black",
        linewidths=0.7,
        marker="o",
        depthshade=False,
        label="new observation",
    )

    center = np.array([0.72, 0.68], dtype=float)
    upper_at_center = float(
        upper_envelope(observations, center.reshape(1, 2), (1, 1), args.lipschitz, args.confidence)[0, 0]
    )
    true_at_center = float(reward_function(center.reshape(1, 2))[0])

    ax.scatter(
        [center[0]],
        [center[1]],
        [true_at_center],
        s=90,
        c="#19d27d",
        edgecolors="black",
        linewidths=0.7,
        marker="*",
        depthshade=False,
        label="suboptimal peak",
    )
    ax.plot(
        [center[0], center[0]],
        [center[1], center[1]],
        [true_at_center, upper_at_center],
        color="#00e5ff",
        linewidth=2.2,
        alpha=0.9,
    )

    ax.set_xlim(args.x_min, args.x_max)
    ax.set_ylim(args.y_min, args.y_max)
    ax.set_zlim(0.56, 1.34)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_zlabel("reward / upper envelope")
    ax.set_title(
        f"LiP-UCB envelope near a noisy suboptimal peak: t={len(observations)}\\n"
        f"clean-event upper, upper at suboptimal peak {upper_at_center:.3f} -> true value {true_at_center:.3f}"
    )
    ax.view_init(elev=args.elev, azim=args.azim)
    ax.legend(loc="upper left", fontsize=8, framealpha=0.85)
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
    chosen = frame_paths[: min(25, len(frame_paths))]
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

    grid_x, grid_y, grid_points = make_grid(args)
    true_z = reward_function(grid_points).reshape(grid_x.shape)
    points = scheduled_points(args.seed)
    suboptimal_center = np.array([0.72, 0.68], dtype=float)
    noise_seed = find_noise_seed(args, points, suboptimal_center)
    observations = make_observations(points, noise_seed, args.noise_sigma, args.lucky_threshold)
    frame_paths: list[Path] = []

    for t in range(1, len(observations) + 1):
        active = observations[:t]
        upper_z = upper_envelope(active, grid_points, grid_x.shape, args.lipschitz, args.confidence)
        frame_path = frames_dir / f"frame_{t:03d}.png"
        render_frame(frame_path, active, grid_x, grid_y, true_z, upper_z, args)
        frame_paths.append(frame_path)

    gif_path = args.output_dir / "lip_ucb_noisy_suboptimal_upper_envelope.gif"
    contact_sheet_path = args.output_dir / "contact_sheet_first_25.png"
    save_gif(frame_paths, gif_path, args.fps)
    render_contact_sheet(frame_paths, contact_sheet_path)

    center = suboptimal_center.reshape(1, 2)
    initial_upper = upper_envelope(observations[:1], center, (1, 1), args.lipschitz, args.confidence)[0, 0]
    final_upper = upper_envelope(observations, center, (1, 1), args.lipschitz, args.confidence)[0, 0]
    true_value = reward_function(center)[0]
    final_margin = float(
        np.min(upper_envelope(observations, grid_points, grid_x.shape, args.lipschitz, args.confidence) - true_z)
    )
    print(f"frames: {len(frame_paths)}")
    print(f"gif: {gif_path}")
    print(f"contact_sheet: {contact_sheet_path}")
    print(f"noise_sigma: {args.noise_sigma:.6f}")
    print(f"selected_noise_seed: {noise_seed}")
    print(f"first_observation_noise: {observations[0].noise:.6f}")
    print(f"first_observation_value: {observations[0].observed_reward:.6f}")
    print(f"clean_confidence_radius: {clean_confidence_radius(observations, args.confidence):.6f}")
    print(f"initial_upper_at_suboptimal_peak: {initial_upper:.6f}")
    print(f"final_upper_at_suboptimal_peak: {final_upper:.6f}")
    print(f"true_value_at_suboptimal_peak: {true_value:.6f}")
    print(f"min_upper_minus_true_on_grid: {final_margin:.6f}")


if __name__ == "__main__":
    main()
