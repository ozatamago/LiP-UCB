# Figure fig:oracle (EN: oracle_gradation_camera_en.pdf).
# I/O changes: repo root from this file's location (was a hard-coded /Users/... path); output ->
# reproduction/v3/out/oracle_gradation_camera_en.{pdf,png}. Reads summary_4_3.json and the
# oracle-arm per-run JSONs in results/revision_2026_09_26/runs/oracle_4_3/ (other arms are ignored).
# Mirrors (byte-unchanged original): paper/manuscript_revision/TMLR_revision_v3/audits/english_translation_20260930/render_oracle_chi_en.py
# Changes vs. the original are limited to the I/O lines listed above; plotting/table code is unchanged.
"""Figure G.1 with chi = 4 zeta / eps_M on the x axis (log2). Data: summary_4_3.json."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'scripts'))
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter

S = json.loads((ROOT/'results/revision_2026_09_26/summary_4_3.json').read_text())
assert not S.get('partial')
L = S['levels']; qs = sorted(L, key=float); chi = [float(q) for q in qs]
COL = {'grid': '#eb6834', 'grid_shifted': '#a5388f', 'oracle': '#2a78d6'}
LAB = {'grid': 'Regular grid', 'grid_shifted': 'Shifted grid', 'oracle': 'Tolerance oracle'}
STY = {'grid': dict(ls='-', marker='s'), 'grid_shifted': dict(ls='--', marker='^'), 'oracle': dict(ls='-.', marker='o')}
plt.rcParams.update({'font.family': ['DejaVu Sans'], 'font.size': 8, 'axes.linewidth': 0.6,
    'axes.edgecolor': '#52514e', 'xtick.color': '#52514e', 'ytick.color': '#52514e',
    'axes.formatter.use_mathtext': False, 'pdf.fonttype': 42, 'mathtext.fontset': 'dejavuserif'})
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(6.6, 3.0))
for k in ('grid', 'grid_shifted', 'oracle'):
    med = [L[q]['arms'][k]['regret']['median'] for q in qs]
    q1 = [L[q]['arms'][k]['regret']['q1'] for q in qs]; q3 = [L[q]['arms'][k]['regret']['q3'] for q in qs]
    ax.fill_between(chi, q1, q3, color=COL[k], alpha=0.14, linewidth=0)
    ax.plot(chi, med, color=COL[k], linewidth=1.6, markersize=4, zorder=3, label=LAB[k], **STY[k])
ex = S['exact']
ax.axhline(ex['median'], color='#52514e', linewidth=1.0, linestyle=(0, (4, 2)), zorder=2, label='Exact maximization')
ax.axhspan(ex['q1'], ex['q3'], color='#52514e', alpha=0.10, linewidth=0)
ax.axvline(1.0, color='#b0afa9', linewidth=0.8, linestyle=':', zorder=1)
ax.set_xscale('log', base=2); ax.set_yscale('log')
ax.set_xlabel(r'Coarseness index $\chi = 4\zeta/\varepsilon_M$ ($\zeta = L\rho(\mathcal{G})$ for grids)', fontsize=7.5)
ax.set_ylabel('Median cumulative regret', fontsize=7.5)
ax.set_title('(a) Maximization method and cumulative regret', fontsize=8, pad=5)
ax.yaxis.set_major_locator(FixedLocator([100, 200, 500])); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f'{v:g}')); ax.yaxis.set_minor_formatter(NullFormatter())
import glob, numpy as np
share = {q: [] for q in qs}
for f in glob.glob(str(ROOT/'results/revision_2026_09_26/runs/oracle_4_3/*.json')):
    d = json.load(open(f)); k = d['key']
    if k['arm'] == 'oracle' and k['seed'] >= 1000:
        share[f"{k['q']:g}" if f"{k['q']:g}" in share else str(k['q'])].append(d['extra']['fraction_rounds_xstar_in_tolerance_set'])
assert all(len(share[q]) == 120 for q in qs), {q: len(share[q]) for q in qs}
r = [{'xstar_in_tolerance_set_median': float(np.median(share[q])), 'xstar_in_tolerance_set_q1': float(np.percentile(share[q],25)), 'xstar_in_tolerance_set_q3': float(np.percentile(share[q],75))} for q in qs]
for q, x in zip(qs, r): assert abs(x['xstar_in_tolerance_set_median'] - L[q]['arms']['oracle']['reach']['xstar_in_tolerance_set_median']) < 1e-9
med = [x['xstar_in_tolerance_set_median'] for x in r]
ax2.plot(chi, med, color=COL['oracle'], linewidth=1.6, marker='o', markersize=4, ls='-.', markeredgecolor='white', markeredgewidth=0.7)
if 'xstar_in_tolerance_set_q1' in r[0]:
    ax2.fill_between(chi, [x['xstar_in_tolerance_set_q1'] for x in r], [x['xstar_in_tolerance_set_q3'] for x in r], color=COL['oracle'], alpha=0.14, linewidth=0)
ax2.axvline(1.0, color='#b0afa9', linewidth=0.8, linestyle=':', zorder=1)
ax2.set_xscale('log', base=2); ax2.set_ylim(0, 1.05)
ax2.set_xlabel(r'Coarseness index $\chi = 4\zeta/\varepsilon_M$', fontsize=7.5)
ax2.set_ylabel(r'Fraction of audited rounds with $x^\star$ admissible', fontsize=7.5)
ax2.set_title('(b) Oracle: admissible set and the maximizer', fontsize=8, pad=5)
for a in (ax, ax2):
    a.grid(True, which='major', color='#e6e5e0', linewidth=0.5); a.set_axisbelow(True)
    for sp in ('top', 'right'): a.spines[sp].set_visible(False)
    a.xaxis.set_major_locator(FixedLocator(chi)); a.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f'{v:g}')); a.xaxis.set_minor_formatter(NullFormatter())
fig.suptitle(f"triangle_peak08; T = {S['horizon']}; Gaussian noise: σ = 0.1; {ex['n']} runs per condition", fontsize=8, y=1.02)
fig.legend(*ax.get_legend_handles_labels(), loc='upper center', bbox_to_anchor=(0.5, 0.98), ncol=4, fontsize=7, frameon=False)
fig.text(0.5, -0.03, f"Lines: medians across {ex['n']} runs; bands: IQRs (25th–75th percentiles); dotted line: $\\chi = 1$ (boundary of the corollary condition)", ha='center', fontsize=6.8, color='#52514e')
fig.tight_layout(rect=(0, 0, 1, 0.9))
out = ROOT/'reproduction/v3/out/oracle_gradation_camera_en.pdf'; out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, bbox_inches='tight'); fig.savefig(out.with_suffix('.png'), dpi=160, bbox_inches='tight'); print(out)
