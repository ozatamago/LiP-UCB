"""Animate the GG plug-in PS pruning/commit freeze on two_peak_1d.

Output: output/gif/gg_plugin_freeze_two_peak_1d_sigma1_seed0.gif
Every frame was reviewed for label/margin collisions before adoption.

Fixes vs v1:
- suptitle no longer collides with the axes title (top margin + smaller font)
- full legend: admitted candidate (green ^), pruned candidate (gray x),
  committed point (red circle), via proxy artists, identical on all frames
- bottom panel zooms on the exploration phase before the commit, then
  switches once to the full horizon so the linear freeze is visible
- commit annotations get white background boxes; x* label raised
- last frame held (duplicated) so the final state is readable
"""
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "src"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.lines import Line2D

from lipucb.algorithms.gg_ps_plugin import GGPluginPS
from lipucb.benchmarks.functions_1d import TwoPeak1D

T, K, SIGMA, SEED = 100_000, 465, 1.0, 0
bench = TwoPeak1D()
L = 1.0

# ---------------------------------------------------------------- replay
_, noise_seed = np.random.SeedSequence(SEED).spawn(2)
nrng = np.random.default_rng(noise_seed)
algo = GGPluginPS(bounds=((0.0, 1.0),), rng=np.random.default_rng(0),
                  horizon=T, repeats=K)
cum = np.empty(T)
running = 0.0
snapshots = []
commit_t = None
checkpoints: set[int] = set()


def _snap(t):
    stats = {xx: (n, s / n) for xx, (n, s) in algo._stats.items()}
    snapshots.append((t, stats, algo._committed,
                      max(stats, key=lambda k: stats[k][1])))


for t in range(1, T + 1):
    x = algo.pull(t)
    fx = bench.evaluate(x)
    algo.receive_reward(t, fx + nrng.normal(0.0, SIGMA))
    running += 1.0 - fx
    cum[t - 1] = running
    finalized = algo._current is None and not algo._committed
    just_committed = algo._committed and commit_t is None
    if just_committed:
        commit_t = t
        # post-commit checkpoints, captured DURING the replay so that the
        # displayed sample counts and running averages are those of time t
        checkpoints = {min(commit_t + 20_000, T), min(commit_t + 45_000, T), T}
    if finalized or just_committed or t in checkpoints:
        _snap(t)
snapshots += [snapshots[-1]] * 2  # hold the final frame

# incumbent's average at the commit moment (start of the correction arrow)
_commit_idx = next(i for i, s in enumerate(snapshots) if s[2])
_inc0 = snapshots[_commit_idx][3]
COMMIT_MEAN = snapshots[_commit_idx][1][_inc0][1]

frozen_x = snapshots[-1][3]
frozen_gap = 1.0 - bench.evaluate([frozen_x])
ZOOM_T = 12_000  # exploration-phase zoom for the regret panel
print(f"commit t={commit_t}, frozen x={frozen_x:.4f}, gap={frozen_gap:.4f}")

# ---------------------------------------------------------------- figure
xs_plot = np.linspace(0, 1, 601)
f_plot = np.array([bench.evaluate([v]) for v in xs_plot])

fig, (ax, axr) = plt.subplots(
    2, 1, figsize=(9, 6.8), gridspec_kw={"height_ratios": [2.1, 1.0]})
plt.subplots_adjust(hspace=0.38, top=0.855, bottom=0.09, left=0.09, right=0.97)

LEGEND = [
    Line2D([], [], color="k", lw=1.6, label="true $f$"),
    Line2D([], [], color="tab:blue", marker="o", ls="", ms=5,
           label="averaged evaluation ($K=465$ samples)"),
    Line2D([], [], color="tab:green", marker="^", ls="", ms=6,
           label="candidate score (in $X$)"),
    Line2D([], [], color="gray", marker="x", ls="", ms=6,
           label="pruned candidate (irreversible)"),
    Line2D([], [], color="tab:red", ls="--", lw=1.2,
           label="best evaluation (pruning threshold)"),
    Line2D([], [], color="tab:red", marker="o", ls="", ms=9, mfc="none", mew=2,
           label="committed point"),
]


