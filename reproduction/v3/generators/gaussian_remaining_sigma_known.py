# Figure fig:gaussian-remaining (figures/experiments_v16/gaussian_remaining_sigma_known.pdf).
# Mirrors (byte-unchanged original):
#   paper/manuscript_revision/TMLR_revision_v3/audits/experiment_section_restructure_20260930/render_appendix_sigma_known.py
# The original reads the 1,080 raw Gaussian e1 runs, writes curve_statistics.csv and calls
# scripts/plot_corrected_results.py::make_figure unchanged through an adapter. This copy feeds the
# same make_figure, with the same adapter settings, from the committed per-round statistics
# (audits/experiment_section_restructure_20260930/appendix/curve_statistics.csv): for each curve it
# passes 40 synthetic rows whose sample mean and sample sd (ddof=1) equal the stored values, so
# make_figure draws the same mean +/- 1 sd curves. Output -> reproduction/v3/out/gaussian_remaining_sigma_known.pdf.
# The raw route is build_curve_statistics_appendix.py (needs raw data).
import sys, csv
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[3]
CSV = ROOT / 'paper/manuscript_revision/TMLR_revision_v3/audits/experiment_section_restructure_20260930/appendix/curve_statistics.csv'
OUT = ROOT / 'reproduction/v3/out/gaussian_remaining_sigma_known.pdf'; OUT.parent.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / 'scripts'))
import plot_corrected_results as paper_plot
plt.rcdefaults(); plt.rcParams.update({'pdf.fonttype': 42, 'ps.fonttype': 42})
benchmarks = {'triangle_1d': 'Triangle 1D', 'sine_1d': 'Sine 1D', 'multi_peak_2d': 'Multi peak 2D'}
methods = ['GridUCB matched', 'GridUCB coarse', 'LiP-UCB', 'Zooming', 'StoSOO']
stats = {}
with CSV.open() as f:
    for r in csv.DictReader(f):
        if r['benchmark'] in benchmarks and r['method'] in methods:
            stats.setdefault((r['benchmark'], r['method']), []).append((int(r['round']), float(r['mean']), float(r['sample_sd'])))
z = np.random.default_rng(0).standard_normal(40); z -= z.mean(); z /= z.std(ddof=1)
def load(paths, identity, bench, seeds):
    rows = sorted(stats[bench, identity]); mu = np.array([m for _, m, _ in rows]); sd = np.array([s for _, _, s in rows])
    assert seeds == 40 and len(rows) == 10000
    return mu[None, :] + z[:, None] * sd[None, :]
# Adapter settings identical to render_appendix_sigma_known.py
paper_plot.BENCHES = list(benchmarks); paper_plot.BENCH_TITLES = dict(benchmarks)
paper_plot.LABELS = {m: m for m in methods}; paper_plot.LABELS['PCT'] = 'GPO(HCT)'
paper_plot.COLORS['GPO(HCT)'] = paper_plot.COLORS['PCT']
paper_plot.COLORS.update({'GridUCB matched': '#4472C4', 'GridUCB coarse': '#ED7D31', 'StoSOO': '#7B3294'})
paper_plot.collect_paths = lambda noise: None
paper_plot.slot_identity = lambda base, bench: base
paper_plot.load_curves = load
paper_plot.make_figure('gaussian', methods, 'sigma-known baselines', 40, OUT)
