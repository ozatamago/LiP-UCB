"""Render appendix A only, retaining all plotted statistics and tuning choices."""
from pathlib import Path
import sys,json,hashlib,warnings
ROOT=Path('/Users/yusuke/Desktop/Program/LiP-UCB');sys.path.insert(0,str(ROOT/'scripts'))
import make_matched_beta_figure as source
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter,NullFormatter
import numpy as np
OUT=ROOT/'paper/manuscript_revision/report_experiments/japanese_edited_2026_09_28'
fm.fontManager.addfont('/System/Library/Fonts/Supplemental/Arial.ttf')
plt.rcParams.update({'font.family':['Arial',source.JA_FONT],'font.size':10,'axes.labelsize':10,'xtick.labelsize':9,'ytick.labelsize':9,'axes.linewidth':.65,'pdf.fonttype':42,'ps.fonttype':42,'mathtext.fontset':'custom','mathtext.rm':'Arial','mathtext.it':'Arial:italic','mathtext.bf':'Arial:bold'})
styles={'LiP-UCB':('-',None),'GridUCB':('--',None),'HOO':(':',None)}
fig=plt.figure(figsize=(7.0,4.5))
axes=[fig.add_axes([.115,.31,.35,.43]),fig.add_axes([.60,.31,.35,.43])]
table=source.load();plotted={}
for j,(ax,b) in enumerate(zip(axes,source.BENCHMARKS)):
 for m in source.METHODS:
  series=table[(b,m)];cs=sorted(series)
  assert all(len(series[c])==40 for c in cs)
  med=np.array([np.median(series[c]) for c in cs]);q1=np.array([np.percentile(series[c],25) for c in cs]);q3=np.array([np.percentile(series[c],75) for c in cs])
  col=source.COLORS[m];ls=styles[m][0]
  ax.fill_between(cs,q1,q3,color=col,alpha=.13,lw=0)
  ax.plot(cs,med,color=col,ls=ls,lw=1.8,zorder=3)
  k=cs.index(source.SELECTION[f'{b}|{m}'])
  ax.plot(cs[k],med[k],marker='D',ms=5.5,color=col,mec='white',mew=.8,zorder=5)
  plotted[b+'|'+m]={'C':cs,'median':med.tolist(),'q1':q1.tolist(),'q3':q3.tolist(),'selected_C':cs[k]}
 ax.set_xscale('log');ax.set_yscale('log');ax.set_xlim(.0015,12);ax.set_ylim(9,2200)
 ax.set_xticks([.01,.1,1,10]);ax.set_yticks([10,100,1000])
 for axis in [ax.xaxis,ax.yaxis]:axis.set_major_formatter(FuncFormatter(source._plain));axis.set_minor_formatter(NullFormatter())
 ax.tick_params(which='major',pad=5,length=3);ax.tick_params(which='minor',length=1.5)
 ax.grid(axis='y',which='major',color='#dddddd',lw=.5);ax.set_axisbelow(True)
 ax.spines['top'].set_visible(False);ax.spines['right'].set_visible(False)
 title=f"({'ab'[j]}) {b}（近最適次元 {'0' if j==0 else '0.48'}）"
 ax.set_title(title,pad=16,fontsize=10)
axes[0].set_ylabel('累積リグレットの中央値（T = 10000）',labelpad=10)
fig.legend(handles=[Line2D([],[],color=source.COLORS[m],ls=styles[m][0],lw=1.8,label=m) for m in source.METHODS],loc='upper center',bbox_to_anchor=(.54,.98),ncol=3,frameon=False,handlelength=3,handletextpad=.9,columnspacing=2.5,borderaxespad=0)
fig.text(.53,.175,'探索係数 C（β(t) = C log(t + 1)）',ha='center',va='center')
fig.text(.53,.092,'各線：評価用40試行の中央値　帯：四分位範囲（25–75%）',ha='center',va='center',fontsize=9)
fig.text(.53,.035,'◆：調整用16試行の累積リグレット中央値で選択した C*',ha='center',va='center',fontsize=9)
fig.canvas.draw();renderer=fig.canvas.get_renderer()
legend=fig.legends[0].get_window_extent(renderer)
gaps=[(legend.y0-ax.title.get_window_extent(renderer).y1)*72/fig.dpi for ax in axes]
assert min(gaps)>10,gaps
with warnings.catch_warnings():
 warnings.filterwarnings('error',message='Glyph .* missing.*')
 fig.savefig(OUT/'figures/matched_beta_ja.pdf',pad_inches=.05)
 fig.savefig(OUT/'figures/matched_beta_ja.png',dpi=200)
(OUT/'appendix_a_plot_validation.json').write_text(json.dumps({'legend_title_gap_pt':gaps,'input_sha256':hashlib.sha256(source.RUNS.read_bytes()).hexdigest(),'plotted':plotted},indent=2))
print('Rendered appendix-A figure; legend/title gaps (pt):',gaps)
