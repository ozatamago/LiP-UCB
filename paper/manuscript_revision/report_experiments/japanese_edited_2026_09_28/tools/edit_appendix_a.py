from pathlib import Path
import shutil,json,hashlib,re
p=Path('/Users/yusuke/Desktop/Program/LiP-UCB/paper/manuscript_revision/report_experiments/japanese_edited_2026_09_28');bak=p/'frozen_before_appendix_a';bak.mkdir(exist_ok=True)
for pat in ['*.tex','*_ja.pdf']:
 for f in p.glob(pat):
  if not (bak/f.name).exists():shutil.copy2(f,bak/f.name)
(bak/'figures').mkdir(exist_ok=True)
for f in (p/'figures').glob('*'):
 if not (bak/'figures'/f.name).exists():shutil.copy2(f,bak/'figures'/f.name)
for i in range(1,4):
 f=p.parents[3]/'tmp' # Record existing camera-page renders separately.
 src=Path('/Users/yusuke/Desktop/Program/LiP-UCB/tmp/pdfs/japanese_audit/final')/f'camera_ja-{i:02d}.png'
 if not (bak/src.name).exists():shutil.copy2(src,bak/src.name)
selection=r'ここで $C^\star$ は、試した13候補のうち、調整用試行における累積リグレット $R_T$ の中央値を最小にする探索係数である。問題例と手法ごとに選択し、調整に使わなかった試行で性能を評価する。'
quantile=r'''$p_{95}$ は、同じ問題例・手法・探索係数で行った評価用試行における累積リグレット $R_T$ の95パーセンタイルである。累積リグレットを小さい順に並べたときの95\%点に相当し、リグレットが大きくなる側の性能を表す。定理の高確率上界は、確率 $1-\delta$ 以上で累積リグレットを抑える理論的な境界である。$\delta=0.05$ では95\%という確率水準が共通するが、実測の $p_{95}$ は理論上界そのものではない。本節は定理と異なる探索係数を用いるため、理論保証の検証としては扱わない。'''
for n in ['camera_ja','compressed_ja','full_ja']:
 f=p/f'{n}.tex';s=f.read_text()
 start=s.index(r'\section{探索係数をそろえた比較}') if n=='camera_ja' else s.index(r'\section'+('*' if n=='compressed_ja' else '')+'{補助実験 1：探索係数をそろえた比較}')
 end=s.index(r'\section{構成要素の寄与}',start) if n=='camera_ja' else s.index(r'\section'+('*' if n=='compressed_ja' else '')+'{補助実験 2：構成要素の寄与}',start)
 a=s[start:end]
 a=a.replace(r'$\beta_t=C\log(t+1)$ を与える。',r'$\beta_t=C\log(t+1)$ を与え、評価予算 $T=10^4$ における累積リグレット $R_T$ を比較する。')
 a=a.replace(r'$\beta_t=C\log(t+1)$ を与え、$C$ を掃引する。',r'$\beta_t=C\log(t+1)$ を与え、$C$ を掃引して、評価予算 $T=10^4$ における累積リグレット $R_T$ を比較する。')
 a=re.sub(r'\$C\^\\star\$ は 調整用 seed 上の中央値で選び、重ならない\s*評価用 seed で評価する。',selection.replace('\\','\\\\'),a)
 if n!='camera_ja':
  idx=a.index('\n\n',a.index('主実験の差から'))
  a=a[:idx]+'\n\n'+selection+a[idx:]
 a=a.replace('各手法の最良の $C$','各手法で調整用試行の累積リグレット中央値を最小にする $C$')
 a=a.replace('各手法で最良となる $C$','調整用試行の累積リグレット中央値を最小にする $C$')
 a=a.replace('各手法で最良の $C$ を用いれば','各手法で選択した $C^\\star$ を用いれば')
 a=a.replace('各手法の最良の $C$ での比較','各手法で選択した $C^\\star$ での比較')
 a=a.replace('上界に対応する $p_{95}$ で\n    測る。','評価用試行の累積リグレットの95パーセンタイル $p_{95}$ で測る。')
 a=a.replace('上界に対応する $p_{95}$ で測る。','評価用試行の累積リグレットの95パーセンタイル $p_{95}$ で測る。')
 a=a.replace('最良の $C$ を用いてもなお残る差を、上界に対応する $p_{95}$ で測った', '各手法の探索係数を調整した後の性能差を、評価用400試行における累積リグレットの中央値と $p_{95}$ で比較した')
 a=a.replace('その差は特に分布の裾に現れる。','累積リグレットが大きくなる側、すなわち試行間の累積リグレット分布の上側の裾でも差が見られる。')
 a=a.replace('LiP-UCB の差は特に分布の裾に現れる。','試行間の累積リグレット分布の上側の裾でも、LiP-UCB と比較手法の差が見られる。')
 a=a.replace('特に分布の裾で大きい。','試行間の累積リグレット分布の上側の裾では、中央値の比よりも大きな比が観測された。')
 a=a.replace('分布の裾で特に大きい。','試行間の累積リグレット分布の上側の裾では、中央値の比よりも大きな比が観測された。')
 a=a.replace('LiP-UCB は分布の裾が重い。','LiP-UCB は、試行間の累積リグレットの95パーセンタイルが比較手法より大きい。')
 a=a.replace('LiP-UCB のリグレット\n分布は裾が重い。','LiP-UCB では、評価用試行の累積リグレットの95パーセンタイルが GridUCB より大きい。')
 a=a.replace('$C^\\star$ は 調整用 seed 上の中央値で選ぶ。','$C^\\star$ は調整用試行の累積リグレットの中央値を最小にする候補として選ぶ。')
 a=a.replace('中央値で選ぶ。','累積リグレットの中央値を最小にする候補を選ぶ。')
 # Define the tail metric before reporting it, in every version.
 anchor=r'\paragraph{1 次元}' if n=='camera_ja' else (r'\subsection*{S1' if n=='compressed_ja' else r'\subsection{S1')
 idx=a.index(anchor);a=a[:idx]+quantile+'\n\n'+a[idx:]
 if n=='camera_ja':
  a=a.replace('（\\hyperref[fig:matched]{図~\\ref*{fig:matched}}）。','（\\hyperref[fig:matched]{図~\\ref*{fig:matched}}の左パネル、右パネル）。')
 assert s[:start]==(bak/f.name).read_text()[:start]
 f.write_text(s[:start]+a+s[end:])
