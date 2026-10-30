# Figures fig:gg_plugin_fixation_four_frames and fig:lip_ucb_mechanism_four_frames
# (figures/gg_faithful_mechanism_aligned_grid.pdf, figures/lip_ucb_mechanism_aligned_grid.pdf).
# Mirrors (byte-unchanged original): scripts/make_aligned_mechanism_figures.py (main() calls the same two
# functions with output under paper/manuscript_revision/figures/). Deterministic in-script simulation
# (seed 0); no data inputs. Output -> reproduction/v3/out/.
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'reproduction/v3/out'; OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / 'scripts'))
from make_aligned_mechanism_figures import create_lip_figure, create_gg_figure
create_lip_figure(OUT / 'lip_ucb_mechanism_aligned_grid.pdf')
create_gg_figure(OUT / 'gg_faithful_mechanism_aligned_grid.pdf')
print('wrote', OUT / 'lip_ucb_mechanism_aligned_grid.pdf', OUT / 'gg_faithful_mechanism_aligned_grid.pdf')
