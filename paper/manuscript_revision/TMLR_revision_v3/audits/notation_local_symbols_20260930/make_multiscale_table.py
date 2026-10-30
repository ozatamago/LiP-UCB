"""Table F.2 (tab:ablation42-multiscale) in median [Q1, Q3] form.
Upper block from raw runs in results/revision_2026_09_26/runs/ablation_4_2
(reference vs. single_scale at the tuning-selected scale, 55 evaluation seeds);
lower block from results/revision_2026_09_26/summary_4_2.json ['F'] curves (T=1e4, 40 runs)."""
import json, glob
from pathlib import Path
import numpy as np
ROOT = Path('/Users/yusuke/Desktop/Program/LiP-UCB')
S = json.load(open(ROOT/'results/revision_2026_09_26/summary_4_2.json'))
EVAL0, NB = 1000, 55
rows = []
for f in glob.glob(str(ROOT/'results/revision_2026_09_26/runs/ablation_4_2/*.json')):
    d = json.load(open(f)); k = d['key']
    rows.append((k['arm'], k['benchmark'], k['horizon'], k['beta_coefficient'], k['scale'], k['seed'], k['sigma'], k['grid_points_per_axis'], d['summary']['final_cumulative_regret']))
BENCH = ['triangle_peak08', 'sine_peak08']; HOR = [1000, 3000, 10000, 30000]
pinned = {b: max(r[7] for r in rows if r[1] == b and r[7] is not None) for b in BENCH}
def pick(arm, b, T, scale=None):
    v = {r[5]: r[8] for r in rows if r[0]==arm and r[1]==b and r[2]==T and r[3] is None and r[6]==0.1 and r[7]==pinned[b] and r[4]==scale and EVAL0 <= r[5] < EVAL0+NB}
    assert len(v) == NB, (arm, b, T, scale, len(v))
    return np.array([v[s] for s in sorted(v)])
def q(v): return float(np.median(v)), float(np.percentile(v,25)), float(np.percentile(v,75))
def cell(med, q1, q3, bold):
    s = f'{med:.1f} [{q1:.1f}, {q3:.1f}]'
    return r'\textbf{' + s + '}' if bold else s
tt = lambda b: r'\texttt{' + b.replace('_', r'\_') + '}'
out = []
out += [r'\begin{tabular}{llrrr}', r'\toprule',
        r'問題 & $T$ & LiP-UCB & \shortstack{選択した\\固定スケール} & \shortstack{選択\\$m$} \\', r'\midrule']
check = []
for b in BENCH:
    for i, T in enumerate(HOR):
        e = S['B'][f'{b}|{T}']; m = e['tuned']['scale']
        ref = pick('reference', b, T); fx = pick('single_scale', b, T, scale=m)
        r1, f1 = q(ref), q(fx)
        check.append((b, T, round(r1[0],2), round(e['reference']['median'],2), round(r1[0]/f1[0],3), round(e['tuned']['ratio_median']['ratio'],3)))
        out.append(f"{tt(b) if i==0 else ''} & {T} & {cell(*r1, r1[0]<f1[0])} & {cell(*f1, f1[0]<=r1[0])} & {m} \\\\")
    if b != BENCH[-1]: out.append(r'\addlinespace')
out += [r'\bottomrule', r'\end{tabular}']
SC = {'triangle_peak08': (0,2,4,6), 'sine_peak08': (0,1,2,4)}
for b in BENCH:
    F = S['F'][f'{b}|10000']; cs = F['coefficients']; scales = SC[b]
    out += [r'\par\medskip', r'\begin{tabular}{rrrrrrr}', r'\toprule',
            r'\multicolumn{7}{l}{' + tt(b) + r'} \\',
            '$C$ & LiP-UCB & ' + ' & '.join(f'$m={m}$' for m in scales) + r' & \shortstack{選択\\$m$} \\', r'\midrule']
    for j, c in enumerate(cs):
        arms = ['LiP-UCB'] + [f'm={m}' for m in scales]
        stats = [(F['curves'][a][j]['median'], F['curves'][a][j]['q1'], F['curves'][a][j]['q3']) for a in arms]
        mn = min(s[0] for s in stats)
        tuned = F['per_c'][str(c)]['vs_tuned_scale']['scale']
        out.append(f'{c:g} & ' + ' & '.join(cell(*s, s[0]==mn) for s in stats) + f' & {tuned} \\\\')
    out += [r'\bottomrule', r'\end{tabular}']
(ROOT/'paper/manuscript_revision/TMLR_revision_v3/audits/notation_local_symbols_20260930/multiscale_table.tex').write_text('\n'.join(out)+'\n')
print('pinned', pinned)
for c in check: print(c)
