"""GG plug-in PS vs LiP-UCB over 40 seeds (0-39), 10 conditions.

GG runs: results/raw/paper/e5_gg (seeds 0-19) + results/gg_seeds20_39_20261006/raw (seeds 20-39).
LiP-UCB runs: results/exp03_06_20260930/prod_e1.json (E1 production, seeds 0-39).
Paired percentile bootstrap of the median ratio LiP/GG, B=10000, numpy default_rng(0).
Outputs gg_table_40.tex and gg_numbers_40.json next to this script.
"""
import json, glob, csv, re, collections, pathlib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
rows = json.load(open(ROOT / 'results/exp03_06_20260930/prod_e1.json'))
lip = collections.defaultdict(dict)
for fam, m, p, n, s, v in rows:
    if m == 'LiP-UCB':
        lip[(p, n)][s] = v

def final(f):
    with open(f) as h:
        return float(list(csv.DictReader(h))[-1]['cumulative_regret'])

gg = collections.defaultdict(dict)
pat = re.compile(r'.*gg_ps_plugin_(triangle_1d|sine_1d)_(bernoulli|bounded_zero_mean|gaussian|rademacher|uniform)(?:_psremark4)?_T10000_seed(\d+)\.csv')
for d in ('results/raw/paper/e5_gg', 'results/gg_seeds20_39_20261006/raw'):
    for f in glob.glob(str(ROOT / d / 'gg_ps_plugin_*.csv')):
        m = pat.match(f)
        if m:
            gg[(m.group(1), m.group(2))][int(m.group(3))] = final(f)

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
(HERE / 'gg_table_40.tex').write_text('\n'.join(tex) + '\n')
json.dump(out, open(HERE / 'gg_numbers_40.json', 'w'), indent=1, ensure_ascii=False)
print('\n'.join(tex)); print('LiP smaller median in', wins, 'of 10')
