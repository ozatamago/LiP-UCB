# Figure fig:ps_1d (figures/PS_figure_python_corrected.pdf), an analytic schematic (no data).
# Mirrors (byte-unchanged original): scripts/make_ps_figure.py, called through its build_figure()
# exactly as `python scripts/make_ps_figure.py --pdf ... --png ...` would (default width).
# Output -> reproduction/v3/out/PS_figure_python_corrected.{pdf,png}.
# Known difference: the current script (edited 2026-08-14) typesets labels with LaTeX/Latin Modern
# (needs a LaTeX installation with lmodern); the manuscript PDF (2026-08-06) used matplotlib mathtext.
# Geometry and printed values are the same; label glyphs differ.
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'reproduction/v3/out'; OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / 'scripts'))
from make_ps_figure import build_figure
build_figure(OUT / 'PS_figure_python_corrected.pdf', OUT / 'PS_figure_python_corrected.png')
print('wrote', OUT / 'PS_figure_python_corrected.pdf')
