from pathlib import Path
import shutil,json,hashlib,re
p=Path('/Users/yusuke/Desktop/Program/LiP-UCB/paper/manuscript_revision/report_experiments/japanese_edited_2026_09_28');bak=p/'before_2d_clarification';bak.mkdir(exist_ok=True)
for name in ['camera_ja','compressed_ja','full_ja']:
 for ext in ['tex','pdf']:
  f=p/f'{name}.{ext}'
  if not (bak/f.name).exists():shutil.copy2(f,bak/f.name)
f=p/'table_prod_2d_ja.tex'
if not (bak/f.name).exists():shutil.copy2(f,bak/f.name)
s=f.read_text();start=s.index(r'\caption{');end=s.index(r'\label{tab:prod-2d}')
caption=r'''\caption{\textbf{2次元問題における探索係数調整後の累積リグレット。}問題例は \texttt{single\_peak\_2d\_mid}、観測モデルは Gaussian 雑音、評価予算は $T=10^4$ とする。各手法の探索係数 $C^\star$ は、40回の調整用試行で得た累積リグレット $R_T$ の中央値が13候補中で最小となる係数を選ぶ。その後、調整用試行とは異なる seed を用いて、各手法を400回評価する。上段は、この400試行の $R_T$ の平均、中央値、四分位範囲（第25--第75百分位数）、および第95百分位数 $p_{95}$ を示す。$p_{95}$ は試行間の累積リグレット分布の上側を表す実測の統計量であり、理論上界そのものではない。下段は、各比較手法に対する LiP-UCB の $R_T$ の中央値同士の比と、$p_{95}$ 同士の比を示す。いずれも分子が LiP-UCB、分母が行に記した比較手法の値であり、比が1未満なら LiP-UCB の値が小さい。下段の角括弧は、それぞれの比の95\%ブートストラップ信頼区間である。同じ seed を用いた両手法の評価用試行を一組として再標本化し、信頼区間を求めた。上段の太字は、累積リグレットの平均・中央値・$p_{95}$ の各指標について3手法中で最小の値を示す。太字は統計的有意差を意味しない。下段の $^\ast$ は、比の信頼区間が1を含まないことを示す。}
'''
s=s[:start]+caption+s[end:]
s=s.replace('LiP-UCB を各比較手法で割った比','累積リグレットの統計量の比（LiP-UCB／比較手法）')
s=s.replace('手法 & 比 [95\\% 区間] & 比 [95\\% 区間] ($p_{95}$)', '比較手法 & 中央値の比 [95\\% 信頼区間] & $p_{95}$ の比 [95\\% 信頼区間]')
f.write_text(s)
setup=r'''2次元の問題例 \texttt{single\_peak\_2d\_mid} でも、Gaussian 雑音の下で、$T=10^4$ における累積リグレット $R_T$ を比較した。探索係数 $C^\star$ は、各手法について、40回の調整用試行で得た $R_T$ の中央値が13候補中で最小となる係数を選んだ。その係数を用い、調整用試行とは異なる seed による400回の評価用試行で、$R_T$ の中央値と第95百分位数 $p_{95}$ を求めた（\hyperref[tab:prod-2d]{表~\ref*{tab:prod-2d}}）。'''
results=r'''LiP-UCB の累積リグレットの中央値を GridUCB の中央値で割った比は $1.04$、その比の95\%信頼区間は $[0.99,1.08]$ であり、中央値の手法間の差は統計的に確認できなかった。一方、累積リグレットの $p_{95}$ 同士の比は $1.84$ であり、LiP-UCB の値が大きかった。HOO に対する LiP-UCB の比は、累積リグレットの中央値では $1.64$、$p_{95}$ では $2.25$ だった。'''
conclusion=r'''したがって、各手法の探索係数を調整すれば LiP-UCB の累積リグレットの中央値と $p_{95}$ が比較手法以下になる、という仮説は棄却された。中央値を基準に探索係数を調整した後も、評価用試行の累積リグレット分布の上側、すなわちリグレットが大きくなる側には手法間の差が残った。両比較手法に対する LiP-UCB の比は、中央値同士よりも $p_{95}$ 同士で大きかった。'''
f=p/'camera_ja.tex';s=f.read_text();a=s.index(r'\paragraph{2 次元}');b=s.index(r'\input{table_prod_2d_ja.tex}',a);s=s[:a]+r'\paragraph{2 次元}'+'\n'+setup+'\n\n'+results+'\n\n'+conclusion+'\n\n'+s[b:];f.write_text(s)
f=p/'full_ja.tex';s=f.read_text();a=s.index(r'\subsection{E4：');b=s.index(r'\input{table_prod_2d_ja.tex}',a);t=s[a:b]
t=t.replace('13 点の $C$ を 調整用 seed $0$--$39$ で掃引し、累積リグレットの中央値を最小にする候補を選ぶ。','各手法を13候補の $C$ で実行し、調整用 seed $0$--$39$ の40試行で得た累積リグレット $R_T$ の中央値を最小にする候補を選ぶ。')
t=t.replace('評価：seed $10000$--$10399$（$n=400$）。','評価：調整用試行とは異なる seed $10000$--$10399$ を用い、各手法につき400試行を行う。')
t=t.replace('$p_{95}$ の分布に依存しない区間の幅が\n    推定値の 50--86\\% に達するため。','累積リグレットの第95百分位数 $p_{95}$ に対する分布に依存しない信頼区間の幅が、$p_{95}$ の推定値の50--86\\%に達するため。')
t=t.replace('探索量の違いを除いたうえで残る差を、評価用試行の累積リグレットの95パーセンタイル $p_{95}$ で測る。','各手法の探索係数を調整した後の性能差を、評価用400試行の累積リグレット $R_T$ の中央値と第95百分位数 $p_{95}$ で比較する。')
t=t.replace('各手法で選択した $C^\\star$ を用いれば、LiP-UCB は他手法と同等以上になる。','各手法で選択した $C^\\star$ を用いれば、LiP-UCB の累積リグレットの中央値と $p_{95}$ は、GridUCB および HOO の対応する値以下になる。')
t=t.replace('のとおりである。','のとおりである。以下の比は LiP-UCB の累積リグレットの統計量を比較手法の同じ統計量で割った値、角括弧は各比の95\\%信頼区間である。',1)
x=t.index(r'\paragraph{解釈}');y=t.index(r'\begin{basis}',x);t=t[:x]+r'\paragraph{解釈}'+'\n'+results+'\n\n'+conclusion+'\n\n'+t[y:];f.write_text(s[:a]+t+s[b:])
f=p/'compressed_ja.tex';s=f.read_text();a=s.index(r'\subsection*{E4：');b=s.index(r'\input{table_prod_2d_ja.tex}',a);t=s[a:b]
x=t.index(r'\begin{description}')
t=t[:x]+r'''\begin{description}
  \item[設定] \texttt{single\_peak\_2d\_mid}、Gaussian 雑音、$T=10^4$。各手法の $C^\star$ は、調整用40試行の累積リグレット中央値を13候補中で最小にする係数とする。
  \item[実験の目的] 調整用試行とは異なる400試行で、各手法の累積リグレットの中央値と第95百分位数 $p_{95}$ を比較する。
  \item[仮説] 係数を調整した LiP-UCB の累積リグレットの中央値と $p_{95}$ は、GridUCB および HOO の対応する値以下になる。
  \item[結果] \hyperref[tab:prod-2d]{表~\ref*{tab:prod-2d}}。以下の比は LiP-UCB の累積リグレットの統計量を比較手法の同じ統計量で割った値、角括弧は比の95\%信頼区間である。GridUCB に対する比は中央値 $1.04$ $[0.99,1.08]$、$p_{95}$ $1.84$ $[1.60,2.15]$。HOO に対する比は中央値 $1.64$ $[1.54,1.74]$、$p_{95}$ $2.25$ $[1.90,2.70]$。
  \item[解釈] 仮説は\hyp{棄却された}。各手法の係数を調整した後も、評価用試行の累積リグレット分布の上側に差が残る。両比較手法に対する LiP-UCB の比は、中央値同士より $p_{95}$ 同士で大きい。
\end{description}
''';f.write_text(s[:a]+t+s[b:])
# Validate that every numerical table row is untouched.
old=(bak/'table_prod_2d_ja.tex').read_text();new=(p/'table_prod_2d_ja.tex').read_text()
rows=lambda text:[x for x in text.splitlines() if '&' in x and re.search(r'\d',x) and not x.startswith(('手法','比較手法'))]
assert rows(old)==rows(new)
(p/'table4_validation.json').write_text(json.dumps({'numerical_rows_unchanged':True,'numerical_rows_sha256':hashlib.sha256('\n'.join(rows(new)).encode()).hexdigest()},indent=2))
shutil.copy2(Path(__file__),p/'tools'/Path(__file__).name)
print('Clarified 2D prose, caption and column labels; all numerical rows unchanged.')

# Keep the 2D table inside appendix A.
for name in ['camera_ja','compressed_ja','full_ja']:
 f=p/f'{name}.tex';text=f.read_text().replace('\\input{table_prod_2d_ja.tex}\n','\\input{table_prod_2d_ja.tex}\n\\FloatBarrier\n');f.write_text(text)
