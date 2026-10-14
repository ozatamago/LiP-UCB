"""Figure for the exact noiseless PS experiment (results/noiseless_ps_2L_20260930),
drawn in the same style as the paper's cumulative-regret figures
(scripts/plot_corrected_results.py: DejaVu Sans, font sizes, grid alpha, line
widths, bottom legend, suptitle).

(a) max over initial point and tie rule of R_t / L against t, with the bound 2.
(b) R_T / (2L) at T = 1e5 for every run, by benchmark.
Second figure: tent family (1 - L|x - c|)_+ -- R_T against L with the line 2L."""
import json, sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter
ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "results/noiseless_ps_2L_20260930"
S = json.loads((D / "summary.json").read_text()); A = np.load(D / "trajectories.npz")
BENCH = ["triangle_1d", "sine_1d"]
TITLE = {"triangle_1d": "Triangle 1D", "sine_1d": "Sine 1D"}
COL = {"triangle_1d": "#4472C4", "sine_1d": "#D62728"}
FS_TITLE, FS_LEGEND, FS_LABEL, FS_TICK = 22.5, 18.0, 14.0, 12.0
plt.rcdefaults()
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 13,
    "axes.titlesize": FS_TITLE, "axes.labelsize": FS_LABEL, "legend.fontsize": FS_LEGEND,
    "xtick.labelsize": FS_TICK, "ytick.labelsize": FS_TICK})
T = S["T_max"]; t = np.arange(1, T + 1)
n_runs = {b: sum(r["benchmark"] == b for r in S["runs"]) for b in BENCH}

fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14, 6.2), gridspec_kw={"width_ratios": [1.6, 1]})
handles, labels = [], []
for b in BENCH:
    L = next(r["L"] for r in S["runs"] if r["benchmark"] == b)
    keys = [k for k in A.files if k.startswith(b + "|")]
    for k in keys:   # one thin line per run (5 initial points x 2 tie rules)
        (line,) = ax.plot(t, A[k] / L, color=COL[b], lw=1.2, alpha=0.9)
    handles.append(line); labels.append(f"{TITLE[b]} ({len(keys)} runs)")
bound = ax.axhline(2.0, color="#000000", lw=1.8, ls="--")
handles.append(bound); labels.append(r"bound $2L$")
ax.set_xscale("log"); ax.set_ylim(0, 2.3)
ax.set_xlabel("$t$"); ax.set_ylabel(r"$R_t\,/\,L$")
ax.set_title(r"(a) $R_t/L$ of every run", pad=11)
ax.grid(True, alpha=0.28)

for i, b in enumerate(BENCH):
    vals = [r["R_T_over_2L"] for r in S["runs"] if r["benchmark"] == b]
    ax2.scatter([i] * len(vals), vals, s=46, color=COL[b], edgecolor="white", lw=0.6, zorder=3)
ax2.axhline(1.0, color="#000000", lw=1.8, ls="--")
ax2.set_xlim(-0.6, len(BENCH) - 0.4)
ax2.set_xticks(range(len(BENCH))); ax2.set_xticklabels([TITLE[b] for b in BENCH])
ax2.set_ylim(0, 1.1); ax2.set_ylabel(r"$R_T\,/\,(2L)$")
ax2.set_title(r"(b) $R_T/(2L)$ at $T=100{,}000$, every run", pad=11)
ax2.grid(True, alpha=0.28)
fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.075), ncol=3,
           frameon=False, handlelength=1.8, columnspacing=1.2, handletextpad=0.5)
fig.tight_layout(rect=(0, 0.17, 1, 1.0))
for ext in ("pdf", "png"):
    fig.savefig(D / f"noiseless_ps_2L.{ext}", dpi=220, bbox_inches="tight")
plt.close(fig)

W = json.loads((D / "tent_sweep.json").read_text())
fig, ax = plt.subplots(figsize=(7, 6.2))
Ls = sorted({r["L"] for r in W["runs"]})
for c, mk in zip(sorted({r["c"] for r in W["runs"]}), "osD^v"):
    xs = [r["L"] for r in W["runs"] if r["c"] == c]; ys = [r["R_T"] for r in W["runs"] if r["c"] == c]
    ax.scatter(xs, ys, s=40, marker=mk, label=f"$c = {c:g}$", zorder=3, alpha=0.85, edgecolor="white", lw=0.5)
ax.plot(Ls, [2 * L for L in Ls], color="#000000", lw=1.8, ls="--", label="$2L$")
ax.set_xscale("log", base=2); ax.set_yscale("log", base=2)
ax.xaxis.set_major_locator(FixedLocator(Ls)); ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}")); ax.xaxis.set_minor_formatter(NullFormatter())
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}")); ax.yaxis.set_minor_formatter(NullFormatter())
ax.set_xlabel("$L$"); ax.set_ylabel(r"$R_T$  ($T=10{,}000$)")
ax.set_title(r"Tent family $(1 - L|x-c|)_+$, noiseless exact PS", pad=11)
ax.grid(True, alpha=0.28)
ax.legend(frameon=False, ncol=2, fontsize=FS_LEGEND - 4)
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(D / f"noiseless_ps_tent.{ext}", dpi=220, bbox_inches="tight")
print("wrote", D)
