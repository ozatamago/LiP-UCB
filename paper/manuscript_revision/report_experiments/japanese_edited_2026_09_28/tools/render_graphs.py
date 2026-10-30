from pathlib import Path
import sys,json,re
ROOT=Path('/Users/yusuke/Desktop/Program/LiP-UCB')
OUT=ROOT/'paper/manuscript_revision/report_experiments/japanese_edited_2026_09_28/figures'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'scripts'))
def load(name):
 path=ROOT/'scripts'/name;s=path.read_text()
 # Increase annotation fonts only; calculations and plotted coordinates stay intact.
 
 for size in ['6.2','6.8','7.5','7','8']:s=re.sub(r'fontsize='+re.escape(size)+r'(?![.0-9])','fontsize=9',s)
 s=s.replace('\"font.size\": 8','\"font.size\": 9')
 if name=='make_ablation42_figures.py':
  s=s.replace('loc="upper left", labelspacing=0.35, handlelength=2.4,','loc="lower left", bbox_to_anchor=(0, 1.02), ncol=2, columnspacing=0.8, labelspacing=0.35, handlelength=1.8,')
  s=s.replace('ax.set_title(text["panel"][bench], fontsize=9, pad=5)', 'ax.set_title(text["panel"][bench], fontsize=9, pad=5, y=1.27)')
 if name=='make_matched_beta_figure.py':
  s=s.replace('fontsize=9, frameon=False, loc="upper left")','fontsize=9, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.08), ncol=3)')
  s=s.replace('ax.set_title(text["panel"][bench], fontsize=9, pad=5)', 'ax.set_title(text["panel"][bench], fontsize=9, pad=5, y=1.20)')
 d={'__file__':str(path),'__name__':'audit_plot'};exec(compile(s,str(path),'exec'),d);d['OUTDIR']=OUT;return d
m=load('make_matched_beta_figure.py')
m['TEXT']['ja']['band']='実線：評価用40試行の中央値　帯：四分位範囲\n菱形：調整用試行で選択した C*'
print(m['draw']('ja'))
a=load('make_ablation42_figures.py')
a['TEXT']['ja'].update(f1_y1='伝播による包絡の変化量',f1_note='実線：150試行の中央値　帯：対応のあるブートストラップ95%区間\n破線：リグレット比 1',f2_x='共通の探索係数 C（β(t) = C log(t+1)）',f2_note='実線：40試行の中央値　帯：LiP-UCB の四分位範囲\n菱形：各比較対象の評価曲線上の最小値')
original_save=a['save']
def save_with_layout(fig,stem,lang):
 if stem=='ablation42_multiscale':
  fig.set_size_inches(7.2,4.2)
  for j,ax in enumerate(fig.axes):
   ax.set_position([0.10+0.49*j,0.28,0.37,0.40])
   ax.title.set_position((0.5,1.45))
  fig._supxlabel.set_position((0.5,0.14))
  for text in fig.texts:
   if text is not fig._supxlabel:text.set_position((0.5,0.025))
 return original_save(fig,stem,lang)
a['save']=save_with_layout
s=json.loads((a['REVISION']/'summary_4_2.json').read_text())
print(a['figure_propagation'](s,'ja'));print(a['figure_multiscale'](s,'ja',horizon=max(a['R'].SWEEP_HORIZONS)))
o=load('make_oracle_figure.py');o['TEXT']['ja'].update(title1='最大化方法と累積リグレット',title2='許容集合に最適点を含む割合')
print(o['draw']('ja'))
