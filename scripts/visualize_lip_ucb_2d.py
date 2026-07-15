from __future__ import annotations

import argparse
import math
import os
import sys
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

from lipucb.algorithms.lip_ucb import CellNode, SparseMultiscaleLiPUCB  # noqa: E402
from lipucb.benchmarks.visualization import GaussianBump2D  # noqa: E402


class VisualizationLiPUCB(SparseMultiscaleLiPUCB):
    """LiP-UCB variant that samples randomly inside the selected cell."""

    def ask(self) -> np.ndarray:
        t = len(self.observations) + 1
        leaf = self._select_leaf(t)
        self._selected_leaf = leaf
        return self.rng.uniform(leaf.lower, leaf.upper)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render a 3D LiP-UCB upper-envelope GIF.")
    parser.add_argument("--horizon", type=int, default=100)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--width", type=float, default=0.12)
    parser.add_argument("--max-depth", type=int, default=12)
    parser.add_argument("--min-samples-split", type=int, default=1)
    parser.add_argument("--grid-size", type=int, default=70)
    parser.add_argument("--fps", type=float, default=8.0)
    parser.add_argument("--frame-stride", type=int, default=1)
    parser.add_argument("--output-dir", type=Path, default=Path("/private/tmp/lipucb_visualization_gaussian_bump_t100"))
    parser.add_argument("--x-min", type=float, default=0.25)
    parser.add_argument("--x-max", type=float, default=0.75)
    parser.add_argument("--y-min", type=float, default=0.25)
    parser.add_argument("--y-max", type=float, default=0.75)
    parser.add_argument("--azim", type=float, default=-55.0)
    parser.add_argument("--elev", type=float, default=28.0)
    return parser.parse_args()


def make_grid(args: argparse.Namespace) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    xs = np.linspace(args.x_min, args.x_max, args.grid_size)
    ys = np.linspace(args.y_min, args.y_max, args.grid_size)
    grid_x, grid_y = np.meshgrid(xs, ys)
    points = np.column_stack([grid_x.ravel(), grid_y.ravel()])
    return grid_x, grid_y, points


