# Figure fig:noiseless-ps-2d (figures/experiments_v16/noiseless_ps_2d_appendix.pdf).
# I/O changes: repo root from this file's location; PDF and PNG -> reproduction/v3/out/.
# Mirrors (byte-unchanged original): scripts/make_noiseless_ps_2d_figure.py
# Changes vs. the original are limited to the I/O lines listed above; plotting/table code is unchanged.
"""Appendix figure for the two-dimensional noiseless PS experiment
(results/noiseless_ps_2d_exact_20261006).
(a) R_t / (3 sqrt2 L sqrt t) for every run (3 problems x 5 initial points x 2 tie rules).
(b) hard family (a_T - ||x - c||)_+, a_T = (2 pi T)^{-1/2}: R_T against T for the nine centres,
    with a_T T / 2 (lower-bound mechanism) and the bound 3 sqrt2 sqrt T.
Reads hard2d_sweep.json if present, else hard2d_partial_from_log.json."""
import json, math
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "results/noiseless_ps_2d_exact_20261006"
OUT = ROOT / "reproduction/v3/out/noiseless_ps_2d_appendix.pdf"; OUT.parent.mkdir(parents=True, exist_ok=True)
S = json.loads((D / "summary.json").read_text()); A = np.load(D / "trajectories.npz")
hp = D / "hard2d_sweep.json"
H = json.loads((hp if hp.exists() else D / "hard2d_partial_from_log.json").read_text())
BENCH = ["single_peak_2d_mid", "multi_peak_2d", "ridge_2d"]
TITLE = {"single_peak_2d_mid": "Single peak 2D (mid)", "multi_peak_2d": "Multi peak 2D", "ridge_2d": "Ridge 2D"}
COL = {"single_peak_2d_mid": "#4472C4", "multi_peak_2d": "#ED7D31", "ridge_2d": "#7B3294"}
plt.rcdefaults()
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 13, "axes.titlesize": 17,
    "axes.labelsize": 14, "legend.fontsize": 13, "xtick.labelsize": 12, "ytick.labelsize": 12})
SQ2 = math.sqrt(2.0); T = S["T_max"]; t = np.arange(1, T + 1)
bound = lambda L, tt: 3 * SQ2 * L * np.sqrt(tt)
fig, (ax, bx) = plt.subplots(1, 2, figsize=(15, 5.6))
handles, labels = [], []
for b in BENCH:
    L = next(r["L"] for r in S["runs"] if r["benchmark"] == b)
    keys = [k for k in A.files if k.startswith(b + "|")]
    for k in keys:
        (line,) = ax.plot(t, A[k] / bound(L, t), color=COL[b], lw=1.0, alpha=0.85)
    handles.append(line); labels.append(f"{TITLE[b]} ($L={L:g}$, {len(keys)} runs)")
(bl,) = ax.plot(t, np.ones_like(t, dtype=float), color="#000000", lw=1.6, ls="--"); handles.append(bl); labels.append("bound (ratio 1)")
ax.set_xscale("log"); ax.set_ylim(0, 1.1); ax.set_xlabel("$t$"); ax.set_ylabel(r"$R_t\,/\,(3\sqrt{2}\,L\sqrt{t})$")
ax.set_title("(a) noiseless PS, $d=2$: ratio to the bound", pad=9); ax.grid(True, alpha=0.28)
ax.legend(handles, labels, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.17), fontsize=12, ncol=2)
Ts = np.array(sorted({r["T"] for r in H["runs"]}), float)
first = True
for c in H["centres"]:
    xs = [r["T"] for r in H["runs"] if list(r["c"]) == list(c)]; ys = [r["R_T"] for r in H["runs"] if list(r["c"]) == list(c)]
    bx.scatter(xs, ys, s=42, color="#9467BD", edgecolor="white", lw=0.5, zorder=3, alpha=0.85, label="nine centres $c$" if first else None); first = False
med = [np.median([r["R_T"] for r in H["runs"] if r["T"] == int(TT)]) for TT in Ts]
bx.plot(Ts, med, color="#9467BD", lw=1.8, label="median over $c$")
bx.plot(Ts, Ts / np.sqrt(2 * math.pi * Ts) / 2, color="#7F7F7F", lw=1.4, ls="-.", label=r"$a_T T/2=\sqrt{T}/(2\sqrt{2\pi})$")
bx.plot(Ts, bound(1.0, Ts), color="#000000", lw=1.6, ls="--", label=r"bound $3\sqrt{2}\,\sqrt{T}$")
bx.set_xscale("log"); bx.set_yscale("log"); bx.set_xlabel("$T$"); bx.set_ylabel("$R_T$")
bx.set_title(r"(b) hard family $(a_T-\|x-c\|)_+$, $L=1$", pad=9); bx.grid(True, alpha=0.28, which="both")
bx.legend(frameon=False, fontsize=12, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
fig.tight_layout()
fig.savefig(OUT, bbox_inches="tight"); fig.savefig(OUT.with_suffix(".png"), dpi=150, bbox_inches="tight")
print("wrote", OUT)
