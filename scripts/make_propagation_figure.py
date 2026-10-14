#!/usr/bin/env python3
"""Figure G: the propagation mechanism, round by round (review item 4.2).

The review asks, for one one-dimensional example, for a plot of the true
function, the cell intervals, the propagated cones and the tightened envelope
at several rounds, with the bounds that changed WITHOUT direct resampling
marked.

The marking is the point of the figure, so it is computed, not drawn by hand,
and from the same rule as the numbers in ``export_propagation_diagnostics.py``:

  * pale highlight -- the bound came down at a point inside some cell visited
    this round. Local information explains it.
  * strong highlight -- the bound came down at a point outside EVERY cell
    visited this round. Only the propagated cone ``L ||x - z||`` can do that.
    This is the mechanism the paper claims.

The rounds shown are chosen automatically: the first panel is an early round,
and the rest are the rounds with the largest strong-highlight extent, so the
figure shows the mechanism where it actually fires rather than where it looks
tidy. If it never fires, the figure says so in the panel title instead of
hiding it.

Usage:
    lipucb/bin/python scripts/make_propagation_figure.py \
        --benchmark sine_1d --tie-break random --horizon 1000
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lipucb.experiment.registry import make_benchmark, make_noise  # noqa: E402
from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB  # noqa: E402

OUT = ROOT / "paper/manuscript_revision/figures"

ORANGE = "#E66100"
BLUE = "#1F77B4"
MAGENTA = "#D81B60"
GRAY = "#777777"
PALE = "#D9DEE3"      # tightened inside a visited cell
CELL = "#2B6CB0"      # the cell intervals themselves

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 9.5,
    "axes.titlesize": 10.0,
    "legend.fontsize": 9.0,
    "pdf.fonttype": 42,
})


def replay(benchmark, horizon, seed, sigma, delta, tie_break):
    """Run once, keeping a snapshot of every round that lowered a bound."""
    bench = make_benchmark(benchmark)
    noise = make_noise("gaussian", sigma=sigma)
    algo_seed, noise_seed = np.random.SeedSequence(seed).spawn(2)
    algo = FaithfulLiPUCB(
        bounds=bench.bounds, rng=np.random.default_rng(algo_seed),
        horizon=horizon, lipschitz_constant=bench.lipschitz_constant,
        sigma=sigma, delta=delta, tie_break=tie_break,
    )
    rng = np.random.default_rng(noise_seed)
    grid = algo._grid[:, 0].copy()
    L = algo.lipschitz_constant
    snapshots = []
    for t in range(1, horizon + 1):
        x = algo.pull(t)
        visited = algo._cells_containing(x)
        before = algo._envelope.copy()
        algo.receive_reward(t, noise.observe(bench.evaluate(x), rng))
        lowered = (before - algo._envelope) > 1e-12
        if not lowered.any():
            continue
        covered = np.zeros(grid.size, dtype=bool)
        cones = []
        for m, flat, z in visited:
            n, total = algo._stats[m][flat]
            const = total / n + algo._gamma(int(n), t) + L * algo.radii[m]
            covered |= np.abs(grid - float(z[0])) <= algo.radii[m] + 1e-12
            cones.append((m, float(z[0]), algo.radii[m], const))
        snapshots.append({
            "t": t,
            "x": float(x[0]),
            "before": before,
            "after": algo._envelope.copy(),
            "lowered": lowered,
            "outside": lowered & ~covered,
            "cones": cones,
            "observations": [(float(p[0]), r) for p, r in algo.observations],
        })
    return bench, grid, snapshots


def _spans(grid, mask):
    """Contiguous x-intervals of a boolean grid mask, as (lo, hi) pairs."""
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    breaks = np.flatnonzero(np.diff(idx) > 1)
    groups = np.split(idx, breaks + 1)
    h = grid[1] - grid[0]
    return [(grid[g[0]] - h / 2, grid[g[-1]] + h / 2) for g in groups]


def choose_rounds(snapshots, n=4):
    """One early round, then the rounds where the cone reaches furthest out."""
    if not snapshots:
        return []
    firing = sorted(
        (s for s in snapshots if s["outside"].any()),
        key=lambda s: -int(s["outside"].sum()),
    )
    chosen = [snapshots[0]]
    for s in firing:
        if len(chosen) >= n:
            break
        if all(abs(s["t"] - c["t"]) > 0 for c in chosen):
            chosen.append(s)
    for s in snapshots:  # pad with plain rounds if the cone never fired
        if len(chosen) >= n:
            break
        if all(s["t"] != c["t"] for c in chosen):
            chosen.append(s)
    return sorted(chosen[:n], key=lambda s: s["t"])


def draw(bench, grid, panels, benchmark, tie_break, out_stem):
    L = bench.lipschitz_constant
    truth = np.asarray([bench.evaluate(np.asarray([x])) for x in grid])
    y_low = min(truth.min(), min(p["after"].min() for p in panels)) - 0.10
    y_high = 1.12

    fig, axes = plt.subplots(2, 2, figsize=(10.4, 6.2), sharex=True, sharey=True)
    for ax, snap in zip(axes.ravel(), panels):
        # (1) cell intervals of the round's visited cells, as background bands
        for i, (m, z, r_m, _const) in enumerate(sorted(snap["cones"])):
            ax.add_patch(plt.Rectangle(
                (z - r_m, y_low + 0.006 + 0.016 * i), 2 * r_m, 0.013,
                facecolor=CELL, alpha=0.85, lw=0, zorder=7,
            ))
        # (2) the individual propagated cones
        for _m, z, _r, const in snap["cones"]:
            cone = const + L * np.abs(grid - z)
            visible = cone <= y_high
            if visible.any():
                ax.plot(grid[visible], cone[visible], color=BLUE, lw=0.7,
                        alpha=0.55, zorder=2)
        # (3) what came down this round -- the subject of the figure
        for lo, hi in _spans(grid, snap["lowered"] & ~snap["outside"]):
            ax.axvspan(lo, hi, color=PALE, alpha=0.85, lw=0, zorder=0)
        outside_spans = _spans(grid, snap["outside"])
        for lo, hi in outside_spans:
            ax.axvspan(lo, hi, color=MAGENTA, alpha=0.26, lw=0, zorder=0)

        ax.plot(grid, snap["before"], color=GRAY, lw=1.3, ls=(0, (4, 2)),
                zorder=3)
        ax.plot(grid, snap["after"], color=ORANGE, lw=2.1, zorder=5)
        ax.plot(grid, truth, color="black", lw=1.8, zorder=4)
        ax.plot([snap["x"]], [bench.evaluate(np.asarray([snap["x"]]))],
                marker="o", ms=7, color=MAGENTA, mec="black", mew=0.6, zorder=6)

        n_out = int(snap["outside"].sum())
        tail = (
            f"{n_out} point(s) outside every visited cell"
            if n_out else "nothing outside a visited cell"
        )
        ax.set_title(f"$t={snap['t']}$ — {tail}")
        ax.set_ylim(y_low, y_high)
        ax.set_xlim(0.0, 1.0)
        ax.grid(alpha=0.22, lw=0.6)
        ax.set_axisbelow(False)

    for ax in axes[1]:
        ax.set_xlabel("$x$")
    for ax in axes[:, 0]:
        ax.set_ylabel("value")

    handles = [
        Line2D([], [], color="black", lw=1.8, label="true $f$"),
        Line2D([], [], color=ORANGE, lw=2.1, label=r"envelope $\bar f_t$"),
        Line2D([], [], color=GRAY, lw=1.3, ls=(0, (4, 2)),
               label=r"envelope $\bar f_{t-1}$"),
        Line2D([], [], color=BLUE, lw=0.9, label=r"cones $\mu+\gamma+Lr_m+L|x-z|$"),
        Patch(facecolor=CELL, alpha=0.85,
              label="cell intervals $C_m(z)\\ni x_t$ (bars, one per scale)"),
        Patch(facecolor=PALE, alpha=0.85, label="tightened, inside a visited cell"),
        Patch(facecolor=MAGENTA, alpha=0.26,
              label="tightened OUTSIDE every visited cell"),
        Line2D([], [], marker="o", ls="", ms=7, color=MAGENTA, mec="black",
               mew=0.6, label="$x_t$ (the only point sampled)"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, -0.02))
    fig.suptitle(
        f"LiP-UCB propagation on {benchmark} (tie-break: {tie_break}) — "
        "bounds that tighten without being resampled",
        fontsize=11.5,
    )
    fig.tight_layout(rect=[0, 0.09, 1, 0.95])
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{out_stem}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {OUT / out_stem}.png")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--benchmark", default="sine_1d")
    ap.add_argument("--horizon", type=int, default=1_000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--sigma", type=float, default=0.10)
    ap.add_argument("--delta", type=float, default=0.05)
    ap.add_argument("--tie-break", default="random", choices=["first", "random"])
    args = ap.parse_args()

    bench, grid, snapshots = replay(
        args.benchmark, args.horizon, args.seed, args.sigma, args.delta,
        args.tie_break,
    )
    firing = [s for s in snapshots if s["outside"].any()]
    print(
        f"{len(snapshots)} rounds lowered a bound; {len(firing)} of them "
        "lowered one outside every visited cell"
    )
    panels = choose_rounds(snapshots)
    if not panels:
        print("no round lowered a bound; nothing to draw")
        return 1
    draw(bench, grid, panels, args.benchmark, args.tie_break,
         f"propagation_{args.benchmark}_tb{args.tie_break}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
