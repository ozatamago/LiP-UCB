# Table tab:matched.
# I/O changes: repo root from this file's location (was a hard-coded /Users/... path); output ->
# reproduction/v3/out/tab_matched.tex.
# Mirrors (byte-unchanged original): paper/manuscript_revision/TMLR_revision_v3/audits/notation_local_symbols_20260930/make_matched_table.py
# Changes vs. the original are limited to the I/O lines listed above; plotting/table code is unchanged.
"""Table replacing Fig. E.1: median [Q1, Q3] of R_T at T=1e4 over 40 evaluation
runs for each exploration coefficient C, three methods, two 1-D problems.
Data: results/exp03_06_20260930/three_eval.json (kind 'matched'),
C* from results/exp03_06_20260930/s1_selection.json (tuning runs)."""
import json, statistics
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
R = ROOT / 'results/exp03_06_20260930'
rows = json.loads((R/'three_eval.json').read_text())
sel = json.loads((R/'s1_selection.json').read_text())
tab = {}
for kind,label,c,bench,seed,reg in rows:
    if kind == 'matched':
        tab.setdefault((bench,label),{}).setdefault(c,[]).append(reg)
BENCH = ['triangle_1d','sine_1d']; METH = ['LiP-UCB','GridUCB','HOO']
cs = sorted(tab[(BENCH[0],METH[0])])
for k in tab: assert sorted(tab[k]) == cs and all(len(v)==40 for v in tab[k].values())
def fmt(v):
    return f'{v:.0f}'
def cstr(c):
    return f'{c:g}'
lines = []
lines.append(r'\begin{tabular}{l' + 'r'*6 + '}')
lines.append(r'\toprule')
lines.append(r' & \multicolumn{3}{c}{\texttt{triangle\_1d}} & \multicolumn{3}{c}{\texttt{sine\_1d}} \\')
lines.append(r'\cmidrule(lr){2-4}\cmidrule(lr){5-7}')
lines.append(r'$C$ & ' + ' & '.join(METH) + ' & ' + ' & '.join(METH) + r' \\')
lines.append(r'\midrule')
report = {}
for c in cs:
    cells = []
    for b in BENCH:
        for m in METH:
            v = np.array(tab[(b,m)][c])
            med, q1, q3 = float(np.median(v)), float(np.percentile(v,25)), float(np.percentile(v,75))
            s = f'{fmt(med)} [{fmt(q1)}, {fmt(q3)}]'
            if sel[f'{b}|{m}'] == c:
                s = r'\textbf{' + s + '}'
            cells.append(s)
    lines.append(f'${cstr(c)}$ & ' + ' & '.join(cells) + r' \\')
lines.append(r'\bottomrule'); lines.append(r'\end{tabular}')
out = ROOT/'reproduction/v3/out/tab_matched.tex'; out.parent.mkdir(parents=True, exist_ok=True)
out.write_text('\n'.join(lines)+'\n')
# eval-minimum vs tuning selection
for b in BENCH:
    for m in METH:
        meds = {c: statistics.median(tab[(b,m)][c]) for c in cs}
        print(b, m, 'C*', sel[f'{b}|{m}'], 'eval-min', min(meds, key=meds.get))
print(out)
