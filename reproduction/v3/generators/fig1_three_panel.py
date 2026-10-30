# Figure fig:gaussian-comparison (figures/experiments_v16/fig1_three_panel.pdf).
# I/O changes: repo root from this file's location; output -> reproduction/v3/out/fig1_three_panel.{pdf,png}.
# Mirrors (byte-unchanged original): paper/manuscript_revision/TMLR_revision_v3/audits/japanese_audit_20261001/make_fig1_three_panel.py
# Changes vs. the original are limited to the I/O lines listed above; plotting/table code is unchanged.
"""Figure 1 of the restructured experiments section (three panels).
(a) noiseless PS, d=1: R_t/L of every run for triangle_1d and sine_1d, bound 2.
(b) noiseless PS, d=2: R_t/L of every ridge_2d run, bound 3 sqrt2 sqrt t
    (placeholder panel until results/noiseless_ps_2d_exact_20261006/trajectories.npz exists).
(c) Gaussian sigma=0.1, ridge_2d: mean +/- sample sd over 40 runs for the five sigma-known methods
    (curve statistics saved by audits/experiment_section_restructure_20260930/render_main_sigma_known.py).
"""
import csv, math, json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[3]
V3 = ROOT / "paper/manuscript_revision/TMLR_revision_v3"
OUT = ROOT / "reproduction/v3/out/fig1_three_panel.pdf"
D1 = ROOT / "results/noiseless_ps_2L_20260930"
D2 = ROOT / "results/noiseless_ps_2d_exact_20261006"
CSV = V3 / "audits/experiment_section_restructure_20260930/main/curve_statistics.csv"
FS_TITLE, FS_LEGEND, FS_LABEL, FS_TICK = 17.0, 13.5, 14.0, 12.0
plt.rcdefaults()
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 13,
    "axes.titlesize": FS_TITLE, "axes.labelsize": FS_LABEL, "legend.fontsize": FS_LEGEND,
    "xtick.labelsize": FS_TICK, "ytick.labelsize": FS_TICK})
SQ2 = math.sqrt(2.0)
fig, (ax, bx, cx) = plt.subplots(1, 3, figsize=(19, 5.6))

# (a)
S1 = json.loads((D1 / "summary.json").read_text()); A1 = np.load(D1 / "trajectories.npz")
T1 = S1["T_max"]; t1 = np.arange(1, T1 + 1)
COL1 = {"triangle_1d": "#4472C4", "sine_1d": "#D62728"}; TIT1 = {"triangle_1d": "Triangle 1D", "sine_1d": "Sine 1D"}
ha, la = [], []
for b in ("triangle_1d", "sine_1d"):
    L = next(r["L"] for r in S1["runs"] if r["benchmark"] == b)
    keys = [k for k in A1.files if k.startswith(b + "|")]
    for k in keys:
        (line,) = ax.plot(t1, A1[k] / L, color=COL1[b], lw=1.1, alpha=0.9)
    ha.append(line); la.append(f"{TIT1[b]} ({len(keys)} runs)")
(bl,) = ax.plot(t1, np.full(T1, 2.0), color="#000000", lw=1.6, ls="--"); ha.append(bl); la.append("bound $2$")
ax.set_xscale("log"); ax.set_ylim(0, 2.3); ax.set_xlabel("$t$"); ax.set_ylabel(r"$R_t\,/\,L$")
ax.set_title(r"(a) noiseless PS, $d=1$", pad=9); ax.grid(True, alpha=0.28)
ax.legend(ha, la, frameon=False, loc="lower right", fontsize=FS_LEGEND - 1.5)

# (b)
bx.set_xscale("log"); bx.set_xlabel("$t$"); bx.set_ylabel(r"$R_t\,/\,L$")
bx.set_title(r"(b) noiseless PS, $d=2$, Multi peak 2D", pad=9); bx.grid(True, alpha=0.28)
traj = D2 / "trajectories.npz"
if traj.exists():
    A2 = np.load(traj); S2 = json.loads((D2 / "summary.json").read_text()); T2 = S2["T_max"]; t2 = np.arange(1, T2 + 1)
    L = next(r["L"] for r in S2["runs"] if r["benchmark"] == "multi_peak_2d")
    keys = [k for k in A2.files if k.startswith("multi_peak_2d|")]
    hb, lb = [], []
    for k in keys:
        (line,) = bx.plot(t2, A2[k] / L, color="#D62728", lw=1.1, alpha=0.9)
    hb.append(line); lb.append(f"Multi peak 2D ({len(keys)} runs)")
    (bl,) = bx.plot(t2, 3 * SQ2 * np.sqrt(t2), color="#000000", lw=1.6, ls="--"); hb.append(bl); lb.append(r"bound $3\sqrt{2}\,\sqrt{t}$")
    bx.set_yscale("log"); bx.legend(hb, lb, frameon=False, loc="upper left", fontsize=FS_LEGEND - 1.5)
else:
    bx.set_xlim(1, 1e4); bx.set_ylim(0, 1)
    bx.text(0.5, 0.5, "placeholder\n(2-D noiseless run in progress)", ha="center", va="center", transform=bx.transAxes, fontsize=15, color="#7F7F7F")

# (c)
COL3 = {"LiP-UCB": "#000000", "GridUCB coarse": "#ED7D31", "GridUCB matched": "#4472C4", "Zooming": "#D62728", "StoSOO": "#7B3294"}
rows = [r for r in csv.DictReader(CSV.open()) if r["benchmark"] == "ridge_2d"]
hc, lc = [], []
for m in ("LiP-UCB", "GridUCB coarse", "GridUCB matched", "Zooming", "StoSOO"):
    rr = sorted((int(r["round"]), float(r["mean"]), float(r["sample_sd"])) for r in rows if r["method"] == m)
    t3 = np.array([r[0] for r in rr]); mu = np.array([r[1] for r in rr]); sd = np.array([r[2] for r in rr])
    (line,) = cx.plot(t3, mu, color=COL3[m], lw=2.4 if m == "LiP-UCB" else 1.8)
    cx.fill_between(t3, mu - sd, mu + sd, color=COL3[m], alpha=0.15, lw=0)
    hc.append(line); lc.append(f"{m} (n=40)")
cx.set_xlabel("$t$"); cx.set_ylabel("Cumulative regret")
cx.set_title(r"(c) Gaussian $\sigma=0.1$, Ridge 2D", pad=9); cx.grid(True, alpha=0.28)
cx.legend(hc, lc, frameon=False, loc="upper left", fontsize=FS_LEGEND - 1.5)
fig.tight_layout()
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, bbox_inches="tight"); fig.savefig(OUT.with_suffix(".png"), dpi=160, bbox_inches="tight")
print("wrote", OUT)
