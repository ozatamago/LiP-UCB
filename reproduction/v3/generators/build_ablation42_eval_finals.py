# NEEDS RAW DATA: rebuilds the committed extract results/revision_2026_09_26/ablation42_eval_finals.json
# from the raw run records results/revision_2026_09_26/runs/ablation_4_2/*.json (30,700 runs; about 2.3 GB
# with the .npz histories, which are not read). Keeps the final cumulative regret of the arms
# reference / single_scale / no_recursive with beta=None, sigma=0.1, a pinned grid and eval seeds 1000-1054,
# i.e. exactly the records that make_multiscale_table.py and table6_absolute.py read.
# Extract logic of the audit scratch script extract_and_regen.py (2026-10-30), step (1).
# Writes reproduction/v3/out/raw_rebuild/ablation42_eval_finals.json and reports whether it is
# byte-identical to the committed file. It never overwrites the committed file.
import json, glob
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'reproduction/v3/out/raw_rebuild'; OUT.mkdir(parents=True, exist_ok=True)
files = glob.glob(str(ROOT / 'results/revision_2026_09_26/runs/ablation_4_2/*.json'))
if not files:
    raise SystemExit('raw runs not found: results/revision_2026_09_26/runs/ablation_4_2/*.json')
rows = []
for f in files:
    d = json.load(open(f)); k = d['key']
    if k['arm'] in ('reference', 'single_scale', 'no_recursive') and k['beta_coefficient'] is None and k['sigma'] == 0.1 \
            and k['grid_points_per_axis'] is not None and 1000 <= k['seed'] < 1055:
        rows.append([k['arm'], k['benchmark'], k['horizon'], k['scale'], k['seed'], k['grid_points_per_axis'],
                     d['summary']['final_cumulative_regret']])
rows.sort(key=lambda r: [str(x) for x in r])
out = OUT / 'ablation42_eval_finals.json'; out.write_text(json.dumps(rows, separators=(',', ':')))
committed = ROOT / 'results/revision_2026_09_26/ablation42_eval_finals.json'
same = committed.exists() and committed.read_bytes() == out.read_bytes()
print('scanned', len(files), 'records; kept', len(rows), 'rows;', out.stat().st_size, 'bytes; identical to committed:', same)
