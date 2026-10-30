# Table tab:gg-comparison (40 seeds, 10 conditions).
# I/O changes: repo root from this file's location; the GG final regrets are read from the committed
# aggregate results/gg_seeds20_39_20261006/gg_final_regrets.json ([benchmark, noise, seed, final regret];
# built from the same raw CSVs by tools/submission/prepare_supplement.py::gg_results) instead of the
# 400 raw CSVs; outputs -> reproduction/v3/out/tab_gg-comparison.tex and gg_numbers_40.json.
# Mirrors (byte-unchanged original): results/gg_seeds20_39_20261006/make_gg_table_40seeds.py
# Changes vs. the original are limited to the I/O lines listed above; plotting/table code is unchanged.
"""GG plug-in PS vs LiP-UCB over 40 seeds (0-39), 10 conditions.

GG runs: results/raw/paper/e5_gg (seeds 0-19) + results/gg_seeds20_39_20261006/raw (seeds 20-39).
LiP-UCB runs: results/exp03_06_20260930/prod_e1.json (E1 production, seeds 0-39).
Paired percentile bootstrap of the median ratio LiP/GG, B=10000, numpy default_rng(0).
Outputs gg_table_40.tex and gg_numbers_40.json next to this script.
"""
import json, glob, csv, re, collections, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[3]
HERE = ROOT / 'reproduction/v3/out'; HERE.mkdir(parents=True, exist_ok=True)
rows = json.load(open(ROOT / 'results/exp03_06_20260930/prod_e1.json'))
lip = collections.defaultdict(dict)
for fam, m, p, n, s, v in rows:
    if m == 'LiP-UCB':
        lip[(p, n)][s] = v

gg = collections.defaultdict(dict)
for p, n, s, v in json.load(open(ROOT / 'results/gg_seeds20_39_20261006/gg_final_regrets.json')):
    gg[(p, n)][int(s)] = v

rng = np.random.default_rng(0)
B = 10000
def paired(a, b):
    seeds = sorted(set(a) & set(b))
    A = np.array([a[s] for s in seeds]); Bv = np.array([b[s] for s in seeds])
    idx = rng.integers(0, len(seeds), size=(B, len(seeds)))
    rs = np.median(A[idx], axis=1) / np.median(Bv[idx], axis=1)
    return float(np.median(A)), float(np.median(Bv)), float(np.median(A) / np.median(Bv)), float(np.percentile(rs, 2.5)), float(np.percentile(rs, 97.5)), len(seeds)

nz = {'gaussian': 'Gaussian', 'rademacher': 'Rademacher', 'uniform': '一様', 'bernoulli': 'Bernoulli', 'bounded_zero_mean': '非対称有界'}
tex = [r'\begin{tabular}{llrrrl}', r'\toprule', r'問題 & 観測モデル & LiP-UCB & GG plug-in & 比 & 95\%信頼区間 \\', r'\midrule']
out = {}
wins = 0
for p in ['triangle_1d', 'sine_1d']:
    for n in ['gaussian', 'rademacher', 'uniform', 'bernoulli', 'bounded_zero_mean']:
        ma, mb, r, lo, hi, k = paired(lip[(p, n)], gg[(p, n)])
        assert k == 40, (p, n, k)
        out[f'{p}|{n}'] = dict(lip_median=ma, gg_median=mb, ratio=r, ci=[lo, hi], n=k)
        wins += r < 1
        a = (r'\textbf{%.0f}' % ma, '%.0f' % mb) if ma < mb else ('%.0f' % ma, r'\textbf{%.0f}' % mb)
        tex.append(r'\texttt{' + p.replace('_', r'\_') + '} & ' + nz[n] + f' & {a[0]} & {a[1]} & {r:.2f} & [{lo:.2f}, {hi:.2f}] \\\\')
tex += [r'\bottomrule', r'\end{tabular}']
(HERE / 'tab_gg-comparison.tex').write_text('\n'.join(tex) + '\n')
json.dump(out, open(HERE / 'gg_numbers_40.json', 'w'), indent=1, ensure_ascii=False)
print('\n'.join(tex)); print('LiP smaller median in', wins, 'of 10')