f=p/'figure_s1_matched_ja.tex';s=f.read_text().replace('探索水準を揃えた場合。','探索係数と累積リグレットの関係。').replace('実線は中央値','各線は中央値').replace('菱形は調整用試行で選んだ各手法の $C^\\star$。','菱形は調整用試行の累積リグレット中央値を13候補中で最小にする各手法の $C^\\star$。四分位範囲は試行間のばらつきであり、信頼区間ではない。手法間の差の検定は表~\\ref{tab:tuned} に示す。').replace('各手法を自身の最良係数で比較したものが','各手法を調整用試行で選択した $C^\\star$ で比較したものが');f.write_text(s)
f=p/'table_prod_2d_ja.tex';s=f.read_text().replace('$40$ 回の調整用試行の中央値で選んだ自身の $C^\\star$','$40$ 回の調整用試行における累積リグレットの中央値を13候補中で最小にする $C^\\star$').replace('$p_{95}$ の列は本論文の高確率上界が対象とする量であり、主張はその値に基づいて述べる必要がある。','$p_{95}$ は評価用試行の累積リグレットの95パーセンタイルであり、理論上界そのものではない。');f.write_text(s)
shutil.copy2(Path(__file__),p/'tools'/Path(__file__).name)
print('Edited only appendix A and its figure/table captions; main-section sources frozen.')