def true_surface(benchmark: GaussianBump2D, points: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    values = np.array([benchmark.evaluate(point) for point in points], dtype=float)
    return values.reshape(shape)


def upper_envelope(
    algorithm: SparseMultiscaleLiPUCB,
    points: np.ndarray,
    shape: tuple[int, int],
) -> np.ndarray:
    if not algorithm.active_nodes:
        return np.ones(shape, dtype=float) * math.inf

    values = np.full(points.shape[0], np.inf, dtype=float)
    for node in algorithm.active_nodes:
        distances = np.linalg.norm(points - node.center, axis=1)
        scores = (
            node.mean
            + node.gamma
            + algorithm.lipschitz_constant * node.radius
            + algorithm.lipschitz_constant * distances
        )
        values = np.minimum(values, scores)
    return values.reshape(shape)


def finite_z_limit(*surfaces: np.ndarray) -> tuple[float, float]:
    finite_values = np.concatenate([surface[np.isfinite(surface)].ravel() for surface in surfaces])
    if finite_values.size == 0:
        return 0.0, 1.0
    high = max(1.05, float(np.quantile(finite_values, 0.98)) * 1.05)
    return 0.0, high


def leaf_rectangles(nodes: list[CellNode]) -> list[tuple[float, float, float, float]]:
    rectangles = []
    for node in nodes:
        if node.is_leaf:
            rectangles.append((node.lower[0], node.upper[0], node.lower[1], node.upper[1]))
    return rectangles


def render_frame(
    frame_path: Path,
    benchmark: GaussianBump2D,
    algorithm: SparseMultiscaleLiPUCB,
    grid_x: np.ndarray,
    grid_y: np.ndarray,
    true_z: np.ndarray,
    upper_z: np.ndarray,
    t: int,
    current_point: np.ndarray,
    args: argparse.Namespace,
) -> None:
    sampled_points = np.array([observation[0] for observation in algorithm.observations], dtype=float)
    sampled_rewards = np.array([benchmark.evaluate(point) for point in sampled_points], dtype=float)
    z_min, z_max = finite_z_limit(true_z, upper_z)

    fig = plt.figure(figsize=(7.6, 6.2), dpi=140)
    ax = fig.add_subplot(111, projection="3d")
    ax.plot_surface(
        grid_x,
        grid_y,
        upper_z,
        cmap=cm.viridis,
        linewidth=0,
        alpha=0.74,
        antialiased=True,
    )
    ax.plot_wireframe(
        grid_x,
        grid_y,
        true_z,
        color="black",
        linewidth=0.35,
        alpha=0.28,
        rstride=4,
        cstride=4,
    )
    if sampled_points.size:
        ax.scatter(
            sampled_points[:, 0],
            sampled_points[:, 1],
            sampled_rewards,
            s=14,
            c=np.arange(sampled_points.shape[0]),
            cmap="plasma",
            depthshade=False,
            alpha=0.95,
        )
    ax.scatter(
        [current_point[0]],
        [current_point[1]],
        [benchmark.evaluate(current_point)],
        s=46,
        c="#00E5FF",
        edgecolors="black",
        linewidths=0.7,
        depthshade=False,
    )
    optimum = benchmark.optimum
    ax.scatter(
        [optimum[0]],
        [optimum[1]],
        [benchmark.optimum_value],
        s=60,
        c="#FF2E63",
        marker="*",
        edgecolors="black",
        linewidths=0.6,
        depthshade=False,
    )

    ax.set_xlim(args.x_min, args.x_max)
    ax.set_ylim(args.y_min, args.y_max)
    ax.set_zlim(z_min, z_max)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_zlabel("reward / upper envelope")
    ax.set_title(f"Visualization LiP-UCB on GaussianBump2D: t={t}")
    ax.view_init(elev=args.elev, azim=args.azim)
    fig.tight_layout()
    fig.savefig(frame_path)
    plt.close(fig)


def render_contact_sheet(frame_paths: list[Path], output_path: Path, columns: int = 5) -> None:
    chosen = frame_paths[: min(25, len(frame_paths))]
    if not chosen:
        return
    images = [Image.open(path).convert("RGB") for path in chosen]
    rows = math.ceil(len(images) / columns)
    width, height = images[0].size
    sheet = Image.new("RGB", (columns * width, rows * height), "white")
    for index, image in enumerate(images):
        row = index // columns
        col = index % columns
        sheet.paste(image, (col * width, row * height))
    sheet.save(output_path)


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


def main() -> None:
    args = parse_args()
    if args.horizon <= 0:
        raise ValueError("horizon must be positive")
    if args.frame_stride <= 0:
        raise ValueError("frame_stride must be positive")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = args.output_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    benchmark = GaussianBump2D(width=args.width)
    rng = np.random.default_rng(args.seed)
    algorithm = VisualizationLiPUCB(
        bounds=benchmark.bounds,
        rng=rng,
        lipschitz_constant=benchmark.lipschitz_constant,
        sigma=0.0,
        delta=0.05,
        max_depth=args.max_depth,
        min_samples_split=args.min_samples_split,
        split_threshold=1.0,
        split_margin=1.0,
    )
    grid_x, grid_y, points = make_grid(args)
    true_z = true_surface(benchmark, points, grid_x.shape)
    frame_paths: list[Path] = []

    for t in range(1, args.horizon + 1):
        point = algorithm.pull(t)
        reward = benchmark.evaluate(point)
        algorithm.receive_reward(t, reward)

        if t % args.frame_stride == 0 or t == args.horizon:
            upper_z = upper_envelope(algorithm, points, grid_x.shape)
            frame_path = frames_dir / f"frame_{t:04d}.png"
            render_frame(
                frame_path=frame_path,
                benchmark=benchmark,
                algorithm=algorithm,
                grid_x=grid_x,
                grid_y=grid_y,
                true_z=true_z,
                upper_z=upper_z,
                t=t,
                current_point=point,
                args=args,
            )
            frame_paths.append(frame_path)

    gif_path = args.output_dir / "gaussian_bump_lip_ucb_upper_envelope.gif"
    save_gif(frame_paths, gif_path, args.fps)
    contact_sheet_path = args.output_dir / "contact_sheet_first_25.png"
    render_contact_sheet(frame_paths, contact_sheet_path)

    print(f"frames: {len(frame_paths)}")
    print(f"gif: {gif_path}")
    print(f"contact_sheet: {contact_sheet_path}")
    print(f"leaf_count: {sum(1 for node in algorithm.nodes.values() if node.is_leaf)}")
    print(f"sample_count: {len(algorithm.observations)}")


if __name__ == "__main__":
    main()
