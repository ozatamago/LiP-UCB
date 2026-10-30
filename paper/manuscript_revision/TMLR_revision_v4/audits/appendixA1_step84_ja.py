"""v4 step 84 (Japanese): Appendix A.1 ordered by the rows of Table 1 (upper/noiseless, upper/noisy, lower/noiseless,
lower/noisy); the lead sentence removed; alpha explained by reference to the caption; Lambda_T without the long
description; Gokcesu & Gokcesu (2022) upper and lower bounds in their rows. The Malherbe-Vayatis and Singh paragraphs
are kept.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
start = "\\label{app:table_assumptions}\n"
end = "\\subsection{反復平均Piyavskii--Shubertアルゴリズムとの保証の比較}\n"
i = t.index(start) + len(start)
j = t.index(end, i)
old = t[i:j]
m_start = old.index("累積リグレットは $R_T\\ge T\\min_{t\\le T}\\Delta_t$ を満たすので")
s_start = old.index("\\citet[定理~9]{pmlr-v130-singh21a}は、分散代理")
malherbe = old[m_start:s_start].rstrip("\n") + "\n"
singh = old[s_start:].rstrip("\n") + "\n"
new = r"""
上界のノイズなしの行では、\citet{gokcesu2024ps_aaai}の $d>1$ の上界は、同論文の定理~6のノイズなし指数 $\alpha/d$ によるものである。ここで $\alpha$ は、表~\ref{tab:regret_comparison_combined}のキャプションで述べたとおり、同論文のH\"older正則性指数（$0<\alpha\le1$）である。
\citet{gokcesu2022minimax}に帰属させた $d>1$ の上界は、同論文が平均リグレット $r_T=R_T/T$ について示した $O(L\sqrt d\,T^{-1/d})$ を $T$ 倍した累積形である。
この上界は、固定の幾何的規則で候補点を生成し、観測値に依存するスコアで次の評価点を選ぶ適応的な手法に対するものであり、PS包絡線の厳密最大化は行わない。

上界のノイズありの行では、\citet{gokcesu2024ps_aaai}に帰属させた $d>1$ の率は、同論文の定理~6のノイズなし指数 $\alpha/d$ に定理~7を適用して得られるものであり、独立した多次元ノイズあり定理として明記されたものではない。
同論文のノイズあり上界は、i.i.d.\ Gaussianノイズ下での反復平均を仮定した期待リグレット上界であり、本研究の保証との比較は付録~\ref{app:comparison_repeated_sampling_ps}に述べる。
本研究の欄には、$\delta=T^{-2}$ とした期待リグレット版（系~\ref{cor:fixed_positive_noise_rate}）の統計項を示した。一般の高確率上界では $\log T$ の位置に $\Lambda_T$ が入り、これに加えて幾何項 $LT^{(d-1)/d}$ の定数倍が含まれる。
$d'$ 列の距離バンディットの結果\citep{bubeck2011xarmed,kleinberg2019metric}は、上界も下界も期待リグレットに関するものである。

下界のノイズなしの行では、本研究の上下界を命題~\ref{v3:cor-minimax}の範囲 $0<L\le T^{1/d}/\sqrt d$ で比較する。
\citet{gokcesu2022minimax}に帰属させた $d>1$ の下界は、同論文が平均リグレットについて示した $\Omega(L\sqrt d\,T^{-1/d})$ を $T$ 倍した累積形である。この下界は、実数値のLipschitz関数について被覆半径の議論で固定した $L$ に対する漸近的なオーダーを与えるものであり、乱択方策の期待値、値域制約による $\min\{T,\cdot\}$ の飽和、および定数は扱われない。

""" + malherbe + "\n下界のノイズありの行では、" + singh + "\n"
t = t[:i] + new + t[j:]
# eq (7) loses its last citation (the old Lambda_T sentence); the good event in C.1 now cites it.
old_ev = "良事象を、時間一様なセル信頼事象\n"
assert t.count(old_ev) == 1
t = t.replace(old_ev, "良事象を、式\\eqref{eq:cell-statistics}の標本平均と信頼半径についての時間一様なセル信頼事象\n")
P.write_text(t, encoding="utf-8")
print("ok")
