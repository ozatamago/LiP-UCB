"""Companion animation to the GG freeze GIF: faithful LiP-UCB (Algorithm 2)
on the SAME instance, seed, and noise stream (two_peak_1d, sigma = 1.0,
seed 0, T = 1e5).

Message: the recursively tightened upper envelope can only touch f from
above (validity, Lemma 17 on the good event), so the maximizer is never
excluded and exploration never halts; the envelope is carved down
everywhere else and the queries concentrate onto x*. The frame at
t = 3,256 marks the round at which the plug-in repeated-sampling PS in the
companion GIF had already frozen permanently.

Output: output/gif/lip_ucb_faithful_two_peak_1d_sigma1_seed0.gif
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.benchmarks.functions_1d import TwoPeak1D

T, SIGMA, SEED = 100_000, 1.0, 0
GG_COMMIT_T = 3_256  # commit round of the plug-in PS in the companion GIF
SNAP_TIMES = [100, 500, 1_500, GG_COMMIT_T, 10_000, 30_000, 100_000]
bench = TwoPeak1D()

# ---------------------------------------------------------------- replay
_, noise_seed = np.random.SeedSequence(SEED).spawn(2)
nrng = np.random.default_rng(noise_seed)
algo = FaithfulLiPUCB(bounds=((0.0, 1.0),), rng=np.random.default_rng(0),
                      horizon=T, lipschitz_constant=1.0, sigma=SIGMA)
grid = algo._grid[:, 0].copy()
cum = np.empty(T)
running = 0.0
queries = np.empty(T)
snapshots = []
snap_set = set(SNAP_TIMES)
for t in range(1, T + 1):
    x = algo.pull(t)
    queries[t - 1] = float(x[0])
    fx = bench.evaluate(x)
    algo.receive_reward(t, fx + nrng.normal(0.0, SIGMA))
    running += 1.0 - fx
    cum[t - 1] = running
    if t in snap_set:
        envelope = algo._envelope.copy()
        nxt = grid[int(np.argmax(envelope))]
        snapshots.append((t, envelope, nxt))
snapshots += [snapshots[-1]] * 2  # hold the final frame
print(f"replay done: final regret {running:.0f}, "
      f"M={algo.M}, grid={algo.grid_points_per_axis}")

f_grid = np.array([bench.evaluate([v]) for v in grid])

# ---------------------------------------------------------------- figure
fig, (ax, axr) = plt.subplots(
    2, 1, figsize=(9, 6.8), gridspec_kw={"height_ratios": [2.1, 1.0]})
plt.subplots_adjust(hspace=0.38, top=0.855, bottom=0.09, left=0.09, right=0.97)

LEGEND = [
    Line2D([], [], color="k", lw=1.6, label="true $f$"),
    Line2D([], [], color="tab:blue", lw=1.6,
           label="upper envelope $\\overline{f}_t$ (running min, clipped at 1)"),
    Patch(fc="tab:blue", alpha=0.15, label="validity gap $\\overline{f}_t - f \\geq 0$"),
    Line2D([], [], color="tab:orange", marker="v", ls="", ms=8,
           label="next query $\\mathrm{argmax}\\,\\overline{f}_t$"),
    Patch(fc="gray", alpha=0.45, label="query locations so far (histogram)"),
]


def draw(i):
    t, envelope, nxt = snapshots[i]
    ax.clear()
    axr.clear()

    # query histogram, drawn first as a faint background strip
    hist, edges = np.histogram(queries[:t], bins=80, range=(0.0, 1.0))
    hist = 0.30 + 0.14 * hist / max(1, hist.max())
    ax.bar(0.5 * (edges[:-1] + edges[1:]), hist - 0.30, bottom=0.30,
           width=edges[1] - edges[0], color="gray", alpha=0.45, lw=0)

    ax.plot(grid, f_grid, "k-", lw=1.6)
    ax.plot(grid, envelope, "-", color="tab:blue", lw=1.6)
    ax.fill_between(grid, f_grid, envelope, where=envelope >= f_grid,
                    color="tab:blue", alpha=0.15, lw=0)
    ax.plot([nxt], [envelope[np.argmin(np.abs(grid - nxt))]], "v",
            color="tab:orange", ms=9)
    ax.axvline(0.3, color="k", ls=":", lw=0.8, alpha=0.6)
    ax.annotate("$x^\\star$", (0.3, 1.13), ha="center", fontsize=10)

    env_at_opt = envelope[np.argmin(np.abs(grid - 0.3))]
    ax.annotate(
        f"$\\overline{{f}}_t(x^\\star)={env_at_opt:.3f} \\geq f(x^\\star)=1$:\n"
        "the maximizer is NEVER excluded\n"
        "(validity on the good event)",
        (0.3, min(env_at_opt, 1.0)), xytext=(0.66, 0.72),
        textcoords="axes fraction", fontsize=9.2, color="tab:blue",
        bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="tab:blue",
                  alpha=0.95),
        arrowprops=dict(arrowstyle="->", color="tab:blue", shrinkB=6))

    extra = ""
    if t == GG_COMMIT_T:
        extra = "   (the plug-in PS froze at this round)"
    elif t >= 30_000:
        extra = "   queries now concentrate onto $x^\\star$"
    ax.set_title(f"$t={t:,}${extra}", fontsize=10, pad=6)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(0.28, 1.30)
    ax.set_ylabel("$f$ / envelope")
    ax.legend(handles=LEGEND, loc="lower right", fontsize=7.3,
              framealpha=0.95)

    # regret panel: full horizon throughout; annotate decaying slope
    tt = np.arange(1, t + 1, 25)
    axr.plot(tt, cum[tt - 1], color="tab:orange", lw=1.6)
    axr.set_xlim(0, T)
    axr.set_ylim(0, cum[-1] * 1.08)
    if t >= 10_000:
        w = max(2_000, t // 5)
        slope = (cum[t - 1] - cum[t - 1 - w]) / w
        axr.annotate(
            f"current slope $\\approx {slope:.3f}$/round and still "
            "decreasing -- no freeze",
            (t, cum[t - 1]), xytext=(0.36, 0.18), textcoords="axes fraction",
            fontsize=9.5, color="tab:orange",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="tab:orange",
                      alpha=0.95),
            arrowprops=dict(arrowstyle="->", color="tab:orange"))
    axr.axvline(GG_COMMIT_T, color="tab:red", ls="--", lw=0.9, alpha=0.7)
    axr.annotate("plug-in PS froze here", (GG_COMMIT_T, cum[-1] * 0.92),
                 fontsize=8, color="tab:red", rotation=90,
                 ha="right", va="top")
    axr.set_xlabel("round $t$")
    axr.set_ylabel("cumulative regret")

    fig.suptitle(
        f"Faithful LiP-UCB (Algorithm 2), two_peak_1d, $\\sigma={SIGMA}$, "
        f"seed {SEED} -- same instance and noise stream as the companion GIF\n"
        "the envelope only touches $f$ from above: no region is ever pruned, "
        "exploration never halts",
        fontsize=10, y=0.985)


# ---------------------------------------------------------------- render
from PIL import Image

OUT_DIR = Path(__file__).resolve().parents[1] / "output" / "gif"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TMP = OUT_DIR / "_frames_lip"
TMP.mkdir(exist_ok=True)

paths = []
for i in range(len(snapshots)):
    draw(i)
    p = TMP / f"frame_{i:02d}.png"
    fig.savefig(p, dpi=105)
    paths.append(p)

imgs = [Image.open(p).convert("P", palette=Image.ADAPTIVE, colors=256) for p in paths]
durations = [1400] * len(imgs)
durations[SNAP_TIMES.index(GG_COMMIT_T)] = 2200      # linger on the reference frame
durations[-1] = 2600                                  # final hold (merged by PIL)
out = OUT_DIR / "lip_ucb_faithful_two_peak_1d_sigma1_seed0.gif"
imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=durations,
             loop=0, optimize=False)
for p in paths:
    p.unlink()
TMP.rmdir()
print(f"saved {out} ({len(imgs)} frames)")
