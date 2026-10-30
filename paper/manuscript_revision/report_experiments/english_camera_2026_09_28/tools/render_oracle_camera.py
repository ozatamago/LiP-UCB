"""Render Appendix C with aligned panels and explicit uncertainty labels."""
from pathlib import Path
import sys,json,hashlib,warnings
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter,NullFormatter
HERE=Path(__file__).resolve().parents[1]
ROOT=Path(__file__).resolve().parents[5]
sys.path.insert(0,str(ROOT/'scripts'))
from _jafont import japanese_family
from _persist import Store,REVISION
source=REVISION/'summary_4_3.json';s=json.loads(source.read_text());assert not s['partial']
qs=sorted(s['levels'],key=float);z=np.array([s['levels'][q]['zeta'] for q in qs])
reach={q:{} for q in qs}
for r in Store(REVISION,'oracle_4_3').records():
 k=r['key']
 if k['arm']=='oracle':
  q=str(float(k['q']));assert k['seed'] not in reach[q]
  reach[q][k['seed']]=r['extra']['fraction_rounds_xstar_in_tolerance_set']
ry=[];rl=[];rh=[]
for q in qs:
 assert len(reach[q])==120
 a=np.array(list(reach[q].values()));ry.append(float(np.median(a)));rl.append(float(np.quantile(a,.25)));rh.append(float(np.quantile(a,.75)))
 assert np.isclose(ry[-1],s['levels'][q]['arms']['oracle']['reach']['xstar_in_tolerance_set_median'])
from camera_plot_style import configure, tidy as style_axes, COLORS, SCALE_COLORS
configure()
fig=plt.figure(figsize=(7.2,4.8));ax=fig.add_axes([.10,.30,.36,.43]);ar=fig.add_axes([.62,.30,.34,.43])
colors={'grid': COLORS['GridUCB coarse'], 'grid_shifted': COLORS['PCT'], 'oracle': COLORS['GridUCB matched']}
labels={'grid':'Regular grid','grid_shifted':'Shifted grid','oracle':'Tolerance oracle'}
styles={'grid':('-', 's'),'grid_shifted':('--','^'),'oracle':('-.','o')};points={};handles=[]
for k in colors:
 d=[s['levels'][q]['arms'][k]['regret'] for q in qs]
 y=[r['median'] for r in d];lo=[r['q1'] for r in d];hi=[r['q3'] for r in d]
 line,=ax.plot(z,y,color=colors[k],ls=styles[k][0],marker=styles[k][1],ms=4,lw=1.8,label=labels[k]);handles.append(line)
 ax.fill_between(z,lo,hi,color=colors[k],alpha=.12,lw=0)
 points[k]={'median':y,'q1':lo,'q3':hi}
ex=s['exact'];line=ax.axhline(ex['median'],color=COLORS['LiP-UCB'],ls=':',lw=2.4,label='Exact maximization');handles.append(line)
ax.axhspan(ex['q1'],ex['q3'],color=COLORS['LiP-UCB'],alpha=.06,lw=0)
ax.set_yscale('log');ax.set_ylim(90,650);ax.set_yticks([100,200,500]);ax.set_ylabel('Median cumulative regret',labelpad=9)
ar.plot(z,ry,color=colors['oracle'],ls='-.',marker='o',ms=4,lw=1.8)
ar.fill_between(z,rl,rh,color=colors['oracle'],alpha=.12,lw=0)
ar.set_ylim(0,1.05);ar.set_yticks([0,.2,.4,.6,.8,1]);ar.set_ylabel('Fraction of audited rounds',labelpad=9)
for a in [ax,ar]:
 a.set_xscale('log');a.set_xlim(z[0]/1.18,z[-1]*1.18);a.set_xticks([.001,.01]);a.set_xlabel('Tolerance $\\zeta$ ($\\zeta=L\\rho$)',labelpad=9)
 for axis in [a.xaxis,a.yaxis]:axis.set_major_formatter(FuncFormatter(lambda x,_:f'{x:g}'));axis.set_minor_formatter(NullFormatter())
 style_axes(a);a.tick_params(pad=5)
ax.set_title('(a) Cumulative regret',fontsize=10,pad=14)
ar.set_title('(b) Oracle: $x^\\star$ is admissible',fontsize=10,pad=14)
fig.text(.53,.98,'triangle_peak08; T = 10000; Gaussian noise: sigma = 0.1; 120 runs',ha='center',va='top',fontsize=9)
fig.legend(handles=handles,loc='upper center',bbox_to_anchor=(.53,.92),ncol=2,frameon=False,fontsize=9,handlelength=3,columnspacing=2.2,labelspacing=.7)
fig.text(.53,.12,'Lines: medians across 120 runs; bands: IQRs (25th-75th percentiles)',ha='center',fontsize=9)
with warnings.catch_warnings():
 warnings.filterwarnings('error',message='Glyph .* missing.*')
 fig.canvas.draw()
 for ext in ['pdf','png']:fig.savefig(HERE/'figures'/f'oracle_gradation_camera_en.{ext}',dpi=200,bbox_inches='tight',pad_inches=.10)
validation={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'q':qs,'zeta':z.tolist(),'regret':points,'reach':{'median':ry,'q1':rl,'q3':rh},'axes_bounds':[list(a.get_position().bounds) for a in [ax,ar]]}
(HERE/'appendix_c_figure_data.json').write_text(json.dumps(validation,indent=2))
print('Figure rendered; summary medians verified; reach IQR from 960 saved runs')
