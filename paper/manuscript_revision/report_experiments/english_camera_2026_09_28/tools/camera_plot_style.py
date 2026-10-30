"""Shared visual conventions from the approved cumulative-regret renderer."""
import matplotlib.pyplot as plt
from plot_corrected_results import COLORS as TRAJECTORY_COLORS

COLORS = dict(TRAJECTORY_COLORS)
# All GridUCB curves in the coefficient experiments use the matched grid.
COLORS.update({'GridUCB': '#4472C4', 'GridUCB matched': '#4472C4',
               'GridUCB coarse': '#ED7D31'})
SCALE_COLORS = {0: '#4472C4', 1: '#8C564B', 2: '#ED7D31', 4: '#228B22', 6: '#CC79A7'}
SCALE_DASHES = {0: (), 1: (2, 1), 2: (5, 2), 4: (1, 2), 6: (5, 2, 1, 2)}

def configure():
    """Use compact-panel type sizes while retaining the trajectory font family."""
    plt.rcdefaults()
    plt.rcParams.update({
        'font.family': 'DejaVu Sans', 'font.size': 10,
        'axes.labelsize': 10, 'axes.titlesize': 11,
        'legend.fontsize': 10, 'xtick.labelsize': 9, 'ytick.labelsize': 9,
        'axes.linewidth': .8, 'pdf.fonttype': 42, 'ps.fonttype': 42,
        'mathtext.fontset': 'dejavusans',
    })

def tidy(ax):
    """Match the full frame and light major grid of the trajectory panels."""
    for spine in ax.spines.values():
        spine.set_visible(True)
    ax.grid(True, which='major', alpha=.28)
    ax.set_axisbelow(True)
