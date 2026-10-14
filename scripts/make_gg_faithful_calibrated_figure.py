#!/usr/bin/env python3
"""Create theorem-calibrated GG/PS mechanism panels and animation.

This script implements the maximization-form counterpart of Algorithm 1 in
Gokcesu and Gokcesu (2024), together with the repeated-sampling construction
of their Theorem 7.  The candidate set X is persistent: evaluating one stored
candidate removes its parent interval and creates candidates only for the two
child intervals.  Stored candidates from other intervals are not globally
recomputed or revalidated.  The run stops when X becomes empty and does not
add a post-termination resampling loop.

The panels show only the empirical mean at each queried location.  The K
individual noisy observations used to form each mean are intentionally omitted.
The orange curves are interval-local score functions used to create candidates;
they are not forced into a globally connected envelope.
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from PIL import Image

from lipucb.benchmarks.functions_1d import TwoPeak1D


@dataclass(frozen=True)
class Candidate:
    """Cone-intersection candidate for one adjacent queried interval."""

    left: float
    right: float
    x: float
    score: float
    admissible: bool
    created_q: int


@dataclass(frozen=True)
class Snapshot:
    """State after completing q batched evaluations."""

    q: int
    n: int
    points: np.ndarray
    means: np.ndarray
    # The literal persistent candidate set X after this batch.
    candidates: tuple[Candidate, ...]
    # Candidates rejected when their intervals were created.  These are
    # diagnostics only and are not stored by Algorithm 1.
    rejected_candidates: tuple[Candidate, ...]
    latest_x: float
    terminated: bool
    selected_candidate: Candidate | None


def make_interval_candidate(
    x_left: float,
    x_right: float,
    y_left: float,
    y_right: float,
    lipschitz: float,
    best_evaluation: float,
    created_q: int,
) -> Candidate | None:
    """Create the maximization-form Algorithm 1 candidate for one interval."""

    x_candidate = (
        y_right - y_left + lipschitz * (x_left + x_right)
    ) / (2.0 * lipschitz)
    # Algorithm 1 creates a candidate only when the two cones intersect
    # strictly inside their interval.  Do not clip an infeasible intersection.
    if not (x_left < x_candidate < x_right):
        return None
    score = float(y_left + lipschitz * (x_candidate - x_left))
    return Candidate(
        left=float(x_left),
        right=float(x_right),
        x=float(x_candidate),
        score=score,
        admissible=bool(score > best_evaluation),
        created_q=int(created_q),
    )


def evaluate_batch(
    benchmark: TwoPeak1D,
    x: float,
    batch_size: int,
    noise_sigma: float,
    rng: np.random.Generator,
) -> float:
    """Return the empirical mean of K Gaussian-noisy observations at x."""

    true_value = benchmark.evaluate([x])
    observations = true_value + noise_sigma * rng.normal(size=batch_size)
    return float(np.mean(observations))


def select_candidate(candidates: list[Candidate]) -> Candidate | None:
    """Remove and return the highest stored score, breaking ties to the left."""

    if not candidates:
        return None
    index = min(
        range(len(candidates)),
        key=lambda item: (-candidates[item].score, candidates[item].x),
    )
    return candidates.pop(index)


def run_faithful_replay(
    horizon: int,
    batch_size: int,
    noise_sigma: float,
    seed: int,
) -> list[Snapshot]:
    """Run literal Algorithm 1 candidate updates until X becomes empty."""

    benchmark = TwoPeak1D()
    _, noise_sequence = np.random.SeedSequence(seed).spawn(2)
    rng = np.random.default_rng(noise_sequence)

    points: list[float] = []
    means: list[float] = []
    active_candidates: list[Candidate] = []
    rejected_candidates: list[Candidate] = []
    snapshots: list[Snapshot] = []

    def append_evaluation(x: float) -> None:
        if (len(points) + 1) * batch_size > horizon:
            raise RuntimeError("The next complete batch exceeds the horizon.")
        points.append(x)
        means.append(
            evaluate_batch(benchmark, x, batch_size, noise_sigma, rng)
        )

    append_evaluation(0.0)
    append_evaluation(1.0)

    def mean_at(x: float) -> float:
        index = points.index(x)
        return means[index]

    def try_add_candidate(x_left: float, x_right: float) -> None:
        candidate = make_interval_candidate(
            x_left=x_left,
            x_right=x_right,
            y_left=mean_at(x_left),
            y_right=mean_at(x_right),
            lipschitz=benchmark.lipschitz_constant,
            best_evaluation=float(np.max(means)),
            created_q=len(points),
        )
        if candidate is None:
            return
        if candidate.admissible:
            active_candidates.append(candidate)
        else:
            rejected_candidates.append(candidate)

    def record_snapshot(selected: Candidate | None) -> None:
        point_array = np.asarray(points, dtype=float)
        mean_array = np.asarray(means, dtype=float)
        snapshots.append(
            Snapshot(
                q=len(points),
                n=len(points) * batch_size,
                points=point_array.copy(),
                means=mean_array.copy(),
                candidates=tuple(active_candidates),
                rejected_candidates=tuple(rejected_candidates),
                latest_x=points[-1],
                terminated=not active_candidates,
                selected_candidate=selected,
            )
        )

    try_add_candidate(0.0, 1.0)
    record_snapshot(selected=None)

    while active_candidates and (len(points) + 1) * batch_size <= horizon:
        selected = select_candidate(active_candidates)
        if selected is None:
            break
        append_evaluation(selected.x)
        try_add_candidate(selected.left, selected.x)
        try_add_candidate(selected.x, selected.right)
        record_snapshot(selected=selected)

    return snapshots


def plot_snapshot(
    snapshot: Snapshot,
    output_path: Path,
    benchmark: TwoPeak1D,
) -> None:
    """Render one legend-free interval-local Algorithm 1 state."""

    figure, axis = plt.subplots(figsize=(6.8, 4.25), constrained_layout=True)
    draw_snapshot(axis, snapshot, benchmark, show_legend=False)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=220, facecolor="white")
    plt.close(figure)


def _mean_lookup(snapshot: Snapshot) -> dict[float, float]:
    """Map evaluated locations to their fixed K-sample empirical means."""

    return {
        float(x): float(mean)
        for x, mean in zip(snapshot.points, snapshot.means, strict=True)
    }


def _local_curve(
    candidate: Candidate,
    means: dict[float, float],
    lipschitz: float,
    resolution: int = 240,
) -> tuple[np.ndarray, np.ndarray]:
    """Return the interval-local score curve that created one candidate."""

    x = np.linspace(candidate.left, candidate.right, resolution)
    y = np.minimum(
        means[candidate.left] + lipschitz * (x - candidate.left),
        means[candidate.right] + lipschitz * (candidate.right - x),
    )
    return x, y


def legend_handles() -> list[Line2D | Patch]:
    """Return stable legend entries for the interval-local visualization."""

    return [
        Line2D([], [], color="#E66100", linewidth=2.1,
               label="interval-local score curve $U_I$"),
        Line2D([], [], color="black", linewidth=1.8, label="true $f$"),
        Line2D([], [], marker="o", linestyle="", markersize=5.5,
               markerfacecolor="#1F77B4", markeredgecolor="black",
               markeredgewidth=0.45, label="empirical mean"),
        Line2D([], [], marker="^", linestyle="", markersize=6.5,
               markerfacecolor="#2CA02C", markeredgecolor="#2CA02C",
               label="candidate stored in $X$"),
        Line2D([], [], marker="x", linestyle="", markersize=6.0,
               color="#777777", markeredgewidth=1.4,
               label="candidate rejected at creation"),
        Line2D([], [], color="#D62728", linestyle="--", linewidth=1.4,
               label="best empirical mean"),
        Line2D([], [], color="black", linestyle=":", linewidth=1.1,
               label="true optimum $x^\\star$"),
        Patch(facecolor="#D81B60", alpha=0.18, edgecolor="none",
              label="local coverage violation"),
    ]


def draw_snapshot(
    axis: plt.Axes,
    snapshot: Snapshot,
    benchmark: TwoPeak1D,
    *,
    show_legend: bool,
) -> None:
    """Draw a snapshot using only Algorithm 1 interval-local score curves."""

    grid = np.linspace(0.0, 1.0, 2001)
    truth = np.asarray([benchmark.evaluate([x]) for x in grid])
    means = _mean_lookup(snapshot)
    best_mean = float(np.max(snapshot.means))
    latest_index = int(np.argmin(np.abs(snapshot.points - snapshot.latest_x)))

    axis.plot(grid, truth, color="black", linewidth=1.8, zorder=3)
    for candidate in snapshot.candidates:
        local_x, local_y = _local_curve(
            candidate,
            means,
            benchmark.lipschitz_constant,
        )
        local_truth = np.asarray([benchmark.evaluate([x]) for x in local_x])
        axis.fill_between(
            local_x,
            local_y,
            local_truth,
            where=local_y < local_truth,
            color="#D81B60",
            alpha=0.16,
            linewidth=0.0,
            interpolate=True,
            zorder=1,
        )
        axis.plot(
            local_x,
            local_y,
            color="#E66100",
            linewidth=2.1,
            zorder=4,
        )

    axis.axhline(
        best_mean,
        color="#D62728",
        linestyle="--",
        linewidth=1.4,
        zorder=2,
    )
    axis.axvline(
        benchmark.optimum[0],
        color="black",
        linestyle=":",
        linewidth=1.2,
        alpha=0.8,
        zorder=2,
    )
    axis.scatter(
        snapshot.points,
        snapshot.means,
        s=42,
        facecolor="#1F77B4",
        edgecolor="black",
        linewidth=0.55,
        zorder=6,
    )
    axis.scatter(
        [snapshot.points[latest_index]],
        [snapshot.means[latest_index]],
        s=105,
        facecolor="#1F77B4",
        edgecolor="black",
        linewidth=1.1,
        zorder=7,
    )

    if snapshot.candidates:
        axis.scatter(
            [candidate.x for candidate in snapshot.candidates],
            [candidate.score for candidate in snapshot.candidates],
            marker="^",
            s=66,
            facecolor="#2CA02C",
            edgecolor="#2CA02C",
            linewidth=0.7,
            zorder=8,
        )
    if snapshot.rejected_candidates:
        axis.scatter(
            [candidate.x for candidate in snapshot.rejected_candidates],
            [candidate.score for candidate in snapshot.rejected_candidates],
            marker="x",
            s=54,
            color="#777777",
            linewidth=1.5,
            zorder=8,
        )

    axis.set_xlim(0.0, 1.0)
    axis.set_ylim(0.43, 1.17)
    axis.set_xlabel("$x$")
    axis.set_ylabel("reward / upper bound")
    axis.set_title(
        f"$q={snapshot.q}$ batched locations, $n={snapshot.n}$ observations, "
        f"$|X|={len(snapshot.candidates)}$"
    )
    axis.grid(color="#D0D0D0", linewidth=0.55, alpha=0.65)
    axis.set_axisbelow(True)
    if show_legend:
        axis.legend(
            handles=legend_handles(),
            loc="upper center",
            bbox_to_anchor=(0.5, -0.15),
            ncols=2,
            fontsize=8.5,
            frameon=False,
        )


def create_animation(
    snapshots: list[Snapshot],
    output_path: Path,
    benchmark: TwoPeak1D,
) -> None:
    """Create a self-contained GIF of the literal candidate-set evolution."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    frame_dir = output_path.parent / f"_{output_path.stem}_frames"
    frame_dir.mkdir(parents=True, exist_ok=True)
    frame_paths: list[Path] = []
    for index, snapshot in enumerate(snapshots):
        figure, axis = plt.subplots(figsize=(8.4, 5.6))
        figure.subplots_adjust(
            left=0.10,
            right=0.98,
            top=0.90,
            bottom=0.30,
        )
        draw_snapshot(axis, snapshot, benchmark, show_legend=True)
        figure.suptitle(
            "Gökcesu–Gökcesu Algorithm 1 with persistent interval-local "
            "candidates",
            fontsize=11.0,
            y=0.975,
        )
        frame_path = frame_dir / f"frame_{index:03d}.png"
        figure.savefig(frame_path, dpi=130, facecolor="white")
        plt.close(figure)
        frame_paths.append(frame_path)

    images = [
        Image.open(path).convert("P", palette=Image.ADAPTIVE, colors=256)
        for path in frame_paths
    ]
    durations = [1400] * len(images)
    if durations:
        durations[-1] = 3200
    images[0].save(
        output_path,
        save_all=True,
        append_images=images[1:],
        duration=durations,
        loop=0,
        optimize=False,
    )
    for image in images:
        image.close()
    for path in frame_paths:
        path.unlink()
    frame_dir.rmdir()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--horizon", type=int, default=10_000)
    parser.add_argument("--noise-sigma", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output/figures/gg_faithful_calibrated"),
    )
    parser.add_argument(
        "--gif-path",
        type=Path,
        default=None,
        help="Output GIF path. Defaults to output/gif with resolved settings.",
    )
    args = parser.parse_args()

    batch_size = math.ceil(args.horizon ** (2.0 / 3.0))
    snapshots = run_faithful_replay(
        horizon=args.horizon,
        batch_size=batch_size,
        noise_sigma=args.noise_sigma,
        seed=args.seed,
    )
    snapshots_by_q = {snapshot.q: snapshot for snapshot in snapshots}
    preferred_q = (2, 4, 6, snapshots[-1].q)
    selected_q = tuple(dict.fromkeys(q for q in preferred_q if q in snapshots_by_q))
    benchmark = TwoPeak1D()
    for snapshot in snapshots:
        best_index = int(np.argmax(snapshot.means))
        selected = snapshot.selected_candidate
        selected_text = (
            "none"
            if selected is None
            else f"[{selected.left:.6f},{selected.right:.6f}]@{selected.x:.6f}"
        )
        print(
            f"q={snapshot.q:2d} n={snapshot.n:4d} "
            f"latest_x={snapshot.latest_x:.9f} "
            f"best_x={snapshot.points[best_index]:.9f} "
            f"best_mean={snapshot.means[best_index]:.9f} "
            f"stored={len(snapshot.candidates)} "
            f"rejected_total={len(snapshot.rejected_candidates)} "
            f"selected_parent={selected_text} "
            f"terminated={snapshot.terminated}"
        )

    for q in selected_q:
        snapshot = snapshots_by_q[q]
        output_path = args.output_dir / (
            f"gg_faithful_q{snapshot.q:02d}_n{snapshot.n:05d}.png"
        )
        plot_snapshot(snapshot, output_path, benchmark)
        print(f"saved_panel={output_path}")

    gif_path = args.gif_path
    if gif_path is None:
        sigma_tag = str(args.noise_sigma).replace(".", "p")
        gif_path = Path("output/gif") / (
            f"gg_faithful_interval_local_T{args.horizon}_K{batch_size}_"
            f"sigma{sigma_tag}_seed{args.seed}.gif"
        )
    create_animation(snapshots, gif_path, benchmark)
    print(f"saved_gif={gif_path} frames={len(snapshots)}")


if __name__ == "__main__":
    main()
