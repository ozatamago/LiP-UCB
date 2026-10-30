"""Add Gökcesu & Gökcesu (2022) noiseless lower bound to Table 1 and the text (Japanese)."""
import re, pathlib, sys
root = pathlib.Path(__file__).resolve().parents[2]
jp = root / 'japanese_reference' / 'main.tex'
bibs = [root / 'japanese_reference' / 'bib.bib', root / 'tmlr_anonymous' / 'bib.bib']

BIB = '''@misc{gokcesu2022minimax,
  author        = {G{\\"o}kcesu, Kaan and G{\\"o}kcesu, Hakan},
  title         = {Efficient Minimax Optimal Global Optimization of {L}ipschitz Continuous Multivariate Functions},
  year          = {2022},
  eprint        = {2206.02383},
  archiveprefix = {arXiv},
  primaryclass  = {cs.LG},
  note          = {arXiv:2206.02383}
}

'''
for b in bibs:
    s = b.read_text()
    if 'gokcesu2022minimax' not in s:
        s = s.replace('@inproceedings{gokcesu2024ps_aaai,', BIB + '@inproceedings{gokcesu2024ps_aaai,', 1)
        b.write_text(s)

src = jp.read_text()
def rep(old, new):
    global src
    assert src.count(old) == 1, (src.count(old), old[:80])
    src = src.replace(old, new)

# Table 1: noiseless lower bound, d>1
rep(r'''&
\RegCellLower{
\(\Omega_d\!\left(LT^{(d-1)/d}\right)\)\\
{\footnotesize 本稿の命題~\ref{v3:cor-minimax}}
}
''', r'''&
\RegCellLowerTall{
\(\Omega\!\left(L\sqrt d\,T^{(d-1)/d}\right)\)\\
\OneLineAuthor{\citeauthor{gokcesu2022minimax}~(\citeyear{gokcesu2022minimax})}\\[0.8mm]
\(\Omega_d\!\left(LT^{(d-1)/d}\right)\)\\
{\footnotesize 本稿の命題~\ref{v3:cor-minimax}}
}
''')
# caption
rep(r'''各欄の前提（期待値保証と高確率保証の違い、ノイズなしの比較範囲 $0<L\le T^{1/d}$、\citet{gokcesu2024ps_aaai}の多次元ノイズあり率の導出）は付録~\ref{app:table_assumptions}に述べる。''',
    r'''各欄の前提（期待値保証と高確率保証の違い、ノイズなしの比較範囲 $0<L\le T^{1/d}$、\citet{gokcesu2022minimax}の平均リグレット下界の累積形への換算、\citet{gokcesu2024ps_aaai}の多次元ノイズあり率の導出）は付録~\ref{app:table_assumptions}に述べる。''')

# Appendix A.1
rep(r'''ノイズなしの本研究の上下界は $0<L\le T^{1/d}$ の範囲で比較する。
下界は、\citet[ICML版命題~6]{malherbe2017}の証明と同種の局所的なピークの構成を値域 $[0,1]$ に合わせ、累積リグレットについて導いた命題~\ref{v3:cor-minimax}である。
固定した $L$ に対して、この条件は十分大きい $T$ で成立する。
''', r'''ノイズなしの本研究の上下界は $0<L\le T^{1/d}$ の範囲で比較する。
下界は、\citet[ICML版命題~6]{malherbe2017}の証明と同種の局所的なピークの構成を値域 $[0,1]$ に合わせ、累積リグレットについて導いた命題~\ref{v3:cor-minimax}である。
固定した $L$ に対して、この条件は十分大きい $T$ で成立する。
\citet[定理~2]{gokcesu2022minimax}に帰属させた $d>1$ のノイズなし下界は、同論文が平均リグレット $r_T=R_T/T$ について示した $\Omega(L\sqrt d\,T^{-1/d})$ を $T$ 倍した累積形である。
同論文は実数値のLipschitz関数を最小化し、与えられた $T$ 個のクエリ点に対して最適点を最も遠い位置に置く被覆半径の議論で、固定した $L$ に対する漸近的なオーダーを与える。
乱択方策の期待値、値域制約から生じる $\min\{T,\cdot\}$ の飽和、および定数は同論文では扱われないので、これらを明示した命題~\ref{v3:cor-minimax}と並記した。
一方、命題~\ref{v3:cor-minimax}の定数 $c_d$ は $\sqrt d$ を含まないため、$d$ への依存性では同論文の表示のほうが鋭い。
''')

# Related work paragraph
rep(r'''\citet{gokcesu2024ps_aaai}は、PS型手法とその変種の累積リグレットを解析する。同論文の多次元解析''',
    r'''\citet{gokcesu2022minimax}は、PS型の包絡線を構成せず所定の規則でクエリ点を生成する手法について、平均リグレット $O(L\sqrt d\,T^{-1/d})$ の上界と、固定したクエリ点集合から最も遠い位置に最適点を置く被覆半径の議論による同じオーダーの下界を示し、固定した $L$ に対するノイズなし平均リグレットのミニマックスオーダーを与えた。
\citet{gokcesu2024ps_aaai}は、PS型手法とその変種の累積リグレットを解析する。同論文の多次元解析''')

rep(r'''無雑音下界は、\citet[ICML版命題~6]{malherbe2017}の証明と同種の構成を値域制約に合わせて導く。命題~\ref{v3:cor-minimax}では $L$ と $T$ への依存性を明示する。''',
    r'''無雑音下界は、\citet[ICML版命題~6]{malherbe2017}の証明と同種の構成を値域制約に合わせて導く。累積リグレットの $T$ の指数 $(d-1)/d$ は\citet[定理~2]{gokcesu2022minimax}の平均リグレット下界を $T$ 倍したものと一致し、命題~\ref{v3:cor-minimax}は、これを適応的乱択方策の期待累積リグレットと値域 $[0,1]$ の関数クラスに対して、すべての $L>0$ と有限の $T$ について定数を明示した形で与える。''')

# Section 4 after Proposition 7
rep(r'''下界の証明では、\citet[ICML版命題~6]{malherbe2017}と同種の局所的なピークの構成を用い、値域制約と累積リグレットへの適用を本稿で明示する。
証明は付録~\ref{v3:proof-literature-lower}に示す。''',
    r'''下界の証明では、\citet[ICML版命題~6]{malherbe2017}と同種の局所的なピークの構成を用い、値域制約と累積リグレットへの適用を本稿で明示する。
固定した $L$ に対する $T$ の指数は、\citet[定理~2]{gokcesu2022minimax}が平均リグレットについて被覆半径の議論で示した下界と一致する。命題~\ref{v3:cor-minimax}は、この下界を乱択方策の期待値と値域制約を含む形で有限の $T$ について述べたものである。
証明は付録~\ref{v3:proof-literature-lower}に示す。''')

jp.write_text(src)
print('ok')
