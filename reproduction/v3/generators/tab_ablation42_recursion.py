# Table tab:ablation42-recursion.
# Mirrors (byte-unchanged originals):
#   upper block: paper/manuscript_revision/report_experiments/japanese_edited_2026_09_28/tools/table6_absolute.py
#   lower block: scripts/make_ablation42_tables.py::table_recursion (columns `agree` and `value_diff`)
# I/O changes: the per-run final regrets (reference / no_recursive, 55 eval seeds) are read from the
# committed extract results/revision_2026_09_26/ablation42_eval_finals.json instead of the raw run store;
# no caption/lower-panel template is read and RE/camera_ja.tex is not edited; output ->
# reproduction/v3/out/tab_ablation42-recursion.tex (+ table6_absolute_statistics.json).
# Layout: v3 prints only the mean +/- sd and p95 columns (upper) and agree/value_diff (lower); the
# original's diagnostic-cell column and the other lower-block columns were removed by a later hand
# edit that is not preserved. The statistics, bold rule, formats and ratio check are the originals'.
import sys, json, statistics, math
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'reproduction/v3/out'; OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / 'scripts'))
import run_revision_42 as R
summary = json.loads((R.REVISION / 'summary_4_2.json').read_text()); assert not summary['partial']
finals = json.loads((R.REVISION / 'ablation42_eval_finals.json').read_text())
pinned = {b: max(r[5] for r in finals if r[1] == b) for b in R.BENCHMARKS}
lookup = {(arm, b, T, seed): v for arm, b, T, scale, seed, grid, v in finals if scale is None and grid == pinned[b]}
def fmt(s, bold): return '$' + (r'\mathbf{' + s + '}' if bold else s) + '$'
up, low, all_stats = [], [], []
for b in R.BENCHMARKS:
    for i, T in enumerate(R.HORIZONS):
        ds = []
        for arm in ['reference', 'no_recursive']:
            values = []
            for seed in R.eval_seeds(55):
                v = lookup[arm, b, T, seed]; assert math.isfinite(v); values.append(v)
            d = {'benchmark': b, 'T': T, 'arm': arm, 'n': 55, 'mean': statistics.mean(values), 'sd': statistics.stdev(values),
                 'median': statistics.median(values), 'p95': float(np.quantile(values, .95))}
            ds.append(d); all_stats.append(d)
        for name in ['median', 'p95']:
            ratio = ds[0][name] / ds[1][name]
            assert math.isclose(ratio, summary['C'][f'{b}|{T}']['ratio_' + name]['ratio'], rel_tol=1e-10)
        cols = []
        for d in ds:
            cols.extend([fmt(f"{d['mean']:.1f} \\pm {d['sd']:.1f}", d['mean'] == min(x['mean'] for x in ds)),
                         fmt(f"{d['p95']:.1f}", d['p95'] == min(x['p95'] for x in ds))])
        label = (r'\texttt{' + b.replace('_', r'\_') + '}') if i == 0 else ''
        up.append(f'{label} & {T} & ' + ' & '.join(cols) + r' \\')
        e = summary['E'][f'{b}|{T}']
        low.append(f"{label} & {T} & {e['agree']['median']:.3f} & {e['value_diff']['median']:.3f} \\\\")
(OUT / 'tab_ablation42-recursion.tex').write_text('\n'.join(up + ['% lower block'] + low) + '\n')
(OUT / 'table6_absolute_statistics.json').write_text(json.dumps(all_stats, ensure_ascii=False, indent=2))
print('wrote', OUT / 'tab_ablation42-recursion.tex')
