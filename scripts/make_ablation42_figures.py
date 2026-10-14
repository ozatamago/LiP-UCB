"""Figures for Major Issue 4.2.

Figure 1 (propagation).  Two rows on a shared noise axis.  The top row is the
ablation -- regret with the cone against regret without it -- and the bottom
row is the diagnostic, how much the cone actually moved the envelope.  They
share an axis on purpose: an ablation alone cannot separate "the ingredient
does not matter" from "the ingredient never fired", and the pair can be read
off rather than argued.

Figure 2 (the multiscale family at a matched exploration level).  One line per
arm, regret against the common coefficient C.  The scale index m is an ORDERED
quantity, so it is encoded as a single-hue lightness ramp rather than as
categorical hues; LiP-UCB, which is not a member of that order, takes its own
hue.  Adjacent ramp steps separate by only dE 6.9 under simulated dichromacy,
which is legal only alongside a second channel, so each m also carries its own
dash pattern and a direct label (scripts/check_palette.py).

Usage:
    lipucb/bin/python scripts/make_ablation42_figures.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _jafont import japanese_family  # noqa: E402

JA_FONT = japanese_family()
from matplotlib.ticker import (FuncFormatter, LogLocator,
                               NullFormatter)

from _persist import REVISION  # noqa: E402
import run_revision_42 as R  # noqa: E402

OUTDIR = ROOT / "paper/manuscript_revision/figures"

# Read from the driver so the figure can never disagree with what was run.
BENCHMARKS = R.BENCHMARKS
SIGMAS = R.SIGMAS
SWEEP_SCALES = R.SWEEP_SCALES

REFERENCE = "#2a78d6"
RAMP = ("#df7546", "#9e5332", "#5e311e", "#1d0f09")
DASHES = ((1, 0), (4, 1.5), (1.4, 1.4), (5, 1.4, 1.2, 1.4))
INK, RULE, GRID = "#0b0b0b", "#52514e", "#e6e5e0"


def _plain(value, _pos):
    """Plain decimal ticks: mathtext cannot be embedded next to a CJK font."""
    return f"{value:g}"


TEXT = {
    "en": {
        "font": ["DejaVu Serif", "Times New Roman"],
        "f1_x": "noise scale  sigma",
        "f1_y0": "regret ratio  (with cone / without)",
        "f1_y1": "envelope movement due to the cone",
        "f1_note": "line: median over 150 runs   band: 95% bootstrap "
                   "interval over seed pairs   dashed: ratio 1",
        "f2_x": "matched exploration coefficient C  in  beta(t) = C log(t+1)",
        "f2_y": r"cumulative regret at $T = 10^4$",
        "f2_note": "line: median over 40 runs   band: interquartile range   "
                   "diamond: each arm's own minimum",
        "panel": {"triangle_peak08": "triangle_peak08",
                  "sine_peak08": "sine_peak08"},
        "ref": "LiP-UCB (all scales)",
        "fixed": "fixed m = {m}",
    },
    "ja": {
        "font": [JA_FONT],
        "f1_x": "雑音の尺度 σ",
        "f1_y0": "リグレット比（伝播あり／なし）",
        "f1_y1": "伝播による上界関数の移動量",
        "f1_note": "実線：150 run の中央値　帯：seed 対のブートストラップ "
                   "95% 区間　破線：比 1",
        "f2_x": "揃えた探索係数 C（β(t) = C log(t+1)）",
        "f2_y": r"累積リグレット（$T = 10^4$）",
        "f2_note": "実線：40 run の中央値　帯：四分位範囲　"
                   "菱形：各アームの最小値",
        "panel": {"triangle_peak08": "triangle_peak08",
                  "sine_peak08": "sine_peak08"},
        "ref": "LiP-UCB（全尺度）",
        "fixed": "固定 m = {m}",
    },
}


def style(text):
    plt.rcParams.update({
        "font.family": text["font"], "font.size": 8,
        "axes.linewidth": 0.6, "axes.edgecolor": RULE,
        "xtick.color": RULE, "ytick.color": RULE,
        "axes.labelcolor": INK, "text.color": INK,
        "axes.formatter.use_mathtext": False,
        "pdf.fonttype": 42, "ps.fonttype": 42,
    })


def tidy(ax):
    ax.grid(True, which="major", color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_formatter(FuncFormatter(_plain))
        axis.set_minor_formatter(NullFormatter())


# ------------------------------------------------------------- figure 1
def figure_propagation(summary, lang):
    text = TEXT[lang]
    style(text)
    fig, axes = plt.subplots(2, 2, figsize=(6.6, 4.4), sharex=True,
                             sharey="row")
    for col, bench in enumerate(BENCHMARKS):
        keys = [f"{bench}|{s}" for s in SIGMAS]
        top, bottom = axes[0][col], axes[1][col]

        ratio = [summary["A"][k]["ratio_median"] for k in keys]
        med = np.array([r["ratio"] for r in ratio])
        lo = np.array([r["lo"] for r in ratio])
        hi = np.array([r["hi"] for r in ratio])
        top.axhline(1.0, color=RULE, linewidth=0.7, linestyle=(0, (3, 2)),
                    zorder=1)
        top.fill_between(SIGMAS, lo, hi, color=REFERENCE, alpha=0.18,
                         linewidth=0)
        top.plot(SIGMAS, med, color=REFERENCE, linewidth=1.6, zorder=3)
        top.plot(SIGMAS, med, marker="o", markersize=3, linestyle="none",
                 color=REFERENCE, markeredgecolor="white",
                 markeredgewidth=0.6, zorder=4)
        top.set_title(text["panel"][bench], fontsize=8, pad=5)
        top.set_xscale("log")
        tidy(top)

        gap = [summary["D"][k]["gap_domain"] for k in keys]
        g = np.array([e["median"] for e in gap])
        q1 = np.array([e["q1"] for e in gap])
        q3 = np.array([e["q3"] for e in gap])
        bottom.fill_between(SIGMAS, q1, q3, color=RAMP[1], alpha=0.18,
                            linewidth=0)
        bottom.plot(SIGMAS, g, color=RAMP[1], linewidth=1.6, zorder=3)
        bottom.plot(SIGMAS, g, marker="o", markersize=3, linestyle="none",
                    color=RAMP[1], markeredgecolor="white",
                    markeredgewidth=0.6, zorder=4)
        bottom.set_xscale("log")
        bottom.set_yscale("log")
        tidy(bottom)
    axes[0][0].set_ylabel(text["f1_y0"], fontsize=7.5)
    axes[1][0].set_ylabel(text["f1_y1"], fontsize=7.5)
    fig.supxlabel(text["f1_x"], fontsize=7.5, y=0.04)
    fig.text(0.5, -0.03, text["f1_note"], ha="center", fontsize=6.8,
             color=RULE)
    fig.tight_layout()
    return save(fig, "ablation42_propagation", lang)


# ------------------------------------------------------------- figure 2
def figure_multiscale(summary, lang, horizon=10_000):
    text = TEXT[lang]
    style(text)
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 3.1))
    for ax, bench in zip(axes, BENCHMARKS):
        entry = summary["F"][f"{bench}|{horizon}"]
        handles = []
        cs = np.array(entry["coefficients"], float)
        order = [("LiP-UCB", REFERENCE, DASHES[0], 2.0, text["ref"])]
        for i, m in enumerate(SWEEP_SCALES[bench]):
            order.append((f"m={m}", RAMP[i], DASHES[i], 1.3,
                          text["fixed"].format(m=m)))
        for name, colour, dash, width, label in order:
            series = entry["curves"][name]
            med = np.array([e["median"] for e in series])
            if name == "LiP-UCB":
                q1 = np.array([e["q1"] for e in series])
                q3 = np.array([e["q3"] for e in series])
                ax.fill_between(cs, q1, q3, color=colour, alpha=0.16,
                                linewidth=0)
            line, = ax.plot(cs, med, color=colour, linewidth=width, zorder=3)
            line.set_dashes(dash)
            j = int(np.argmin(med))
            ax.plot(cs[j], med[j], marker="D", markersize=4.0, color=colour,
                    markeredgecolor="white", markeredgewidth=0.8, zorder=4)
            handles.append(plt.Line2D([], [], color=colour,
                                      linewidth=width, dashes=dash,
                                      label=label))
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(text["panel"][bench], fontsize=8, pad=5)
        ax.set_xlim(0.012, 26)
        # Log ticks at 1, 2 and 5 per decade; the default leaves a decade of
        # regret with a single labelled tick.
        ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1, 2, 5)))
        tidy(ax)
        # Five series: past four, direct labels crowd the right edge and a
        # nudged label points at the wrong curve. A legend per panel is
        # honest about identity without displacing anything.
        ax.legend(handles=handles, fontsize=6.2, frameon=False,
                  loc="upper left", labelspacing=0.35, handlelength=2.4,
                  borderpad=0.2)
    axes[0].set_ylabel(text["f2_y"], fontsize=7.5)
    fig.supxlabel(text["f2_x"], fontsize=7.5, y=0.045)
    fig.text(0.5, -0.05, text["f2_note"], ha="center", fontsize=6.8,
             color=RULE)
    fig.tight_layout()
    return save(fig, "ablation42_multiscale", lang)


def save(fig, stem, lang):
    OUTDIR.mkdir(parents=True, exist_ok=True)
    path = OUTDIR / f"{stem}{'' if lang == 'en' else '_ja'}.pdf"
    fig.savefig(path, bbox_inches="tight")
    fig.savefig(path.with_suffix(".png"), dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path


if __name__ == "__main__":
    partial = "--partial" in sys.argv
    summary = json.loads((REVISION / ("summary_4_2_partial.json" if partial
                                      else "summary_4_2.json")).read_text())
    if summary.get("partial") and not partial:
        raise SystemExit("summary is partial; refusing to write paper figures")
    if partial:
        OUTDIR = Path("/tmp/ablation42_figures_check")
    for lang in ("en", "ja"):
        print("wrote", figure_propagation(summary, lang))
        print("wrote", figure_multiscale(summary, lang,
                                         horizon=max(R.SWEEP_HORIZONS)))
