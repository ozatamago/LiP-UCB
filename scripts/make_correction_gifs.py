"""Paired animations in the format of the original Figure-2 GIF family.

Both GIFs use the SAME instance, the same noise scale, and the same first
query (the suboptimal peak), and both are drawn with the same panel layout:

    f(x) = 0.25 + 0.5 * max(1 - 2|x - 0.28|, 0.82 - 2|x - 0.72|)

so f in [0.25, 0.75] with the global peak 0.75 at x* = 0.28, a suboptimal
peak 0.66 at 0.72, and L = 1. The range compression matters: with f* = 1
the clipped envelope fbar_t = min{1, ...} sits at its ceiling for hundreds
of rounds at sigma = 0.1 (the theorem-calibrated width gamma plus the cell
bias L r_0 exceeds 1 - f), so nothing is visible. Compressing the range
makes the same theorem-calibrated envelope informative within ~20 rounds.

GIF 1 (LiP-UCB, faithful Algorithm 2): the upper envelope over the
suboptimal peak descends from the ceiling toward the true value because
observations at NEARBY locations propagate through Lipschitz continuity --
the point is re-evaluated by its neighbourhood, never re-sampled itself.

GIF 2 (plug-in Piyavskii-Shubert, Gokcesu-Gokcesu Algorithm 1 + Theorem 7):
a noise-inflated average at the suboptimal peak prunes the interval that
contains x*; the candidate list empties and the algorithm commits to the
suboptimal peak forever. Its own estimate is corrected by re-sampling, but
the pruned global peak is never measured again.

Outputs:
    output/gif/lip_ucb_correction_two_peak_sigma01.gif
    output/gif/gg_plugin_no_correction_two_peak_sigma01.gif
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from PIL import Image

from lipucb.algorithms.gg_ps_plugin import GGPluginPS
from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB

L, SIGMA, DELTA = 1.0, 0.1, 0.05
XSTAR, XSUB = 0.28, 0.72
FSTAR = 0.75
# LiP-UCB demo: seed 120 -- the FIRST observation at 0.72 is over-estimated
# by +0.259 (observed 0.919, true 0.660). The first N_FORCED queries follow a
# fixed schedule of NEARBY points (0.72 itself is never re-sampled after
# t = 1), as in the original Figure-2 GIF; afterwards the argmax rule takes
# over. The envelope at 0.72 crosses BELOW the lucky observation early on.
LIP_SEED, LIP_T, N_FORCED = 120, 400, 60
# non-zero offsets only: the over-estimated point itself is never re-queried
LIP_OFFS = [0.008, -0.01, 0.018, -0.02, 0.025, -0.027, 0.012, -0.006,
            0.022, -0.015, 0.005, -0.024, 0.015, -0.003]
# GG demo: seed 334 / K=4 commits at t=21 to x=0.662 whose AVERAGE 0.771
# exceeds even f* = 0.75 (over-estimated by +0.169; frozen gap 0.148)
GG_SEED, GG_K, GG_T = 334, 4, 300
GG_FRAMES = [4, 8, 12, 16, 17, 21, 31, 32, 40, 80, 160, 300]

XLIM = (0.0, 1.0)
YLIM = (0.15, 1.06)
OUT_DIR = Path(__file__).resolve().parents[1] / "output" / "gif"


def f_scalar(v: float) -> float:
    base = max(1.0 - 2.0 * abs(v - 0.28), 0.82 - 2.0 * abs(v - 0.72))
    return 0.25 + 0.5 * base


def f_vec(xs: np.ndarray) -> np.ndarray:
    base = np.maximum(1.0 - 2.0 * np.abs(xs - 0.28), 0.82 - 2.0 * np.abs(xs - 0.72))
    return 0.25 + 0.5 * base


FSUB = f_scalar(XSUB)
X_PLOT = np.linspace(*XLIM, 801)
F_PLOT = f_vec(X_PLOT)


def _base_axes(ax, obs, latest, gap_x, gap_lo, gap_hi, marked, title):
    """Panel elements shared by both animations (original GIF layout).

    marked = (x, y) of the point whose over-estimate drives the story
    (LiP-UCB: the forced first query; GG: the current best evaluation).
    The cyan bar spans [gap_lo, gap_hi] at gap_x: the algorithm's current
    upper value for that location versus its true value.
    """
    ax.plot(X_PLOT, F_PLOT, color="black", lw=2.0, zorder=3)
    if obs:
        xs = np.array([o[0] for o in obs])
        ax.scatter(xs, f_vec(xs), s=42, facecolor="white", edgecolors="black",
                   linewidths=0.8, zorder=5)
        ax.scatter(xs, np.array([o[1] for o in obs]), s=30, color="#7A7A7A",
                   edgecolors="black", linewidths=0.4, zorder=6)
    ax.scatter([marked[0]], [marked[1]], s=115, color="#D81B60",
               edgecolors="black", linewidths=0.8, zorder=8)
    if latest is not None:
        ax.scatter([latest[0]], [f_scalar(latest[0])], s=100, color="#00B7EB",
                   edgecolors="black", linewidths=0.8, zorder=9)
    ax.scatter([XSUB], [FSUB], s=170, marker="*", color="#19D27D",
               edgecolors="black", linewidths=0.8, zorder=10)
    if gap_hi > gap_lo + 1e-9:
        ax.vlines(gap_x, gap_lo, gap_hi, color="#00B7EB", lw=2.6, alpha=0.95,
                  zorder=4)
    ax.axvline(XSTAR, color="#19D27D", ls="--", lw=1.3, alpha=0.65)
    ax.annotate("$x^\\star$", (XSTAR, 1.02), ha="center", fontsize=11,
                color="#0F8B54")
    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)
    ax.set_xlabel("$x$", fontsize=13)
    ax.grid(True, alpha=0.25)
    ax.set_title(title, fontsize=11.5, pad=7)


LEGEND_COMMON = [
    Line2D([], [], color="black", lw=2.0, label="true reward $f$"),
    Line2D([], [], marker="o", ls="", ms=6, mfc="white", mec="black",
           label="true values at samples"),
    Line2D([], [], marker="o", ls="", ms=5.5, color="#7A7A7A", mec="black",
           label="noisy observations"),
    Line2D([], [], marker="o", ls="", ms=9, color="#D81B60", mec="black",
           label="over-estimated observation"),
    Line2D([], [], marker="o", ls="", ms=8.5, color="#00B7EB", mec="black",
           label="newest sample"),
    Line2D([], [], marker="*", ls="", ms=13, color="#19D27D", mec="black",
           label="suboptimal peak (true value)"),
    Line2D([], [], color="#00B7EB", lw=2.6,
           label="algorithm's upper value $-$ true value"),
]


# ----------------------------------------------------------------- GIF 1
def replay_lip():
    _, ns = np.random.SeedSequence(LIP_SEED).spawn(2)
    rng = np.random.default_rng(ns)
    algo = FaithfulLiPUCB(bounds=((0.0, 1.0),), rng=np.random.default_rng(LIP_SEED),
                          horizon=LIP_T, lipschitz_constant=L, sigma=SIGMA,
                          delta=DELTA)
    grid = algo._grid[:, 0].copy()
    isub = int(np.argmin(np.abs(grid - XSUB)))
    obs, snaps = [], []
    y_first = cross_t = hit_t = None
    records = {}
    for t in range(1, LIP_T + 1):
        if t == 1:
            x = np.array([XSUB])  # the over-estimated observation
            algo._last_point = x
        elif t <= N_FORCED:
            v = min(max(XSUB + LIP_OFFS[(t - 2) % len(LIP_OFFS)], 0.0), 1.0)
            x = np.array([v])
            algo._last_point = x
        else:
            x = algo.pull(t)
            if hit_t is None and abs(float(x[0]) - XSTAR) <= 0.03:
                hit_t = t
        y = f_scalar(float(x[0])) + rng.normal(0.0, SIGMA)
        if t == 1:
            y_first = float(y)
        algo.receive_reward(t, y)
        obs.append((float(x[0]), float(y)))
        if cross_t is None and float(algo._envelope[isub]) < y_first:
            cross_t = t
        records[t] = (algo._envelope.copy(), list(obs),
                      [(m, flat, algo._stats[m][flat][0],
                        algo._stats[m][flat][1] / algo._stats[m][flat][0])
                       for m in range(algo.M + 1) for flat in algo._stats[m]])
    frames = sorted({1, 4, cross_t, 15, 35, N_FORCED, hit_t or 100, 150, 250,
                     LIP_T})
    snaps = [(t, *records[t]) for t in frames if t in records]
    print(f"LiP demo: y_first={y_first:.3f} (true {FSUB:.3f}), "
          f"cross_t={cross_t}, hit_t={hit_t}")
    return algo, grid, snaps, y_first, cross_t


def draw_lip(fig, ax, algo, grid, snap, y_first, cross_t):
    t, env, obs, cells = snap
    ax.clear()
    # per-cell propagated upper cones (faint), like the original GIF
    for m, flat, n, mean in cells:
        k_m, r_m = algo.k[m], algo.radii[m]
        z = (flat + 0.5) / k_m
        cone = mean + algo._gamma(int(n), t) + L * r_m + L * np.abs(X_PLOT - z)
        ax.plot(X_PLOT, np.minimum(cone, 1.0), color="#E66100", lw=0.5, alpha=0.10)
    env_plot = np.interp(X_PLOT, grid, env)
    ax.fill_between(X_PLOT, F_PLOT, env_plot, color="#999999", alpha=0.13, lw=0)
    ax.plot(X_PLOT, env_plot, color="#E66100", lw=2.6, zorder=3.5)
    env_sub = float(np.interp(XSUB, grid, env))
    env_star = float(np.interp(XSTAR, grid, env))
    phase = "scheduled nearby queries" if t <= N_FORCED else "argmax queries"
    _base_axes(ax, obs, obs[-1], XSUB, FSUB, env_sub, (obs[0][0], obs[0][1]),
               f"$t={t}$ ({phase})   upper bound at $0.72$: {env_sub:.3f}   "
               f"lucky observation: {y_first:.3f}   true: {FSUB:.2f}")
    if cross_t is not None and t >= cross_t:
        ax.annotate(
            f"upper bound $<$ lucky observation since $t={cross_t}$:\n"
            "the over-estimate is OVERRULED by nearby samples\n"
            "($0.72$ itself was never re-queried after $t=1$)",
            (XSUB, env_sub), xytext=(0.035, 0.86), textcoords="axes fraction",
            fontsize=9.5, color="#B3005E",
            bbox=dict(boxstyle="round,pad=0.32", fc="white", ec="#D81B60",
                      alpha=0.97),
            arrowprops=dict(arrowstyle="->", color="#D81B60", shrinkB=6),
            zorder=30)
    ax.set_ylabel("reward / envelope", fontsize=13)
    handles = [Line2D([], [], color="#E66100", lw=2.6,
                      label="LiP-UCB upper envelope $\\overline{f}_t$"),
               Line2D([], [], color="#E66100", lw=0.8, alpha=0.5,
                      label="propagated cone of one active cell")] + LEGEND_COMMON
    ax.legend(handles=handles, loc="lower left", fontsize=8.0, framealpha=0.93,
              ncol=2)
    fig.suptitle(
        "LiP-UCB (faithful Alg. 2), $\\sigma=0.1$, $L=1$: the upper bound at the "
        "over-estimated point is pushed BELOW its lucky observation\n"
        f"(queries $t\\leq{N_FORCED}$ follow a fixed schedule of nearby points; "
        "$0.72$ itself is never re-sampled -- corrections arrive only through "
        "Lipschitz propagation)",
        fontsize=11.5, y=0.98)


# ----------------------------------------------------------------- GIF 2
def replay_gg():
    _, ns = np.random.SeedSequence(GG_SEED).spawn(2)
    rng = np.random.default_rng(ns)
    algo = GGPluginPS(bounds=((0.0, 1.0),), rng=np.random.default_rng(0),
                      horizon=GG_T, lipschitz_constant=L, repeats=GG_K)
    obs, snaps, commit_t = [], [], None
    for t in range(1, GG_T + 1):
        x = algo.pull(t)
        y = f_scalar(float(x[0])) + rng.normal(0.0, SIGMA)
        algo.receive_reward(t, y)
        obs.append((float(x[0]), float(y)))
        if algo._committed and commit_t is None:
            commit_t = t
        if t in GG_FRAMES:
            stats = {xx: (n, s / n) for xx, (n, s) in algo._stats.items()}
            snaps.append((t, stats, algo._committed, list(obs)))
    return snaps, commit_t


def draw_gg(fig, ax, snap, commit_t):
    t, stats, committed, obs = snap
    ax.clear()
    pts = sorted(stats)
    means = [stats[x][1] for x in pts]
    best = max(means)
    fade = 0.32 if committed else 1.0

    # Plug-in Lipschitz upper envelope from the AVERAGED evaluations,
    # U(x) = min_i (mean_i + L |x - x_i|) -- drawn on every frame, in the
    # same style as LiP-UCB's envelope. The candidate scores are exactly
    # its interval maxima. Because the averages carry NO confidence width,
    # U can dip BELOW the true f (coverage violation, shaded): that is the
    # region the pruning rule then discards.
    xs_arr = np.array(pts)
    mu_arr = np.array(means)
    env = np.min(mu_arr[None, :] + L * np.abs(X_PLOT[:, None] - xs_arr[None, :]),
                 axis=1)
    ax.fill_between(X_PLOT, env, F_PLOT, where=F_PLOT > env + 1e-9,
                    color="#D62728", alpha=0.20, lw=0, zorder=2.5)
    ax.plot(X_PLOT, env, color="#E66100", lw=2.6, zorder=3.5)

    ax.axhline(best, color="#D62728", ls="--", lw=1.3,
               alpha=0.55 if committed else 1.0)
    ax.scatter(pts, means, s=54, color="#1f77b4", edgecolors="black",
               linewidths=0.6, zorder=7, alpha=fade if committed else 1.0)
    n_adm = n_pruned = 0
    for xl, xr in zip(pts[:-1], pts[1:]):
        fl, fr = stats[xl][1], stats[xr][1]
        s = 0.5 * (fl + fr + L * (xr - xl))
        xc = min(max(0.5 * ((xl + xr) + (fr - fl) / L), xl), xr)
        if s > best and not committed:
            ax.plot([xc], [s], "^", color="#2CA02C", ms=8, zorder=6)
            n_adm += 1
        else:
            ax.plot([xc], [s], "x", color="gray", ms=7, alpha=0.85 * fade, zorder=6)
            n_pruned += 1
    inc = max(stats, key=lambda k: stats[k][1])
    inc_mean, inc_true = stats[inc][1], f_scalar(inc)
    _base_axes(ax, obs, obs[-1], inc, min(inc_mean, inc_true),
               max(inc_mean, inc_true), (inc, inc_mean),
               (f"$t={t}$   $X$: EMPTY $\\rightarrow$ committed to $x={inc:.3f}$ "
                f"forever   |   its average {inc_mean:.3f} vs true "
                f"{inc_true:.3f}   |   pruned: {n_pruned}"
                if committed else
                f"$t={t}$   evaluated: {len(pts)}   candidates in $X$: {n_adm}   "
                f"pruned: {n_pruned}   |   best evaluation: {inc_mean:.3f} at "
                f"$x={inc:.3f}$ (true {inc_true:.3f})"))
    if committed:
        ax.scatter([inc], [inc_mean], s=230, facecolor="none",
                   edgecolors="#D62728", linewidths=2.4, zorder=11)
        note_star = ("its average even exceeds $f(x^\\star)=0.75$!\n"
                     if inc_mean > FSTAR else "")
        ax.annotate(
            "FIXATES forever on this over-estimated point\n"
            f"(average {inc_mean:.3f} vs true {f_scalar(inc):.3f}; "
            f"{note_star}"
            f"gap to $f(x^\\star)$ frozen at {FSTAR - f_scalar(inc):.3f}; "
            "$x^\\star$ pruned, never measured again)",
            (inc, inc_mean), xytext=(0.03, 0.86),
            textcoords="axes fraction", fontsize=9.3, color="#D62728",
            bbox=dict(boxstyle="round,pad=0.32", fc="white", ec="#D62728",
                      alpha=0.97),
            arrowprops=dict(arrowstyle="->", color="#D62728", shrinkB=10),
            zorder=30)
    ax.set_ylabel("reward / scores", fontsize=13)
    handles = [
        Line2D([], [], color="#E66100", lw=2.6,
               label="plug-in upper envelope from averages (NO confidence width)"),
        Patch(fc="#D62728", alpha=0.20,
              label="true $f$ ABOVE the envelope (coverage violated)"),
        Line2D([], [], color="#1f77b4", marker="o", ls="", ms=7, mec="black",
               label=f"averaged evaluation ($K={GG_K}$ samples)"),
        Line2D([], [], color="#2CA02C", marker="^", ls="", ms=7,
               label="candidate = interval max of the envelope (in $X$)"),
        Line2D([], [], color="gray", marker="x", ls="", ms=7,
               label="pruned candidate (irreversible)"),
        Line2D([], [], color="#D62728", ls="--", lw=1.3,
               label="best evaluation (pruning threshold)"),
    ] + [LEGEND_COMMON[0], LEGEND_COMMON[1], LEGEND_COMMON[2],
         Line2D([], [], marker="o", ls="", ms=9, color="#D81B60", mec="black",
                label="over-estimated averaged evaluation"),
         LEGEND_COMMON[4], LEGEND_COMMON[5], LEGEND_COMMON[6]]
    ax.legend(handles=handles, loc="lower left", fontsize=8.0, framealpha=0.93,
              ncol=2)
    fig.suptitle(
        f"Plug-in Piyavskii--Shubert (GG Alg. 1 + Thm. 7, $K={GG_K}$), "
        "$\\sigma=0.1$, $L=1$: a noise-inflated average prunes the interval "
        "containing $x^\\star$\n"
        "(its own estimate is corrected by re-sampling, but the pruned global "
        "peak is never measured again)",
        fontsize=11.5, y=0.98)


def save_gif(fig, draw_one, n_frames, name, durations):
    tmp = OUT_DIR / f"_frames_{name}"
    tmp.mkdir(parents=True, exist_ok=True)
    paths = []
    for i in range(n_frames):
        draw_one(i)
        p = tmp / f"f_{i:02d}.png"
        fig.savefig(p, dpi=105)
        paths.append(p)
    imgs = [Image.open(p).convert("P", palette=Image.ADAPTIVE, colors=256)
            for p in paths]
    out = OUT_DIR / f"{name}.gif"
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=durations,
                 loop=0, optimize=False)
    for p in paths:
        p.unlink()
    tmp.rmdir()
    print(f"saved {out} ({len(imgs)} frames)")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    algo, grid, lip_snaps, y_first, cross_t = replay_lip()
    fig, ax = plt.subplots(figsize=(12.2, 6.6))
    plt.subplots_adjust(top=0.855, bottom=0.09, left=0.075, right=0.98)
    dur = [1500] * len(lip_snaps)
    cross_idx = next((i for i, sn in enumerate(lip_snaps) if sn[0] == cross_t), None)
    if cross_idx is not None:
        dur[cross_idx] = 2600
    dur[-1] = 3200
    save_gif(fig,
             lambda i: draw_lip(fig, ax, algo, grid, lip_snaps[i], y_first,
                                cross_t),
             len(lip_snaps), "lip_ucb_correction_two_peak_sigma01", dur)
    plt.close(fig)

    gg_snaps, commit_t = replay_gg()
    fig, ax = plt.subplots(figsize=(12.2, 6.6))
    plt.subplots_adjust(top=0.855, bottom=0.09, left=0.075, right=0.98)
    dur = [1500] * len(gg_snaps)
    commit_idx = next((i for i, s in enumerate(gg_snaps) if s[2]), None)
    if commit_idx is not None:
        dur[commit_idx] = 2600
    dur[-1] = 3200
    save_gif(fig, lambda i: draw_gg(fig, ax, gg_snaps[i], commit_t),
             len(gg_snaps), "gg_plugin_no_correction_two_peak_sigma01", dur)
    plt.close(fig)


if __name__ == "__main__":
    main()
