# NEEDS RAW DATA: rebuilds audits/experiment_section_restructure_20260930/main/curve_statistics.csv
# (and gaussian_sigma_known.pdf/png, validation.json) from the per-run Gaussian e1 records
# (results/exp03_06_20260930/runs/e1 and results/revision_4_1_sigma_corrected/runs/e1, json+npz).
# I/O changes: repo root from this file's location; outputs -> reproduction/v3/out/raw_rebuild/main/.
# Mirrors (byte-unchanged original): paper/manuscript_revision/TMLR_revision_v3/audits/experiment_section_restructure_20260930/render_main_sigma_known.py
# Changes vs. the original are limited to the I/O lines listed above; plotting/table code is unchanged.
"""Five-method (sigma-known) variant of render_main.py; only the method group differs."""
"""Reconstruct calibrated regret curves and draw two four-panel comparisons."""
from pathlib import Path
import sys, json, hashlib, csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, FuncFormatter
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "reproduction/v3/out/raw_rebuild/main"
OUT.mkdir(parents=True, exist_ok=True)
NEW = ROOT / "results/exp03_06_20260930"
sys.path.insert(0, str(ROOT / 'scripts'))
import probe_calibration_production as source
from run_exp03_06 import REPLACEMENTS
from _persist import run_id
# Reuse the renderer that generated the figures embedded in the current paper.
import plot_corrected_results as paper_plot
plt.rcdefaults()
plt.rcParams.update({'pdf.fonttype': 42, 'ps.fonttype': 42})
benchmarks = {'triangle_peak08': 'Triangle 1D (peak 0.8)', 'sine_peak08': 'Sine 1D (peak 0.8)', 'single_peak_2d_mid': 'Single peak 2D (mid-range)', 'ridge_2d': 'Ridge 2D'}
groups = {'sigma_known': ['GridUCB matched', 'GridUCB coarse', 'LiP-UCB', 'Zooming', 'StoSOO']}
rows = json.loads((NEW / 'prod_e1.json').read_text())
index = {(label,b,c,d): r for tag,label,b,c,d,r in rows if tag == 'e1'}
curves, stats, manifest, histories_by_problem = {}, {}, [], {}
centers = np.array([[.25,.25],[.75,.7],[.4,.85]])
for bench in benchmarks:
 curves[bench], stats[bench], histories_by_problem[bench] = {}, {}, {}
 for label,algorithm,extra in source.CALIBRATED:
  algorithm = REPLACEMENTS.get(algorithm, algorithm)
  histories = []
  for seed in range(40):
   key = source.run_key(('e1',label,algorithm,extra,bench,'gaussian',seed))
   p = NEW / 'runs/e1' / f'{run_id(key)}.json'
   if not p.exists(): p = source.OUT / 'runs/e1' / f'{run_id(key)}.json'
   record = json.loads(p.read_text())
   assert record['key'] == key
   h = p.with_suffix('.npz')
   with np.load(h) as a: x = a['x']
   assert x.shape == (10000, 1 if bench in ('triangle_1d','sine_1d','triangle_peak08','sine_peak08') else 2)
   if bench in ('triangle_1d','triangle_peak08'): loss = np.abs(x[:,0]-.3)
   elif bench == 'sine_1d': loss = .5-.5*np.sin(4*np.pi*x[:,0])
   elif bench == 'sine_peak08': loss = .4-.4*np.sin(4*np.pi*x[:,0])
   elif bench == 'single_peak_2d_mid': loss = .5*np.minimum(1, np.linalg.norm(x-np.array([.3,.7]),axis=1))
   elif bench == 'ridge_2d': loss = np.abs(x[:,0]-.5)
   elif bench == 'multi_peak_2d': loss = np.minimum(1, np.linalg.norm(x[:,None,:]-centers[None,:,:],axis=2).min(axis=1))
   else: raise ValueError(bench)
   regret = np.cumsum(loss)
   assert np.isfinite(regret).all()
   for expected in [record['summary']['final_cumulative_regret'], index[label,bench,'gaussian',seed]]:
    np.testing.assert_allclose(regret[-1],expected,atol=1e-8,rtol=1e-12)
   histories.append(regret)
   manifest.append({'key': key, 'record': str(p.relative_to(ROOT)), 'record_sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'history_sha256': hashlib.sha256(h.read_bytes()).hexdigest()})
  a = np.stack(histories)
  histories_by_problem[bench][label] = a
  curves[bench][label] = (a.mean(axis=0), a.std(axis=0,ddof=1))
  stats[bench][label] = {'n': 40, 'mean': float(a[:,-1].mean()), 'sample_sd': float(a[:,-1].std(ddof=1))}
 print(bench, 'verified', flush=True)
# Only the input adapter, benchmark list, and available method list differ.
# make_figure itself is imported unchanged from the original plotting script.
paper_plot.BENCHES = list(benchmarks)
paper_plot.BENCH_TITLES = dict(benchmarks)
paper_plot.LABELS = {label: label for methods in groups.values() for label in methods}
paper_plot.LABELS['PCT'] = 'GPO(HCT)'
paper_plot.COLORS['GPO(HCT)'] = paper_plot.COLORS['PCT']
paper_plot.COLORS.update({'GridUCB matched': '#4472C4', 'GridUCB coarse': '#ED7D31', 'StoSOO': '#7B3294'})
paper_plot.collect_paths = lambda noise: histories_by_problem
paper_plot.slot_identity = lambda base, bench: base

def load_saved_histories(paths, identity, bench, seeds):
    values = paths[bench][identity]
    assert values.shape == (seeds, 10000)
    return values

paper_plot.load_curves = load_saved_histories
for group, methods in groups.items():
    comparison = 'sigma-known baselines'
    for extension in ['pdf', 'png']:
        paper_plot.make_figure('gaussian', methods, comparison, 40,
                               OUT / f'gaussian_{group}.{extension}')
with (OUT/'curve_statistics.csv').open('w') as f:
 writer=csv.writer(f);writer.writerow(['benchmark','method','round','mean','sample_sd'])
 for bench in benchmarks:
  for name,(mean,sd) in curves[bench].items():
   writer.writerows((bench,name,i,float(m),float(s)) for i,(m,s) in enumerate(zip(mean,sd),1))
original_script = ROOT / 'scripts/plot_corrected_results.py'
(OUT/'validation.json').write_text(json.dumps({
    'benchmarks': list(benchmarks), 'noise': 'gaussian', 'groups': groups,
    'final_statistics': stats, 'run_count': len(manifest),
    'all_endpoints_match_saved_records_and_E1_index': True,
    'panel_count': 4 if len(benchmarks)==4 else 3, 'figure_count': 1,
    'renderer': str(original_script.relative_to(ROOT)),
    'renderer_sha256': hashlib.sha256(original_script.read_bytes()).hexdigest(),
    'renderer_function': 'make_figure (imported without modification)',
    'canvas_inches': {'sigma_known': [28, 6.2]},
    'font': 'DejaVu Sans (Matplotlib default)',
    'font_sizes_pt': {'title': 22.5, 'legend': 18, 'labels': 14, 'ticks': 12},
    'lines': 'solid, no markers; LiP-UCB 2.4 pt, others 1.8 pt',
    'runs': manifest}, indent=2))
print('Verified runs:', len(manifest))
