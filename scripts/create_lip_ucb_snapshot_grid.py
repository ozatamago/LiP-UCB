"""Combine selected LiP-UCB visualization frames into a paper-ready grid."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.image as mpimg
import matplotlib.pyplot as plt


DEFAULT_INPUT_DIR = Path(
    "results/figures/lip_ucb_noisy_suboptimal_1d_zoom_02_04_x035_sigma_0_5/frames"
)
DEFAULT_OUTPUT = Path(
    "results/figures/lip_ucb_noisy_suboptimal_1d_zoom_02_04_x035_sigma_0_5/"
    "snapshots_t001_t036_t037_t055_2x2"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--frames", type=int, nargs=4, default=[1, 36, 37, 55])
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    panel_labels = ["(a)", "(b)", "(c)", "(d)"]

    fig, axes = plt.subplots(2, 2, figsize=(16, 9.2))
    for ax, panel_label, frame_number in zip(
        axes.flat, panel_labels, args.frames, strict=True
    ):
        frame_path = args.input_dir / f"frame_{frame_number:03d}.png"
        if not frame_path.exists():
            raise FileNotFoundError(frame_path)
        ax.imshow(mpimg.imread(frame_path))
        ax.set_title(f"{panel_label} $t={frame_number}$", fontsize=16, pad=8)
        ax.axis("off")

    fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.96, wspace=0.02, hspace=0.12)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output.with_suffix(".png"), dpi=240, bbox_inches="tight")
    fig.savefig(args.output.with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)

    print(args.output.with_suffix(".png"))
    print(args.output.with_suffix(".pdf"))


if __name__ == "__main__":
    main()
