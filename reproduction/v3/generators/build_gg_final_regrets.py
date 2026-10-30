# NEEDS RAW DATA: rebuilds results/gg_seeds20_39_20261006/gg_final_regrets.json from the raw GG run CSVs
# results/raw/paper/e5_gg/gg_ps_plugin_*.csv (seeds 0-19) and results/gg_seeds20_39_20261006/raw/*.csv
# (seeds 20-39; authoritative for those seeds).
# Mirrors (byte-unchanged original): tools/submission/prepare_supplement.py::gg_results (and its
# write_json formatting); the supplement-only gg_expected_statistics.json copy is not written.
# Output -> reproduction/v3/out/raw_rebuild/gg_final_regrets.json, compared with the committed file.
import csv, json, re
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'reproduction/v3/out/raw_rebuild'; OUT.mkdir(parents=True, exist_ok=True)
rows = {}
pattern = re.compile(r'gg_ps_plugin_(triangle_1d|sine_1d)_(bernoulli|bounded_zero_mean|gaussian|rademacher|uniform)(?:_psremark4)?_T10000_seed(\d+)\.csv$')
# The later seed block is authoritative for seeds 20-39.
for root in ['results/raw/paper/e5_gg', 'results/gg_seeds20_39_20261006/raw']:
    for file in sorted((ROOT / root).glob('*.csv')):
        match = pattern.match(file.name)
        if not match:
            continue
        with file.open() as stream:
            final = None
            for row in csv.DictReader(stream):
                final = row
        key = (match[1], match[2], int(match[3]))
        rows[key] = float(final['cumulative_regret'])
counts = Counter((b, n) for b, n, s in rows)
if len(counts) != 10 or any(n != 40 for n in counts.values()):
    raise RuntimeError('GG comparison lacks the 40-seed block')
out = OUT / 'gg_final_regrets.json'
out.write_text(json.dumps([[b, n, s, r] for (b, n, s), r in sorted(rows.items())], ensure_ascii=False, sort_keys=True, indent=2) + "\n")
committed = ROOT / 'results/gg_seeds20_39_20261006/gg_final_regrets.json'
print('rows', len(rows), '| identical to committed:', committed.read_bytes() == out.read_bytes())
