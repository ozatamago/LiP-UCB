"""Main-text (publication) versions of the paired correction GIFs.

Same replays as make_correction_gifs.py (imported, so the data is
identical), redrawn for print readability:

- no suptitle, no annotation boxes, no in-figure prose: every explanation
  lives in the figure caption; the only in-figure text is "t = <round>"
  (axes title) and the x* marker; the "committed" state (the sampling
  location never changes again, from gg_settle_t() on) is described in
  the caption only
- shared 3-entry legend on both GIFs: upper bound / true f / over-estimate
- white true-value circles and per-cell cones removed; ALL noisy
  observations kept (they are data, not decoration)
- y-label "reward"; small canvas (7 x 4.6 in) with enlarged fonts and line
  widths so the frames survive shrinking to \\linewidth in the PDF
- a text-only title card is prepended for stand-alone viewing (supplementary
  material); the film-strip frames for the paper are the plot frames only
- emphasis by TIME, not text: the LiP crossing frame and the GG commit
  frame are shown twice as long

Outputs:
    output/gif/paper_lip_ucb_correction_sigma01.gif
    output/gif/paper_gg_plugin_fixation_sigma01.gif
    (frames also exported to output/gif/paper_frames/ for the film strip)
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from PIL import Image

from make_correction_gifs import (  # noqa: E402
    DELTA,
    F_PLOT,
    FSTAR,
    FSUB,
    GG_K,
    GG_SEED,
    GG_T,
    L,
    SIGMA,
    X_PLOT,
    XSTAR,
    XSUB,
    f_scalar,
    replay_gg,
)
from lipucb.algorithms.gg_ps_plugin import GGPluginPS  # noqa: E402
from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB  # noqa: E402

# Pure-argmax LiP-UCB demo: NO scripted queries at all -- every round uses
# Algorithm 2's argmax rule (random tie-breaking, which the theorem allows).
# Seed 248 is chosen because a strongly over-estimated observation occurs
# NATURALLY at t = 12 (x = 0.7012, y = 0.976, true value 0.641, +0.335) and
# that location is never queried again for the rest of the run, so the
# envelope crossing below it (t = 44) is achieved by nearby samples alone.
LIP_PURE_SEED, LIP_PURE_T, LIP_PURE_OBS_T = 248, 400, 12
LIP_PURE_FRAMES = [1, 5, 12, 25, 44, 70, 100, 150, 250, 400]
LIP_PURE_CROSS_T = 44


def replay_lip_pure():
    _, ns = np.random.SeedSequence(LIP_PURE_SEED).spawn(2)
    rng = np.random.default_rng(ns)
    algo = FaithfulLiPUCB(bounds=((0.0, 1.0),),
                          rng=np.random.default_rng(LIP_PURE_SEED),
                          horizon=LIP_PURE_T, lipschitz_constant=L,
                          sigma=SIGMA, delta=DELTA, tie_break="random")
    grid = algo._grid[:, 0].copy()
    obs, snaps = [], []
    marked = cross_t = None
    i0 = None
    for t in range(1, LIP_PURE_T + 1):
        x = float(algo.pull(t)[0])
        y = f_scalar(x) + rng.normal(0.0, SIGMA)
        algo.receive_reward(t, y)
        obs.append((x, y))
        if t == LIP_PURE_OBS_T:
            marked = (x, y)
            i0 = int(np.argmin(np.abs(grid - x)))
        if cross_t is None and i0 is not None and float(algo._envelope[i0]) < marked[1]:
            cross_t = t
        if t in LIP_PURE_FRAMES:
            snaps.append((t, algo._envelope.copy(), list(obs)))
    requeried = sum(1 for xx, _ in obs[LIP_PURE_OBS_T:] if abs(xx - marked[0]) < 1e-9)
    print(f"LiP pure-argmax demo: marked obs t={LIP_PURE_OBS_T} x={marked[0]:.4f} "
          f"y={marked[1]:.3f} (true {f_scalar(marked[0]):.3f}), cross_t={cross_t}, "
          f"re-queries of marked x after t={LIP_PURE_OBS_T}: {requeried}")
    return grid, snaps, marked


def gg_settle_t() -> int:
    """First round after which the sampled location never changes again.

    The "committed" badge is shown from this round on (NOT from the round
    the algorithm enters its terminal loop): the terminal loop may still
    switch among already-evaluated points while their running averages
    reorder, and the badge should only claim what is visibly final.
    """
    _, ns = np.random.SeedSequence(GG_SEED).spawn(2)
    rng = np.random.default_rng(ns)
    algo = GGPluginPS(bounds=((0.0, 1.0),), rng=np.random.default_rng(0),
                      horizon=GG_T, lipschitz_constant=L, repeats=GG_K)
    qs = []
    for t in range(1, GG_T + 1):
        x = float(algo.pull(t)[0])
        qs.append(x)
        algo.receive_reward(t, f_scalar(x) + rng.normal(0.0, SIGMA))
    changes = [t for t in range(2, GG_T + 1) if qs[t - 1] != qs[t - 2]]
    return changes[-1] if changes else 1

OUT_DIR = Path(__file__).resolve().parents[1] / "output" / "gif"
FRAME_DIR = OUT_DIR / "paper_frames"

ORANGE, BLACK, MAGENTA = "#E66100", "black", "#D81B60"
CYAN, GREEN, BLUE, RED = "#00B7EB", "#19D27D", "#1f77b4", "#D62728"

LEGEND_LIP = [
    Line2D([], [], color=ORANGE, lw=3.0, label="upper bound"),
    Line2D([], [], color=BLACK, lw=2.6, label="true $f$"),
    Line2D([], [], marker="o", ls="", ms=10, color=MAGENTA, mec="black",
           mew=0.6, label="lucky suboptimal observation"),
]
LEGEND_GG = [
    Line2D([], [], color=ORANGE, lw=3.0, label="upper bound"),
    Line2D([], [], color=BLACK, lw=2.6, label="true $f$"),
    Line2D([], [], marker="o", ls="", ms=6, color="#7A7A7A", mec="black",
           mew=0.4, label="noisy observation"),
    Line2D([], [], marker="o", ls="", ms=8, color=BLUE, mec="black",
           mew=0.6, label="empirical mean (large = current point)"),
    Line2D([], [], color=RED, ls="--", lw=1.6,
           label="best empirical mean"),
    Patch(facecolor=RED, alpha=0.18, label="coverage violation: $U < f$"),
    Line2D([], [], marker="^", ls="", ms=8, color="#2CA02C",
           label="surviving candidate"),
    Line2D([], [], marker="x", ls="", ms=8, mew=1.8, color="gray",
           label="rejected candidate"),
]

plt.rcParams.update({
    "axes.labelsize": 16,
    "xtick.labelsize": 14,
    "ytick.labelsize": 14,
})


def _frame_base(ax, t, legend, *, show_legend=True):
    ax.set_title(f"$t = {t}$", loc="left", fontsize=18, pad=10)
    ax.axvline(XSTAR, color="black", ls=":", lw=1.2, alpha=0.45)
    ax.annotate("$x^\\star$", xy=(XSTAR, -0.018), xycoords=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=14, color="black",
                annotation_clip=False)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.15, 1.06)
    ax.set_xlabel("$x$")
    ax.set_ylabel("reward")
    ax.grid(True, alpha=0.22)
    if show_legend:
        # The animated GIF remains self-contained. Paper stills omit this
        # repeated panel legend and use one complete shared legend in LaTeX.
        leg = ax.legend(handles=legend, loc="lower left", fontsize=12,
                        framealpha=1.0, facecolor="white", edgecolor="0.7")
        leg.set_zorder(50)
        leg.get_frame().set_alpha(1.0)


def _obs_layer(ax, obs):
    xs = np.array([o[0] for o in obs])
    ys = np.array([o[1] for o in obs])
    ax.scatter(xs, ys, s=20, color="#7A7A7A", edgecolors="black",
               linewidths=0.3, zorder=6)


def draw_lip(fig, ax, grid, snap, marked, *, show_legend=True):
    t, env, obs = snap
    ax.clear()
    env_plot = np.interp(X_PLOT, grid, env)
    ax.fill_between(X_PLOT, F_PLOT, env_plot, color="#999999", alpha=0.12, lw=0)
    ax.plot(X_PLOT, F_PLOT, color=BLACK, lw=2.6, zorder=3)
    ax.plot(X_PLOT, env_plot, color=ORANGE, lw=3.0, zorder=4)
    _obs_layer(ax, obs)
    if t >= LIP_PURE_OBS_T:
        ax.scatter([marked[0]], [marked[1]], s=130, color=MAGENTA,
                   edgecolors="black", linewidths=0.9, zorder=11)
    _frame_base(ax, t, LEGEND_LIP, show_legend=show_legend)


def _gg_status(t, stats):
    """Return a concise state transition for the stand-alone GG GIF."""
    pts = sorted(stats)
    x_left = min(pts, key=lambda x: abs(x - 0.317))
    x_right = min(pts, key=lambda x: abs(x - 0.662))
    mu_left = stats[x_left][1]
    mu_right = stats[x_right][1]
    if t == 17:
        return "First sample at $x=0.662$"
    if t == 21:
        return ("Candidate set becomes empty; terminal loop begins\n"
                f"$\\widehat{{\\mu}}(0.662)={mu_right:.3f}$")
    if t == 31:
        return (f"$\\widehat{{\\mu}}(0.662)={mu_right:.3f}"
                f" < \\widehat{{\\mu}}(0.317)={mu_left:.3f}$")
    if t == 32:
        return "Sampling switches to $x=0.317$"
    if t == GG_T:
        return ("Only $x=0.317$ sampled since $t=32$\n"
                f"$\\widehat{{\\mu}}(0.317)={mu_left:.3f}$")
    return None


def draw_gg(fig, ax, snap, *, show_legend=True, show_status=True):
    t, stats, committed, obs = snap
    ax.clear()
    pts = sorted(stats)
    means = [stats[x][1] for x in pts]
    best = max(means)
    xs_arr, mu_arr = np.array(pts), np.array(means)
    env = np.min(mu_arr[None, :] + L * np.abs(X_PLOT[:, None] - xs_arr[None, :]),
                 axis=1)
    ax.fill_between(X_PLOT, env, F_PLOT, where=F_PLOT > env + 1e-9,
                    color=RED, alpha=0.18, lw=0, zorder=2.5)
    ax.plot(X_PLOT, F_PLOT, color=BLACK, lw=2.6, zorder=3)
    ax.plot(X_PLOT, env, color=ORANGE, lw=3.0, zorder=4)
    ax.axhline(best, color=RED, ls="--", lw=1.6, alpha=0.9)
    _obs_layer(ax, obs)
    fade = 0.35 if committed else 1.0
    ax.scatter(pts, means, s=52, color=BLUE, edgecolors="black",
               linewidths=0.6, zorder=7, alpha=fade)
    for xl, xr in zip(pts[:-1], pts[1:]):
        fl, fr = stats[xl][1], stats[xr][1]
        s = 0.5 * (fl + fr + L * (xr - xl))
        xc = min(max(0.5 * ((xl + xr) + (fr - fl) / L), xl), xr)
        if s > best and not committed:
            ax.plot([xc], [s], "^", color="#2CA02C", ms=9, zorder=6)
        else:
            ax.plot([xc], [s], "x", color="gray", ms=8, mew=2.0,
                    alpha=0.9 * fade, zorder=6)
    cur = obs[-1][0]  # the point sampled in round t
    if cur in stats:
        ax.scatter([cur], [stats[cur][1]], s=80, color=BLUE,
                   edgecolors="black", linewidths=0.7, zorder=11)
    _frame_base(ax, t, LEGEND_GG, show_legend=show_legend)
    status = _gg_status(t, stats) if show_status else None
    if status is not None:
        ax.text(0.985, 0.965, status, transform=ax.transAxes,
                ha="right", va="top", fontsize=11.5, linespacing=1.25,
                bbox=dict(boxstyle="round,pad=0.28", facecolor="white",
                          edgecolor="0.45", alpha=0.96),
                zorder=60)


def title_card(fig, ax, lines, *, legend=None):
    ax.clear()
    ax.axis("off")
    title_y, subtitle_y, summary_y = ((0.74, 0.60, 0.46)
                                      if legend is not None
                                      else (0.60, 0.40, 0.24))
    ax.text(0.5, title_y, lines[0], transform=ax.transAxes, fontsize=17,
            ha="center", va="center", weight="bold")
    ax.text(0.5, subtitle_y, lines[1], transform=ax.transAxes, fontsize=13,
            ha="center", va="center")
    ax.text(0.5, summary_y, lines[2], transform=ax.transAxes, fontsize=12,
            ha="center", va="center", color="#555555", linespacing=1.6)
    if legend is not None:
        leg = ax.legend(handles=legend, loc="lower center",
                        bbox_to_anchor=(0.5, -0.02), ncol=2, fontsize=9.2,
                        frameon=True, framealpha=1.0, facecolor="white",
                        edgecolor="0.7", alignment="left")
        leg.set_zorder(50)


def save(fig, draws, durations, name, *, paper_draws=None):
    FRAME_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, draw_one in enumerate(draws):
        draw_one()
        p = FRAME_DIR / f"{name}_{i:02d}.png"
        fig.savefig(p, dpi=110)
        paths.append(p)
    imgs = [Image.open(p).convert("P", palette=Image.ADAPTIVE, colors=256)
            for p in paths]
    out = OUT_DIR / f"{name}.gif"
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=durations,
                 loop=0, optimize=False)
    if paper_draws is not None:
        if len(paper_draws) != len(paths):
            raise ValueError("paper_draws must have the same length as draws")
        # Overwrite only the exported paper stills. The GIF above is assembled
        # from the self-contained frames with their per-frame legends.
        for p, draw_one in zip(paths, paper_draws):
            draw_one()
            fig.savefig(p, dpi=110)
    print(f"saved {out} ({len(imgs)} frames; stills in {FRAME_DIR})")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    grid, lip_snaps, marked = replay_lip_pure()
    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    plt.subplots_adjust(top=0.885, bottom=0.135, left=0.105, right=0.975)
    draws = [lambda: title_card(fig, ax, (
        "LiP-UCB (faithful Algorithm 2, argmax rule only)",
        f"two-peak instance, $\\sigma={SIGMA}$, $L={L:g}$",
        "a naturally over-estimated observation ($t=12$, $x=0.70$)\n"
        "is invalidated by nearby samples, never re-queried",
    ))]
    draws += [
        (lambda s: (lambda: draw_lip(fig, ax, grid, s, marked)))(s)
        for s in lip_snaps
    ]
    paper_draws = [draws[0]] + [
        (lambda s: (lambda: draw_lip(
            fig, ax, grid, s, marked, show_legend=False)))(s)
        for s in lip_snaps
    ]
    dur = [2200] + [1300] * len(lip_snaps)
    ci = next((i for i, s in enumerate(lip_snaps) if s[0] == LIP_PURE_CROSS_T),
              None)
    if ci is not None:
        dur[ci + 1] = 2600
    dur[-1] = 3200
    save(fig, draws, dur, "paper_lip_ucb_correction_sigma01",
         paper_draws=paper_draws)
    plt.close(fig)

    gg_snaps, commit_t = replay_gg()
    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    plt.subplots_adjust(top=0.885, bottom=0.135, left=0.105, right=0.975)
    draws = [lambda: title_card(fig, ax, (
        "Plug-in Piyavskii–Shubert (repeated sampling)",
        f"same instance and noise scale, $K={GG_K}$ samples per query",
        "an over-estimated average empties the candidate set;\n"
        "pruned regions are never rebuilt",
    ), legend=LEGEND_GG)]
    print(f"GG settle_t (last sampling-location change) = {gg_settle_t()}")
    draws += [
        (lambda s: (lambda: draw_gg(
            fig, ax, s, show_legend=False, show_status=True)))(s)
        for s in gg_snaps
    ]
    paper_draws = [draws[0]] + [
        (lambda s: (lambda: draw_gg(
            fig, ax, s, show_legend=False, show_status=False)))(s)
        for s in gg_snaps
    ]
    dur = [4000] + [1300] * len(gg_snaps)
    emphasis_ms = {17: 2200, 21: 3200, 31: 3200, 32: 2800}
    for i, snap in enumerate(gg_snaps, start=1):
        if snap[0] in emphasis_ms:
            dur[i] = emphasis_ms[snap[0]]
    dur[-1] = 3200
    save(fig, draws, dur, "paper_gg_plugin_fixation_sigma01",
         paper_draws=paper_draws)
    plt.close(fig)


if __name__ == "__main__":
    main()
