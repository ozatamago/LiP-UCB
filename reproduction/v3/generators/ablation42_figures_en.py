# Figures fig:ablation42-propagation and fig:ablation42-multiscale (EN:
# ablation42_propagation_en.pdf, ablation42_multiscale_en.pdf).
# I/O changes: repo root from this file's location (was a hard-coded /Users/... path); figures ->
# reproduction/v3/out/; section_b_plot_validation.json -> reproduction/v3/out/section_b_en/; camera_plot_style is imported from its original folder.
# Mirrors (byte-unchanged original): paper/manuscript_revision/report_experiments/english_camera_2026_09_28/tools/render_section_b.py
# Changes vs. the original are limited to the I/O lines listed above; plotting/table code is unchanged.
"""Redraw only section B figures, using the saved summary without rerunning trials."""
from pathlib import Path
import sys,json,warnings,hashlib,shutil
import numpy as np
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'scripts'))
import make_ablation42_figures as m
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.ticker import FuncFormatter,NullFormatter,LogLocator
P=ROOT/'reproduction/v3/out/section_b_en';OUT=ROOT/'reproduction/v3/out';P.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'paper/manuscript_revision/report_experiments/english_camera_2026_09_28/tools'))
from camera_plot_style import configure, tidy as style_axes, COLORS, SCALE_COLORS, SCALE_DASHES
configure()
m.REFERENCE = COLORS['LiP-UCB']
summary_path=m.REVISION/'summary_4_2.json';s=json.loads(summary_path.read_text());validation={'source':str(summary_path),'sha256':hashlib.sha256(summary_path.read_bytes()).hexdigest(),'figures':{}}
def tidy(ax):
 style_axes(ax);ax.tick_params(pad=5,length=3)
 for axis in [ax.xaxis,ax.yaxis]:axis.set_major_formatter(FuncFormatter(m._plain));axis.set_minor_formatter(NullFormatter())
def save(fig,name):
 with warnings.catch_warnings():
  warnings.filterwarnings('error',message='Glyph .* missing.*')
  fig.canvas.draw();fig.savefig(OUT/(name+'.pdf'),bbox_inches='tight',pad_inches=.10);fig.savefig(OUT/(name+'.png'),dpi=180,bbox_inches='tight',pad_inches=.10)
 plt.close(fig)
fig=plt.figure(figsize=(7,5.6));plot=[]
for col,b in enumerate(m.BENCHMARKS):
 x=.14+.46*col
 top=fig.add_axes([x,.57,.34,.28]);bottom=fig.add_axes([x,.22,.34,.25])
 keys=[f'{b}|{v}' for v in m.SIGMAS];rs=[s['A'][k]['ratio_median'] for k in keys]
 y=np.array([r['ratio'] for r in rs]);lo=np.array([r['lo'] for r in rs]);hi=np.array([r['hi'] for r in rs])
 top.axhline(1,color='#555555',ls='--',lw=.9);top.fill_between(m.SIGMAS,lo,hi,color=m.REFERENCE,alpha=.17,lw=0);top.plot(m.SIGMAS,y,color=m.REFERENCE,lw=2.4,marker='o',ms=3.5)
 top.set_ylim(.80,1.04);top.set_yticks([.8,.9,1]);top.set_title(f"({'ab'[col]}) {b}",fontsize=10,pad=15)
 gs=[s['D'][k]['gap_domain'] for k in keys];v=np.array([g['median'] for g in gs]);q1=np.array([g['q1'] for g in gs]);q3=np.array([g['q3'] for g in gs])
 bottom.fill_between(m.SIGMAS,q1,q3,color=COLORS['HOO'],alpha=.17,lw=0);bottom.plot(m.SIGMAS,v,color=COLORS['HOO'],lw=1.8,marker='s',ms=3.5)
 bottom.set_yscale('log');bottom.set_ylim(.00002,.4);bottom.set_yticks([.0001,.001,.01,.1]);bottom.set_title(f"({'cd'[col]}) Bounds under a common history",fontsize=10,pad=13)
 for ax in [top,bottom]:ax.set_xscale('log');ax.set_xticks([.01,.1]);ax.set_xlim(.008,.4);tidy(ax)
 top.tick_params(labelbottom=False)
 if col==0:top.set_ylabel('Ratio of median regrets',labelpad=12);bottom.set_ylabel('Mean upper-bound gap',labelpad=12)
 plot.append({'bench':b,'sigma':list(m.SIGMAS),'ratio':y.tolist(),'ci_low':lo.tolist(),'ci_high':hi.tolist(),'gap':v.tolist(),'q1':q1.tolist(),'q3':q3.tolist()})
