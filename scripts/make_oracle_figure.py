"""Figure for Issue 4.3: what inexact envelope maximization costs.

Left panel: median regret against the tolerance, for the four mechanisms
that realise a tolerance zeta.  Right panel: the share of rounds in which x*
lies in the tolerance oracle's set {fbar_t >= sup fbar_t - zeta}.  That set
always contains the envelope's maximizer, not x*, and this panel shows how
often it contains x* as well.

Rewritten after the 2026-09-26 audit.  The earlier right panel divided the
measured difference from exact maximization by T zeta and drew the bound as
a line at 1; that reading is withdrawn, because the approximate-oracle bound
limits each run's regret, not the difference between two runs that saw
different observations.

The aligned grid is a CONTROL, not a recommendation: it is built knowing x*,
which no method can do. It exists to separate the two things a coarse grid
does at once -- select sloppily, and remove x* from the feasible set.

Palette checked with scripts/check_palette.py, not eyeballed:
#2a78d6,#eb6834,#a5388f,#0e6e4c gives worst CVD dE 8.2 (target 8), worst
normal-vision dE 21.8 (floor 15), weakest contrast 3.20 (floor 3.0).  The
three grid variants also differ by dash pattern.

Usage:
    lipucb/bin/python scripts/make_oracle_figure.py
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
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter

from _persist import REVISION  # noqa: E402

OUTDIR = ROOT / "paper/manuscript_revision/figures"
COLORS = {"oracle": "#2a78d6", "grid": "#eb6834", "grid_shifted": "#a5388f",
          "grid_aligned": "#0e6e4c"}
DASHES = {"oracle": (None, None), "grid": (None, None),
          "grid_shifted": (5, 2), "grid_aligned": (2, 1.5)}
ARMS = ("grid", "grid_shifted", "grid_aligned", "oracle")

TEXT = {
    "en": {
        "labels": {"oracle": "tolerance oracle", "grid": "grid",
                   "grid_shifted": "randomly shifted grid",
                   "grid_aligned": "grid containing $x^\\star$ (control)"},
        "xlabel": "tolerance $\\zeta$  (grid: $\\zeta = L\\rho$)",
        "ylabel": "median cumulative regret",
        "y2label": "share of rounds with $x^\\star$ in the set",
        "exact": "exact maximization",
        "title1": "what each mechanism costs",
        "title2": "is $x^\\star$ in the oracle's tolerance set?",
        "note": "bands: interquartile range over $n=@n@$ runs",
        "font": ["DejaVu Serif", "Times New Roman"],
    },
    "ja": {
        "labels": {"oracle": "許容誤差オラクル", "grid": "格子",
                   "grid_shifted": "ランダムにずらした格子",
                   "grid_aligned": "x* を含む格子（対照）"},
        "xlabel": "許容誤差 ζ （格子は ζ = L ρ）",
        "ylabel": "累積リグレットの中央値",
        "y2label": "x* が集合内にあるラウンドの割合",
        "exact": "厳密最大化",
        "title1": "各機構の代償",
        "title2": "x* はオラクルの許容集合に入っているか",
        "note": "帯：四分位範囲（n = @n@）",
        "font": [JA_FONT],
    },
}


def _plain(value, _pos):
    return f"{value:g}"


def load(partial=False):
    name = "summary_4_3_partial.json" if partial else "summary_4_3.json"
    return json.loads((REVISION / name).read_text())


def draw(lang: str) -> Path:
    text = TEXT[lang]
    summary = load(PARTIAL)
    if summary.get("partial") and not PARTIAL:
        raise SystemExit("summary is partial; refusing to write paper figures")
    exact_median = (summary["exact"] or {"median": float("nan")})["median"]
    levels = summary["levels"]
    qs = [q for q in levels if levels[q]["arms"]]
    zetas = [levels[q]["zeta"] for q in qs]

    plt.rcParams.update({
        "font.family": text["font"], "font.size": 8,
        "axes.linewidth": 0.6, "axes.edgecolor": "#52514e",
        "xtick.color": "#52514e", "ytick.color": "#52514e",
        "axes.labelcolor": "#0b0b0b", "text.color": "#0b0b0b",
        "mathtext.fontset": "dejavuserif",
        "axes.formatter.use_mathtext": False,
        "pdf.fonttype": 42, "ps.fonttype": 42,
    })
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(6.6, 2.9))

    for kind in ARMS:
        pts = [(levels[q]["zeta"], levels[q]["arms"][kind]["regret"])
               for q in qs if kind in levels[q]["arms"]]
        if not pts:
            continue
        z = [p[0] for p in pts]
        colour = COLORS[kind]
        ax.fill_between(z, [p[1]["q1"] for p in pts], [p[1]["q3"] for p in pts],
                        color=colour, alpha=0.14, linewidth=0)
        line, = ax.plot(z, [p[1]["median"] for p in pts], color=colour,
                        linewidth=1.6, zorder=3, label=text["labels"][kind])
        if DASHES[kind][0] is not None:
            line.set_dashes(DASHES[kind])
    ax.axhline(exact_median, color="#52514e", linewidth=1.0, linestyle=(0, (4, 2)),
               zorder=2)
    ax.annotate(text["exact"], xy=(min(zetas), exact_median), xytext=(0, 4),
                textcoords="offset points", fontsize=6.8, color="#52514e")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel(text["xlabel"], fontsize=7.5)
    ax.set_ylabel(text["ylabel"], fontsize=7.5)
    ax.set_title(text["title1"], fontsize=8, pad=5)
    ax.legend(fontsize=6.8, frameon=False, loc="lower left")

    reach = [(levels[q]["zeta"],
              levels[q]["arms"]["oracle"]["reach"]["xstar_in_tolerance_set_median"])
             for q in qs if "oracle" in levels[q]["arms"]]
    ax2.plot([r[0] for r in reach], [r[1] for r in reach],
             color=COLORS["oracle"], linewidth=1.6, marker="o", markersize=3.5,
             markeredgecolor="white", markeredgewidth=0.7)
    ax2.set_xscale("log")
    ax2.set_ylim(0.0, 1.05)
    ax2.set_xlabel(text["xlabel"], fontsize=7.5)
    ax2.set_ylabel(text["y2label"], fontsize=7.5)
    ax2.set_title(text["title2"], fontsize=8, pad=5)

    for a in (ax, ax2):
        a.grid(True, which="major", color="#e6e5e0", linewidth=0.5)
        a.set_axisbelow(True)
        for spine in ("top", "right"):
            a.spines[spine].set_visible(False)
        a.xaxis.set_major_formatter(FuncFormatter(_plain))
        a.xaxis.set_minor_formatter(NullFormatter())
    ax.yaxis.set_major_locator(FixedLocator([10, 20, 50, 100, 200, 500]))
    ax.yaxis.set_major_formatter(FuncFormatter(_plain))
    ax.yaxis.set_minor_formatter(NullFormatter())

    n = summary["exact"]["n"] if summary["exact"] else "?"
    fig.text(0.5, -0.04, text["note"].replace("@n@", str(n)), ha="center",
             fontsize=6.8, color="#52514e")
    fig.tight_layout()
    out = Path("/tmp/oracle_figure_check") if PARTIAL else OUTDIR
    out.mkdir(parents=True, exist_ok=True)
    suffix = "" if lang == "en" else "_ja"
    path = out / f"oracle_gradation{suffix}.pdf"
    fig.savefig(path, bbox_inches="tight")
    fig.savefig(path.with_suffix(".png"), dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path


PARTIAL = "--partial" in sys.argv

if __name__ == "__main__":
    for lang in ("en", "ja"):
        print("wrote", draw(lang))
