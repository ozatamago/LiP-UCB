"""Figure: regret against a matched exploration coefficient.

Replaces the wide 13-column table. The point the table made badly is visual:
each method's curve has its own minimum at its own C, so no single vertical
slice of this plot is a fair comparison between methods.

Bands are interquartile ranges over the independent runs, not standard errors:
the regret distribution under a small C is heavily right-skewed, so a symmetric
band would misstate it.

Palette: categorical slots 1, 2 and a darkened slot 3. Checked, not eyeballed --
worst OKLab dE across deuteranopia/protanopia/tritanopia is 9.2 (target >= 8),
worst normal-vision dE is 21.8 (floor 15), and the weakest contrast against
white is 3.20 (floor 3.0).

Usage:
    lipucb/bin/python scripts/make_matched_beta_figure.py
"""

from __future__ import annotations

import json
import statistics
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
from matplotlib.ticker import FuncFormatter, NullFormatter


def _plain(value, _pos):
    """Plain decimal tick labels: mathtext plus a CJK font cannot be
    embedded in a PDF (non-ASCII glyph names)."""
    if value >= 1:
        return f"{value:g}"
    return f"{value:g}"

RUNS = ROOT / "results/revision_4_1_sigma_corrected/s1/three_eval.json"
OUTDIR = ROOT / "paper/manuscript_revision/figures"

METHODS = ("LiP-UCB", "GridUCB", "HOO")
COLORS = {"LiP-UCB": "#2a78d6", "GridUCB": "#eb6834", "HOO": "#0e6e4c"}
BENCHMARKS = ("triangle_1d", "sine_1d")

TEXT = {
    "en": {
        "xlabel": r"exploration coefficient $C$  in  $\beta_t = C\log(t+1)$",
        "ylabel": r"cumulative regret at $T=10^4$",
        "panel": {"triangle_1d": r"triangle_1d   ($d_{\mathrm{near}}=0$)",
                  "sine_1d": r"sine_1d   ($d_{\mathrm{near}}=0.48$)"},
        "band": "line: median over 40 evaluation runs   band: interquartile "
                "range   diamond: C* chosen on the tuning runs",
        "font": ["DejaVu Serif", "Times New Roman"],
    },
    "ja": {
        "xlabel": "探索係数 C  （\u03b2(t) = C log(t+1)）",
        "ylabel": r"累積リグレット（$T = 10^4$）",
        "panel": {"triangle_1d": "triangle_1d（近最適次元 0）",
                  "sine_1d": "sine_1d（近最適次元 0.48）"},
        "band": "実線：評価用 40 run の中央値　帯：四分位範囲　"
                "菱形：調整用 run で選んだ C*",
        "font": [JA_FONT],
    },
}


SELECTION = json.loads((RUNS.parent / "three_selection.json").read_text())


def load():
    table = {}
    for kind, label, coefficient, bench, seed, regret in json.loads(
            RUNS.read_text()):
        if kind != "matched":
            continue
        table.setdefault((bench, label), {}).setdefault(
            coefficient, []).append(regret)
    return table


def draw(lang: str) -> Path:
    text = TEXT[lang]
    table = load()
    plt.rcParams.update({
        "font.family": text["font"],
        "font.size": 8,
        "axes.linewidth": 0.6,
        "axes.edgecolor": "#52514e",
        "xtick.color": "#52514e",
        "ytick.color": "#52514e",
        "axes.labelcolor": "#0b0b0b",
        "text.color": "#0b0b0b",
        "mathtext.fontset": "dejavuserif",
        # Tick labels are written as plain strings below, so a CJK font never
        # reaches the math renderer.
        "axes.formatter.use_mathtext": False,
        # Type 42 (TrueType) embedding. The default Type 3 path writes each
        # glyph's PostScript name into the PDF and cannot encode a CJK font's
        # non-ASCII glyph names; many venues reject Type 3 anyway.
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.9), sharey=True)
    for ax, bench in zip(axes, BENCHMARKS):
        for method in METHODS:
            series = table[(bench, method)]
            cs = sorted(series)
            med = np.array([statistics.median(series[c]) for c in cs])
            q1 = np.array([np.percentile(series[c], 25) for c in cs])
            q3 = np.array([np.percentile(series[c], 75) for c in cs])
            colour = COLORS[method]
            ax.fill_between(cs, q1, q3, color=colour, alpha=0.16, linewidth=0)
            ax.plot(cs, med, color=colour, linewidth=1.6, zorder=3)
            # C* as selected on the tuning runs, not the minimum of this
            # (evaluation) curve: the latter would be a hindsight choice.
            i = cs.index(SELECTION[f"{bench}|{method}"])
            ax.plot(cs[i], med[i], marker="D", markersize=4.5, color=colour,
                    markeredgecolor="white", markeredgewidth=0.8, zorder=4)
            # Direct label at the right end; identity is never colour alone.
            ax.annotate(method, xy=(cs[-1], med[-1]),
                        xytext=(3, 0), textcoords="offset points",
                        color=colour, fontsize=7, va="center", ha="left")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(text["panel"][bench], fontsize=8, pad=5)
        ax.grid(True, which="major", color="#e6e5e0", linewidth=0.5)
        ax.set_axisbelow(True)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        ax.set_xlim(0.0015, 22)
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_major_formatter(FuncFormatter(_plain))
            axis.set_minor_formatter(NullFormatter())
    axes[0].set_ylabel(text["ylabel"], fontsize=7.5)
    # One shared x label rather than the same sentence under both panels.
    fig.supxlabel(text["xlabel"], fontsize=7.5, y=0.055)
    axes[0].legend(handles=[
        plt.Line2D([], [], color=COLORS[m], linewidth=1.6, label=m)
        for m in METHODS], fontsize=7, frameon=False, loc="upper left")
    fig.text(0.5, -0.06, text["band"], ha="center", fontsize=6.8,
             color="#52514e")
    fig.tight_layout()
    OUTDIR.mkdir(parents=True, exist_ok=True)
    suffix = "" if lang == "en" else "_ja"
    path = OUTDIR / f"matched_beta{suffix}.pdf"
    fig.savefig(path, bbox_inches="tight")
    fig.savefig(path.with_suffix(".png"), dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path


if __name__ == "__main__":
    for lang in ("en", "ja"):
        print("wrote", draw(lang))