fig.text(.54,.975,'T = 10000; top: LiP-UCB / no propagation; dashed line: ratio 1',ha='center',va='top',fontsize=9)
fig.text(.54,.135,'Gaussian noise standard deviation $\\sigma$',ha='center',va='center')
fig.text(.54,.074,'Top: ratio of medians (150 runs); bands: 95% confidence intervals',ha='center',fontsize=9)
fig.text(.54,.025,'Bottom: median diagnostic (20 runs); bands: IQRs',ha='center',fontsize=9)
validation['figures']['propagation']=plot;save(fig,'ablation42_propagation_en')
fig=plt.figure(figsize=(7,4.9));plot=[]
for col,b in enumerate(m.BENCHMARKS):
 ax=fig.add_axes([.11+.48*col,.29,.35,.36]);entry=s['F'][f'{b}|{max(m.R.SWEEP_HORIZONS)}'];cs=np.array(entry['coefficients'])
 names=['LiP-UCB']+[f'm={v}' for v in m.SWEEP_SCALES[b]];handles=[]
 for j,name in enumerate(names):
  curve=entry['curves'][name];y=np.array([r['median'] for r in curve]);q1=np.array([r['q1'] for r in curve]);q3=np.array([r['q3'] for r in curve]);color=m.REFERENCE if j==0 else SCALE_COLORS[int(name.split("=")[1])]
  dash=() if j==0 else SCALE_DASHES[int(name.split("=")[1])]
  line,=ax.plot(cs,y,color=color,lw=2.4 if j==0 else 1.8,zorder=3,label='LiP-UCB' if j==0 else 'Fixed '+name);line.set_dashes(dash)
  ax.fill_between(cs,q1,q3,color=color,alpha=.13 if j==0 else .07,lw=0)
  k=int(np.argmin(y));ax.plot(cs[k],y[k],marker='D',ms=4.5,color=color,mec='white',mew=.65)
  handles.append(line);plot.append({'bench':b,'method':name,'C':cs.tolist(),'median':y.tolist(),'q1':q1.tolist(),'q3':q3.tolist(),'display_min_C':float(cs[k])})
 ax.set_xscale('log');ax.set_yscale('log');ax.set_xlim(.012,11);ax.set_xticks([.1,1,10]);ax.yaxis.set_major_locator(LogLocator(base=10,subs=[1,2,5]));tidy(ax)
 ax.legend(handles=handles,loc='lower left',bbox_to_anchor=(-.02,1.07),ncol=2,frameon=False,fontsize=9,handlelength=2.4,handletextpad=.7,columnspacing=1.1,labelspacing=.7,borderaxespad=0)
 fig.text(.285+.48*col,.87,f"({'ab'[col]}) {b}",ha='center',va='top',fontsize=10)
 if col==0:ax.set_ylabel('Median cumulative regret',labelpad=10)
fig.text(.53,.19,'Exploration coefficient $C$  ($\\beta_t=C\\log(t+1)$)',ha='center',va='center')
fig.text(.53,.115,'T = 10000, sigma = 0.1; lines: medians of 40 evaluation runs',ha='center',fontsize=9)
fig.text(.53,.068,'Bands: IQRs; diamonds: minima of the evaluation curves',ha='center',fontsize=9)
fig.text(.53,.022,'Diamonds do not mark coefficients selected on tuning runs',ha='center',fontsize=9)
validation['figures']['multiscale']=plot;save(fig,'ablation42_multiscale_en')
(P/'section_b_plot_validation.json').write_text(json.dumps(validation,indent=2))
# Script already resides in the independent English output directory.
print('Rendered both B figures with DejaVu Sans, separated annotations and correct band definitions.')
