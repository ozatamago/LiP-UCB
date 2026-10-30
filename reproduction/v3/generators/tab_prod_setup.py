# Table tab:prod-setup.
# Mirrors (byte-unchanged original): scripts/make_production_tables.py::table_setup_suite
# (row format unchanged). I/O changes: reads results/revision_4_1_sigma_corrected/d_near.json via the
# repo root derived from this file; writes only the data rows to reproduction/v3/out/tab_prod-setup.tex.
# The original's last column (predicted rate exponent) was removed from the manuscript by a later hand edit.
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'reproduction/v3/out'; OUT.mkdir(parents=True, exist_ok=True)
SUITE = ("triangle_1d", "sine_1d", "triangle_peak08", "sine_peak08", "single_peak_2d_mid", "multi_peak_2d", "ridge_2d")
tt = lambda name: r"\texttt{" + name.replace("_", r"\_") + "}"
measured = json.loads((ROOT / 'results/revision_4_1_sigma_corrected/d_near.json').read_text())
rows = []
for name in SUITE:
    m = measured[name]
    dn = m["d_near"]
    rows.append(f"{tt(name)} & ${m['d']}$ & ${m['L']:.4g}$ & ${m['f_star']:g}$ & ${dn:.3f}$ \\\\")
(OUT / 'tab_prod-setup.tex').write_text('\n'.join(rows) + '\n')
print('wrote', OUT / 'tab_prod-setup.tex')