def draw(i):
    t, stats, committed, incumbent = snapshots[i]
    ax.clear()
    axr.clear()

    ax.plot(xs_plot, f_plot, "k-", lw=1.6)
    pts = sorted(stats)
    means = [stats[x][1] for x in pts]
    best = max(means)
    # In the commit phase the exploration state is FROZEN: fade every
    # exploration artifact so continued sampling cannot be mistaken for
    # continued exploration.
    fade = 0.30 if committed else 1.0
    ax.axhline(best, color="tab:red", ls="--", lw=1.2, alpha=0.5 * fade + 0.5 * (not committed))
    ax.plot(pts, means, "o", color="tab:blue", ms=5, alpha=fade)

    admitted = pruned = 0
    for xl, xr in zip(pts[:-1], pts[1:]):
        fl, fr = stats[xl][1], stats[xr][1]
        s = 0.5 * (fl + fr + L * (xr - xl))
        xc = min(max(0.5 * ((xl + xr) + (fr - fl) / L), xl), xr)
        if s > best and not committed:
            ax.plot([xl, xc, xr], [fl, s, fr], color="tab:green", lw=0.9,
                    alpha=0.6)
            ax.plot([xc], [s], "^", color="tab:green", ms=6)
            admitted += 1
        else:
            ax.plot([xc], [s], "x", color="gray", ms=6, alpha=0.85 * fade)
            pruned += 1

    ax.axvline(0.3, color="k", ls=":", lw=0.8, alpha=0.6)
    ax.annotate("$x^\\star$", (0.3, 1.10), ha="center", fontsize=10)
    if committed:
        n_inc, mean_inc = stats[incumbent]
        fx_inc = bench.evaluate([incumbent])
        # marker at the MEASURED average (what the algorithm sees), with a
        # thin stem down to the true value (the frozen per-round regret gap
        # is measured against the truth, not the estimate)
        ax.plot([incumbent, incumbent], [fx_inc, mean_inc], "-",
                color="tab:red", lw=1.0, alpha=0.7)
        ax.plot([incumbent], [mean_inc], "o", ms=13, mfc="none",
                mec="tab:red", mew=2.2)
        ax.annotate(
            "COMMIT PHASE: re-samples only already-measured points\n"
            f"best measured value ${COMMIT_MEAN:.3f}"
            f"\\rightarrow{mean_inc:.4f}$ -- estimates DO get corrected --\n"
            "but $X$ stays EMPTY: no NEW location is ever measured\n"
            f"$\\Rightarrow$ gap to $f(x^\\star)$ frozen at "
            f"{1 - fx_inc:.3f} $\\Rightarrow$ regret grows linearly",
            (incumbent, mean_inc), xytext=(0.47, 0.66),
            textcoords="axes fraction", fontsize=9.2, color="tab:red",
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="tab:red",
                      alpha=0.95),
            arrowprops=dict(arrowstyle="->", color="tab:red",
                            shrinkB=8))
        status = (f"$t={t:,}$   candidate list $X$: EMPTY $\\rightarrow$ "
                  "terminal commit loop (Alg. 1, lines 10-11)")
    else:
        status = (f"$t={t:,}$   evaluated: {len(pts)}   candidates in $X$: "
                  f"{admitted}   pruned: {pruned}")
    ax.set_title(status, fontsize=10.5, pad=6)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(0.30, 1.30)
    ax.set_ylabel("$f$ / scores")
    ax.legend(handles=LEGEND, loc="lower right", fontsize=7.3,
              framealpha=0.95)

    # --- regret panel: zoom during exploration, full horizon after commit
    show_T = ZOOM_T if not committed else T
    tt = np.arange(1, min(t, show_T) + 1, 25)
    axr.plot(tt, cum[tt - 1], color="tab:orange", lw=1.6)
    axr.set_xlim(0, show_T)
    ymax = cum[min(show_T, T) - 1] * 1.12 if not committed else cum[-1] * 1.06
    axr.set_ylim(0, max(ymax, 1.0))
    if committed and t >= commit_t:
        axr.axvline(commit_t, color="tab:red", ls="--", lw=1.0)
        axr.annotate(
            f"commit at $t={commit_t:,}$: slope frozen at "
            f"{frozen_gap:.3f}/round $\\rightarrow$ LINEAR",
            (commit_t, cum[commit_t - 1]), xytext=(0.33, 0.16),
            textcoords="axes fraction", fontsize=9.5, color="tab:red",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="tab:red",
                      alpha=0.95),
            arrowprops=dict(arrowstyle="->", color="tab:red"))
    else:
        axr.set_title("cumulative regret (exploration phase, zoomed)",
                      fontsize=9, pad=3)
    axr.set_xlabel("round $t$")
    axr.set_ylabel("cumulative regret")

    fig.suptitle(
        "GG plug-in Piyavskii-Shubert (Alg. 1 + Thm. 7, $K=465$) on "
        f"two_peak_1d, $\\sigma={SIGMA}$, seed {SEED}\n"
        "noise-inflated best evaluation prunes all candidates "
        "$\\rightarrow$ exploration stops $\\rightarrow$ resolution error "
        "frozen forever",
        fontsize=10.5, y=0.985)



# ---------------------------------------------------------------- render
from pathlib import Path

from PIL import Image

OUT_DIR = Path(__file__).resolve().parents[1] / "output" / "gif"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TMP = OUT_DIR / "_frames"
TMP.mkdir(exist_ok=True)

paths = []
for i in range(len(snapshots)):
    draw(i)
    p = TMP / f"frame_{i:02d}.png"
    fig.savefig(p, dpi=105)
    paths.append(p)

imgs = [Image.open(p).convert("P", palette=Image.ADAPTIVE, colors=256) for p in paths]
n_expl = sum(1 for s in snapshots if not s[2])
durations = [
    1800 if i == n_expl else (900 if not s[2] else (2600 if i >= len(snapshots) - 1 else 1400))
    for i, s in enumerate(snapshots)
]
out = OUT_DIR / "gg_plugin_freeze_two_peak_1d_sigma1_seed0.gif"
imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=durations,
             loop=0, optimize=False)
for p in paths:
    p.unlink()
TMP.rmdir()
print(f"saved {out} ({len(imgs)} frames)")
