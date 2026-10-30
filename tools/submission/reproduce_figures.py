"""Regenerate experiment figures from the supplied scalar records and queries."""
from __future__ import annotations

import csv
import json
import runpy
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'reproduction'))
OUTPUT = ROOT / 'reproduced_figures'
V3 = ROOT / 'paper/manuscript_revision/TMLR_revision_v3'


def main():
    from verify_zooming_runs import loss_for
    OUTPUT.mkdir(exist_ok=True)
    figures = V3 / 'japanese_reference/figures/experiments_v16'
    figures.mkdir(parents=True, exist_ok=True)
    (V3 / 'tmlr_anonymous/figures/experiments_v16').mkdir(parents=True, exist_ok=True)
    index = json.loads((ROOT / 'data/gaussian_history_index.json').read_text())
    histories = defaultdict(dict)
    with np.load(ROOT / 'data/gaussian_query_histories.npz', allow_pickle=False) as arrays:
        for row in index:
            histories[row['benchmark'], row['method']][row['seed']] = np.cumsum(loss_for(row['benchmark'], arrays[row['array']]))
    stats = V3 / 'audits/experiment_section_restructure_20260930/main/curve_statistics.csv'
    stats.parent.mkdir(parents=True, exist_ok=True)
    with stats.open('w') as stream:
        writer = csv.writer(stream)
        writer.writerow(['benchmark', 'method', 'round', 'mean', 'sample_sd'])
        for (bench, method), seeds in sorted(histories.items()):
            curves = np.stack([seeds[i] for i in range(40)])
            writer.writerows((bench, method, t, float(m), float(s)) for t, (m, s) in enumerate(zip(curves.mean(axis=0), curves.std(axis=0, ddof=1)), 1))
    runpy.run_path(str(ROOT / 'reproduction/make_fig1_three_panel.py'))
    runpy.run_path(str(ROOT / 'reproduction/make_appendix_figs.py'))
    runpy.run_path(str(ROOT / 'scripts/make_noiseless_ps_2d_figure.py'))
    # Reuse the original Gaussian renderer with a history adapter.
    import plot_corrected_results as plot
    import matplotlib.pyplot as plt
    plot.BENCHES = ['triangle_1d', 'sine_1d', 'multi_peak_2d']
    plot.BENCH_TITLES = {'triangle_1d': 'Triangle 1D', 'sine_1d': 'Sine 1D', 'multi_peak_2d': 'Multi peak 2D'}
    methods = ['GridUCB matched', 'GridUCB coarse', 'LiP-UCB', 'Zooming', 'StoSOO']
    plot.LABELS.update({m: m for m in methods})
    plot.COLORS.update({'GridUCB matched': '#4472C4', 'GridUCB coarse': '#ED7D31', 'StoSOO': '#7B3294'})
    plot.collect_paths = lambda noise: histories
    plot.slot_identity = lambda label, bench: label
    plot.load_curves = lambda paths, method, bench, seeds: np.stack([paths[bench, method][s] for s in range(seeds)])
    plot.make_figure('gaussian', methods, 'sigma-known baselines', 40, OUTPUT / 'gaussian_remaining_sigma_known.pdf')
    # Materialize genuine scalar records for the original oracle renderer.
    records = ROOT / 'results/revision_2026_09_26/runs/oracle_4_3'
    records.mkdir(parents=True, exist_ok=True)
    with (ROOT / 'data/run_records/revision_2026_09_26__oracle_4_3.jsonl').open() as stream:
        for line in stream:
            record = json.loads(line)
            (records / (record['record_id'] + '.json')).write_text(json.dumps(record))
    runpy.run_path(str(ROOT / 'reproduction/render_oracle_chi_en.py'))
    runpy.run_path(str(ROOT / 'reproduction/render_section_b.py'))
    from make_ps_figure import build_figure
    build_figure(OUTPUT / 'PS_figure_python_corrected.pdf', OUTPUT / 'PS_figure_python_corrected.png')
    from make_aligned_mechanism_figures import create_lip_figure, create_gg_figure
    create_lip_figure(OUTPUT / 'lip_ucb_mechanism_aligned_grid.pdf')
    create_gg_figure(OUTPUT / 'gg_faithful_mechanism_aligned_grid.pdf')
    import shutil
    for name in ['fig1_three_panel.pdf', 'gaussian_main_three.pdf', 'noiseless_ps_2d_appendix.pdf']:
        shutil.copyfile(figures / name, OUTPUT / name)
    shutil.copyfile(V3 / 'tmlr_anonymous/figures/experiments_v16/oracle_gradation_camera_en.pdf', OUTPUT / 'oracle_gradation_camera_en.pdf')
    plt.close('all')
    print('Regenerated figures:', len(list(OUTPUT.glob('*.pdf'))))


if __name__ == '__main__':
    main()
