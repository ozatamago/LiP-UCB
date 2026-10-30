from pathlib import Path
import shutil,hashlib,json
p=Path('/Users/yusuke/Desktop/Program/LiP-UCB/paper/manuscript_revision/report_experiments/japanese_edited_2026_09_28');bak=p/'before_table3_caption';bak.mkdir(exist_ok=True)
f=p/'table_s1_tuned_ja.tex'
for x in [f,*p.glob('*_ja.pdf')]:
 if not (bak/x.name).exists():shutil.copy2(x,bak/x.name)
s=f.read_text();start=s.index(r'\caption{');end=s.index(r'\label{tab:tuned}')
caption=r'''\caption{\textbf{探索係数を調整した3手法の累積リグレット。}各問題例について、Gaussian 雑音の下で $T=10^4$ 回の観測を行ったときの累積リグレット $R_T$ を比較する。探索係数 $C^\star$ は、手法と問題例の組合せごとに、16回の調整用試行で得た $R_T$ の中央値が13候補中で最小となる係数を選ぶ。その後、調整用試行とは異なる seed を用い、各手法・各問題例につき400回の評価用試行を行う。手法名の行には、この400試行の $R_T$ の中央値、四分位範囲（第25--第75百分位数）、および第95百分位数 $p_{95}$ を示す。中央値と $p_{95}$ は、値が小さいほど累積リグレットが小さいことを表す。「LiP-UCB / 比較手法」の行は、両手法の $R_T$ の中央値同士の比、または $p_{95}$ 同士の比を示し、分子はいずれも LiP-UCB の値である。比が1未満なら LiP-UCB、1を超えるなら比較手法の値が小さい。比に添えた角括弧は、その比の95\%ブートストラップ信頼区間であり、手法名の行の四分位範囲とは異なる。同じ seed を用いた両手法の評価用試行を一組として再標本化し、信頼区間を求めた。信頼区間が1を含まない場合に、対応する統計量の手法間の差を統計的に確認できたと判定する。太字は、各問題例で $R_T$ の中央値または $p_{95}$ が3手法中で最小の値を示す。太字自体は統計的有意差を意味しない。}
'''
f.write_text(s[:start]+caption+s[end:])
assert f.read_text().split(r'\label{tab:tuned}')[1]==s.split(r'\label{tab:tuned}')[1]
(p/'table3_caption_validation.json').write_text(json.dumps({'scope':'Caption only','table_body_unchanged':True,'table_body_sha256':hashlib.sha256(s.split(r'\label{tab:tuned}')[1].encode()).hexdigest()},indent=2))
shutil.copy2(Path(__file__),p/'tools'/Path(__file__).name)
print('Caption rewritten; table body and every numerical cell unchanged.')
