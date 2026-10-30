"""Appendix figures for the restructured experiments: (1) the three Gaussian panels dropped
from Figure 1 (triangle_peak08, sine_peak08, single_peak_2d_mid); (2) placeholder for the
two-dimensional noiseless PS figure until results exist."""
import csv
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[5]
V3 = ROOT / "paper/manuscript_revision/TMLR_revision_v3"
FIG = V3 / "japanese_reference/figures/experiments_v16"
CSV = V3 / "audits/experiment_section_restructure_20260930/main/curve_statistics.csv"
plt.rcdefaults()
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 13, "axes.titlesize": 17,
    "axes.labelsize": 14, "legend.fontsize": 13, "xtick.labelsize": 12, "ytick.labelsize": 12})
COL = {"LiP-UCB": "#000000", "GridUCB coarse": "#ED7D31", "GridUCB matched": "#4472C4", "Zooming": "#D62728", "StoSOO": "#7B3294"}
TITLE = {"triangle_peak08": "Triangle 1D (peak 0.8)", "sine_peak08": "Sine 1D (peak 0.8)", "single_peak_2d_mid": "Single peak 2D (mid-range)"}
rows = list(csv.DictReader(CSV.open()))
fig, axes = plt.subplots(1, 3, figsize=(19, 5.4))
handles, labels = [], []
for ax, b in zip(axes, TITLE):
    for m in COL:
        rr = sorted((int(r["round"]), float(r["mean"]), float(r["sample_sd"])) for r in rows if r["benchmark"] == b and r["method"] == m)
        t = np.array([r[0] for r in rr]); mu = np.array([r[1] for r in rr]); sd = np.array([r[2] for r in rr])
        (line,) = ax.plot(t, mu, color=COL[m], lw=2.4 if m == "LiP-UCB" else 1.8)
        ax.fill_between(t, mu - sd, mu + sd, color=COL[m], alpha=0.15, lw=0)
        if f"{m} (n=40)" not in labels: handles.append(line); labels.append(f"{m} (n=40)")
    ax.set_title(TITLE[b], pad=9); ax.set_xlabel("$t$"); ax.grid(True, alpha=0.28)
axes[0].set_ylabel("Cumulative regret")
fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, -0.02), ncol=5, frameon=False)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(FIG / "gaussian_main_three.pdf", bbox_inches="tight"); plt.close(fig)

fig, ax = plt.subplots(figsize=(19, 5.4))
ax.set_axis_off()
ax.text(0.5, 0.5, "placeholder: two-dimensional noiseless PS\n(a) R_t/(3 sqrt2 L sqrt t) of 30 runs   (b) hard family R_T vs T\n(results/noiseless_ps_2d_20261006, run in progress)",
        ha="center", va="center", fontsize=16, color="#7F7F7F", transform=ax.transAxes)
fig.savefig(FIG / "noiseless_ps_2d_appendix.pdf", bbox_inches="tight")
print("wrote", FIG)
