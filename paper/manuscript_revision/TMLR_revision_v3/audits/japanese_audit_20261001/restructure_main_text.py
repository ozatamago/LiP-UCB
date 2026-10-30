# -*- coding: utf-8 -*-
"""Restructure the Japanese v3 main text along the diamond structure (2026-10-01).

Run from TMLR_revision_v3:  python3 audits/japanese_audit_20261001/restructure_main_text.py
Every marker must match exactly once; otherwise the script aborts without writing.
"""
import re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
JA = ROOT / 'japanese_reference' / 'main.tex'
src = JA.read_text(encoding='utf-8')

def once(s, marker, tag):
    n = s.count(marker)
    if n != 1: sys.exit(f'[{tag}] marker found {n} times: {marker[:60]!r}')
    return s.index(marker)

def replace_span(s, start, end, new, tag, keep_end=True):
    """Replace from start marker (inclusive) to end marker (exclusive if keep_end)."""
    i = once(s, start, tag + ':start'); j = once(s, end, tag + ':end')
    if j <= i: sys.exit(f'[{tag}] end before start')
    return s[:i] + new + (s[j:] if keep_end else s[j + len(end):])

def replace_once(s, old, new, tag):
    once(s, old, tag); return s.replace(old, new)

# ------------------------------------------------------------------ Abstract
new_abstract = r"""\begin{abstract}
Lipschitzバンディットは、連続行動空間上で未知の報酬関数を逐次的に最適化する問題である。
Lipschitz連続性の下では各観測値から未観測点の関数値に対する錐状の上界が得られ、Piyavskii--Shubert（PS）型手法はこれらの上界の下側包絡線を最大化する点を順に評価する。
既存のPS型の累積リグレット解析は、多次元問題を一次元経路へ帰着し、ノイズ下では同一点の反復観測を平均する。
本論文が取り組む課題は、PS型の包絡線最大化を保ったまま、元の $d$ 次元入力空間で累積リグレット $R_T$ を保証し、近傍の観測によって不確実性を低減することである。
本論文では、Lipschitz定数 $L$ の目的関数に対するノイズなしPS方策について、$d=1$ では $R_T\le2L$、$d\ge2$ では $R_T\le3\sqrt d\,LT^{(d-1)/d}$ を示し、一致する下界により、値域 $[0,1]$ のLipschitzクラスにおけるミニマックス累積リグレットが $\Theta_d(\min\{T,LT^{(d-1)/d}\})$ であることを確立する。
さらに、セル単位の時間一様な信頼区間をLipschitz錐として入力空間全体へ伝播し、単調に狭めるLipschitz伝播上側信頼限界（LiP-UCB）を導入し、条件付きsub-Gaussianパラメータ $\sigma$ のノイズの下で、少なくとも $1-\delta$ の確率で $R_T=O_{d,c,C_{\mathcal Z}}\!\left(LT^{(d-1)/d}+(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right)$ を示す。ここで $\Lambda_T=\log(\pi^2T^2S_M/(3\delta))$、$S_M$ は保持セルの総数、$c,C_{\mathcal Z}$ は被覆正則性定数である。
幾何項に対数因子は伴わず、$\delta=T^{-2}$ とした期待リグレットの $T$ と $\log T$ への依存性は\citet[定理~9]{pmlr-v130-singh21a}の下界と一致する。
七つの合成問題と五つの観測モデルを用いた数値実験では、LiP-UCBはZoomingとStoSOOにすべての条件で優ったが、格子上のUCBとHOOには一様には優らず、多重スケール包絡線は不適切な固定スケールを選んだときの損失を避けた。
これらの結果は、確率的continuum-armed banditで確立された統計と幾何の結合を、元の入力空間の幾何を保つPS型構造の中で与える。
\footnote{原稿の作成・推敲、コード開発、および数学的記述と実験報告の点検に、OpenAI CodexとAnthropic Claudeを補助的に用いた。科学的主張、結果、および最終的な内容に対する責任は著者が負う。}
\end{abstract}
"""
src = replace_span(src, '\\begin{abstract}\n', '\\end{abstract}\n', new_abstract, 'abstract', keep_end=False)

# ------------------------------------------------------------------ Table 1 caption
i = once(src, '\\long\\def\\RegretComparisonTable{%', 'tab1')
j = once(src, '\\label{tab:regret_comparison_combined}', 'tab1-label')
cap_start = src.index('\n\\caption{', i) + 1  # skip the commented-out English caption
old_caption = src[cap_start:j]
new_caption = r"""\caption{
各問題設定におけるリグレット上界と下界の比較。
$d$ は入力次元、$d'$ は引用した距離空間上の結果で用いられる内在次元パラメータ、$\alpha$ は\citet{gokcesu2024ps_aaai}のH\"older正則性指数（$0<\alpha\le1$）である。
各欄の前提（期待値保証と高確率保証の違い、ノイズなしの比較範囲 $0<L\le T^{1/d}$、\citet{gokcesu2024ps_aaai}の多次元ノイズあり率の導出）は付録~\ref{app:table_assumptions}に述べる。
}
"""
src = src[:cap_start] + new_caption + src[j:]

# ------------------------------------------------------------------ Introduction tail
new_intro_tail = r"""\noindent\textbf{要件.}
二つの部分問題を一つのPS型枠組みで解くには、次の二つを示す必要がある。
第一に、PS型包絡線最大化の累積リグレットが、元の $d$ 次元空間の幾何だけで上から抑えられ、その上界が下界と一致する率をもつことである。
第二に、ノイズ下で伝播した上側包絡線が高確率で有効であり、包絡線を狭めたことによる損失が、累積リグレットの中で幾何的な損失と分離して評価できることである。
前者が成り立てば、PS方策はノイズなしLipschitz最適化の累積リグレットのミニマックス率を達成する。後者が成り立てば、同一点の反復観測なしに、ノイズあり設定でも同じ幾何項を保った高確率上界が得られる。

\noindent\textbf{アプローチ.}
ノイズなし設定では、PSの選択則から、任意の二つの評価点の最適性ギャップの和を二点間の距離で抑える不等式を導き、各評価点の周りにギャップに比例する半径の領域を置く充填の議論と組み合わせる。値域 $[0,1]$ の関数クラスに対しては、局所的なピークを隠す構成で累積リグレットの下界を導き、上界と比較する。
ノイズあり設定では、セル単位の時間一様な信頼区間をLipschitz錐として伝播し、再帰的な区間縮小によって過去の観測後誤差を将来の選択へ結び付けることで、累積リグレットを幾何項と統計項に分ける。統計項は、セルの訪問回数についての信頼半径の総和と、解析上のスケール選択で評価する。
数値実験では、七つの合成問題と五つの観測モデルを用いて、LiP-UCBを格子上のUCB、Zooming、階層的分割に基づく手法、および反復平均に基づくPS型手法と比較し、構成要素の寄与と有限格子の影響を調べる。

"""
src = replace_span(src, '\\noindent\\textbf{アプローチと貢献.}', '\\section{関連研究}', new_intro_tail, 'intro-tail')

# ------------------------------------------------------------------ Section 3: notation, Algorithm 1, Figure 1, PS rule
src = replace_span(src, '\\noindent\\textbf{追加の記法.}', '\\subsection{Piyavskii--Shubertアルゴリズム}', '', 'notation-alg1-fig1')
src = replace_once(src, '\\subsection{Piyavskii--Shubertアルゴリズム}\n\\label{sec:ps_algorithm}\n\n', '\\noindent\\textbf{Piyavskii--Shubert則.}\n', 'ps-heading')
src = replace_once(src,
 "この多変量定式化は、古典的な1次元PS手法\n\\citep{piyavskii1972absolute_extremum,shubert1972sequential}\nを拡張したものであり、近年の多変量解析\n\\citep{bouttier2020ps}\nでも用いられている。\nアルゴリズム~\\ref{alg:ps_proxy_noiseless}にこの規則をまとめ、図~\\ref{fig:ps_1d}に1次元の例を示す。\n",
 "1次元の例と古典的な手法との関係は、付録~\\ref{app:noiseless_ps_method}に示す。\n", 'ps-tail')

# inline definitions replacing the removed notation paragraph
src = replace_once(src,
 "\\(z\\in\\mathcal Z_m\\)に対して\\(C_m(z)\\triangleq\\mathcal X\\cap B(z,r_m)\\)と定義し、各スケール\\(m\\)でセル族\\(\\{C_m(z):z\\in\\mathcal Z_m\\}\\)が\\(\\mathcal X\\)を被覆することを要求する。",
 "\\(z\\in\\mathcal Z_m\\)に対して\\(C_m(z)\\triangleq\\mathcal X\\cap B(z,r_m)\\)と定義し、各スケール\\(m\\)でセル族\\(\\{C_m(z):z\\in\\mathcal Z_m\\}\\)が\\(\\mathcal X\\)を被覆することを要求する。ここで、\\(B(z,r)\\triangleq\\{x\\in\\mathbb R^d:\\ \\|x-z\\|\\le r\\}\\)は中心\\(z\\)、半径\\(r\\)の閉球である。",
 'inline-ball')
src = replace_once(src,
 "$j=t+1$ として $i\\le t$ の中の最近傍を選べば、\n$\\Delta_{t+1}\\le2L d_t(x_{t+1})$ が従う。",
 "$j=t+1$ として $i\\le t$ の中の最近傍を選べば、ラウンド $t$ までのクエリ点への最近傍距離\n$d_t(x)\\triangleq\\min_{i\\in[t]}\\norm{x-x_i}$ について $\\Delta_{t+1}\\le2L d_t(x_{t+1})$ が従う。\n添字付きの記号 $d_t(\\cdot)$ は常にこの最近傍距離を表し、入力次元 $d$ とは関係しない。",
 'inline-dt')
src = replace_once(src,
 " N_r(T)\\le\\frac{(1+r)^d}{v_d(r/2)^d}.\n\\end{equation*}\n\\end{lemma}",
 " N_r(T)\\le\\frac{(1+r)^d}{v_d(r/2)^d}.\n\\end{equation*}\nここで、$v_d\\triangleq\\pi^{d/2}/\\Gamma(d/2+1)$ は $d$ 次元ユークリッド単位球の体積であり、$\\Gamma$ はガンマ関数である。\n\\end{lemma}",
 'inline-vd')
src = replace_once(src,
 "最後の不等式は\n$\\norm{v}^2=\\sum_k v_k^2\\le d\\max_k|v_k|^2$\nを平方根にしたものである。",
 "ここで $\\|v\\|_\\infty=\\max_{1\\le k\\le d}|v_k|$ は最大値ノルムであり、最後の不等式は\n$\\norm{v}^2=\\sum_k v_k^2\\le d\\max_k|v_k|^2$\nを平方根にしたものである。",
 'inline-maxnorm')
src = replace_once(src,
 "座標ごとの長さを掛けて\n\\begin{equation",
 "座標ごとの長さを掛けると、$d$ 次元Lebesgue体積 $\\Vol$ について\n\\begin{equation",
 'inline-vol')

# ------------------------------------------------------------------ Section 4: remark + lemmas -> proof sketch
new_sketch = r"""\noindent\textbf{証明の概略.}
核となるのは、PSの選択則から得られる二点間の評価である。任意の $1\le i<j\le T$ について、$x_j$ を選ぶ時点の包絡線は $f^\star\le\hat f_{j-1}(x_j)\le f(x_i)+L\norm{x_j-x_i}$ を満たすので $\Delta_i\le L\norm{x_j-x_i}$ であり、Lipschitz性から $\Delta_j\le\Delta_i+L\norm{x_j-x_i}$ である。よって
\begin{equation}
 \Delta_i+\Delta_j\le3L\norm{x_j-x_i}\qquad(i\ne j)
 \label{eq:ps-pair}
\end{equation}
が成り立つ（付録~\ref{app:proof_inst_regret_2L_d}の補題~\ref{lem:inst_regret_2L_d}）。
各評価点 $x_t$ の周りに一辺 $2\Delta_t/(3L\sqrt d)$ の開立方体を置くと、式\eqref{eq:ps-pair}からこれらは互いに交わらず、$[0,1]^d$ との共通部分の体積は $(\Delta_t/(3L\sqrt d))^d$ 以上なので、体積の和から式\eqref{eq:ps-moment-main}を得る（付録~\ref{app:proof_geom_sum_dt_layercake_short}の補題~\ref{v3:lem-gap-packing}）。$d\ge2$ の式\eqref{eq:ps-final}はH\"olderの不等式による。
$d=1$ では、評価点に最適点 $x^\star$ を解析上加えて座標順に並べ、隣接する対ごとに式\eqref{eq:ps-pair}を足し合わせることで定数 $2$ を得る。この議論は、任意の点列の最近傍距離和を定数で抑えるものではない。

"""
src = replace_span(src, '\\begin{remark}[証明の概略]', '\\begin{proposition}[ノイズなしLipschitz最適化のミニマックス率]', new_sketch, 'sketch')

# Appendix B: lemma statements restored next to their proofs
src = replace_once(src,
 "\\subsection{補題~\\ref{lem:inst_regret_2L_d}の証明}\\label{app:proof_inst_regret_2L_d}\n\\phantomsection\\label{v3:proof-ps-pair}\n\\begin{proof}\n",
 "\\subsection{二点間のギャップ評価}\\label{app:proof_inst_regret_2L_d}\n\\phantomsection\\label{v3:proof-ps-pair}\n\\begin{lemma}[二点間のギャップ評価と最近傍上界]\n\\label{lem:inst_regret_2L_d}\n定理~\\ref{thm:regret_bound_d_geometric}の条件で、任意の $1\\le i<j\\le T$ について\n\\begin{equation*}\n \\Delta_i\\le L\\norm{x_j-x_i},\\qquad\n \\Delta_j\\le2L\\norm{x_j-x_i},\\qquad\n \\Delta_i+\\Delta_j\\le3L\\norm{x_j-x_i}.\n\\end{equation*}\n\\end{lemma}\n\\begin{proof}\n",
 'appB-lemma5')
src = replace_once(src,
 "\\subsection{補題~\\ref{lem:packing_dt_r_far}の証明}\\label{app:proof_packing_dt_r_far}",
 "\\subsection{最近傍距離が大きいラウンドの充填上界}\\label{app:proof_packing_dt_r_far}", 'appB-sub2')
src = replace_once(src,
 "\\phantomsection\\label{v3:proof-gap-packing}\n\\begin{proof}[補題~\\ref{v3:lem-gap-packing}の証明]\n",
 "\\phantomsection\\label{v3:proof-gap-packing}\n\\begin{lemma}[異なる半径の領域の充填によるギャップ和評価]\n\\label{v3:lem-gap-packing}\n$x_1,\\ldots,x_n\\in[0,1]^d$ と非負の数 $a_1,\\ldots,a_n$ を考える。\n$K\\ge1$ と $L>0$ について\n\\begin{equation*}\n a_i\\le L\\sqrt d,\\qquad\n a_i+a_j\\le KL\\norm{x_i-x_j}\\quad(i\\ne j)\n\\end{equation*}\nが成立するとする。このとき\n\\begin{align}\n \\sum_{i=1}^{n}a_i^d&\\le(KL\\sqrt d)^d,\\label{eq:packing-moment}\\\\\n \\sum_{i=1}^{n}a_i&\\le KL\\sqrt d\\,n^{(d-1)/d}.\n \\label{eq:packing-sum}\n\\end{align}\n$n=0$ の場合、両方の和を $0$ とする。ノイズあり解析（付録~\\ref{app:noisy_proofs}）でもこの補題を再利用する。\n\\end{lemma}\n\\begin{proof}\n",
 'appB-lemma6')

# ------------------------------------------------------------------ Section 5: Figure 2 -> Appendix A
i = once(src, '\\begin{figure*}[t]\n    \\centering\n    \\includegraphics[width=\\textwidth]{figures/lip_ucb_mechanism_aligned_grid.pdf}', 'fig2')
j = src.index('\\end{figure*}\n', i) + len('\\end{figure*}\n')
fig2 = src[i:j]
src = src[:i] + src[j:]
src = replace_once(src,
 "図~\\ref{fig:lip_ucb_mechanism_four_frames}は、代表的な実行におけるこの空間的な自己修正を示す。",
 "付録~\\ref{app:lipucb_self_correction}の図~\\ref{fig:lip_ucb_mechanism_four_frames}は、代表的な実行におけるこの空間的な自己修正を示す。", 'fig2-ref')

# ------------------------------------------------------------------ Conclusion
new_conclusion = r"""\section{結論}
\label{sec:conclusion}

本論文では、Piyavskii--Shubert（PS）型の錐状包絡線最大化を維持したまま、元の $d$ 次元入力空間で累積リグレットを解析した。序論で挙げた二つの要件は、次の形で満たされた。
第一に、ノイズなしPS方策は、任意の初期点と同点処理について $d=1$ で $R_T\le2L$、$d\ge2$ で $R_T\le3\sqrt d\,LT^{(d-1)/d}$ を満たし、値域 $[0,1]$ の関数クラスではこれと一致する累積下界が成り立つ。したがってPS方策は、ノイズなしLipschitz最適化のミニマックス率 $\Theta_d(\min\{T,LT^{(d-1)/d}\})$ を達成する（定理~\ref{thm:regret_bound_d_geometric}、命題~\ref{v3:cor-minimax}）。$d=1$ の上界が $T$ に依存しないことは、連続領域上で厳密に最大化した実行でも確かめた。
第二に、LiP-UCBは条件付きsub-Gaussianノイズの下で高確率上界 $R_T=O_{d,c,C_{\mathcal Z}}\bigl(LT^{(d-1)/d}+(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\bigr)$ を満たし、対数因子は統計項にのみ現れる。固定した $d,L,\sigma>0$ と $\delta=T^{-2}$ では、期待累積リグレットの $T$ と $\log T$ への依存性が\citet[定理~9]{pmlr-v130-singh21a}の下界と一致する（定理~\ref{thm:regret_bound_local_threshold_maintext}、系~\ref{cor:fixed_positive_noise_rate}）。有限格子上で最大化する実行にも同じ次数の保証が成り立つ（系~\ref{cor:finite_grid_maximization}）。
数値実験は、これらの保証の有限ホライズンでの挙動を補足する。$\sigma$ を全手法に与えた主比較では、LiP-UCBはZoomingとStoSOOに全35条件で優ったが、格子上のUCBとHOOには一様には優らず、反復平均に基づくPS型手法には10条件中9条件で優った。Lipschitz伝播の効果は低ノイズに限られ、多重スケール包絡線は調整で選んだ固定スケールを上回らなかったが、性能の悪い固定スケールに固定したときの損失を避けた。

これらの結果は、序論で述べた課題、すなわちPS型の包絡線最大化を保ったまま元の入力空間で累積リグレットを保証し、近傍の観測で不確実性を減らすことに、次の形で貢献する。ノイズなし解析は、一次元経路への帰着なしに、PSの選択則に整合するギャップの充填から累積リグレットのミニマックス率を与えた。ノイズあり解析は、同一点の反復観測を要求せずに、伝播した信頼区間の観測後誤差を再帰的な区間縮小によって累積リグレットへ結び付けた。残る課題は、近似包絡線最大化を含む計算効率の改善、$L$ と $\sigma$ の適応的推定、および高次元問題への拡張である。

より広くは、本研究は、Lipschitzバンディットにおいて被覆・充填の幾何が果たす役割を、実行後の探索系列を評価する複雑度尺度から、セル単位の統計量を大域的なLipschitz錐状包絡線へ変換して次の問い合わせ点を決める設計原理へと広げる。この接続は、PS型Lipschitz大域最適化と確率的連続腕バンディットを、元の入力空間の幾何を保ったまま同じ解析で扱う基点となる。

"""
src = replace_span(src, '\\section{結論}\n', '\\subsection*{謝辞}', new_conclusion, 'conclusion')

# ------------------------------------------------------------------ Appendix A
appA_head = r"""\section{既存手法の詳細}
\label{app:existing_methods}

\subsection{表~\ref{tab:regret_comparison_combined}の比較の前提}
\label{app:table_assumptions}

表~\ref{tab:regret_comparison_combined}は、関連研究と本研究のリグレット上界・下界を問題設定ごとに並べる。各欄を読む際の前提は次のとおりである。

\citet{gokcesu2024ps_aaai}の上界では、$\alpha$ はH\"older正則性指数を表し、$0<\alpha\le1$ である。
同論文に帰属させた $d>1$ のノイズあり率は、同論文の定理6におけるノイズなし指数 $\alpha/d$ に定理7を適用して得られるものであり、独立した多次元ノイズあり定理として明記されたものではない。
同論文のノイズあり上界は、i.i.d.\ Gaussianノイズ下での反復平均を仮定した期待リグレット上界であり、その証明に関する本稿の指摘は付録~\ref{app:comparison_repeated_sampling_ps}に述べる。

$d'$ 列の距離バンディット上界\citep{bubeck2011xarmed,kleinberg2019metric}と、\citet{pmlr-v130-singh21a}の下界は、期待リグレットに関するものである。
本研究のノイズあり上界は少なくとも $1-\delta$ の確率で成立し、$\delta=T^{-2}$ とした期待リグレット版（系~\ref{cor:fixed_positive_noise_rate}）も同じ次数をもつ。
本研究のノイズありの欄には、正のノイズを固定した場合における $T$ への主要な依存性を示した。一般の高確率上界には、これに加えて幾何項 $O_d(LT^{(d-1)/d})$ が含まれる。

ノイズなしの本研究の上下界は $0<L\le T^{1/d}$ の範囲で比較する。
下界は、\citet[ICML版命題~6]{malherbe2017}の証明と同種の局所的なピークの構成を値域 $[0,1]$ に合わせ、累積リグレットについて導いた命題~\ref{v3:cor-minimax}である。
固定した $L$ に対して、この条件は十分大きい $T$ で成立する。
ノイズあり下界は\citet[定理~9]{pmlr-v130-singh21a}に基づき、固定した正のノイズ水準での漸近的な形を示す。

\subsection{ノイズなしPiyavskii--Shubert法}
\label{app:noiseless_ps_method}

節~\ref{sec:preliminaries}の式\eqref{eq:ps_proxy_noiseless}--\eqref{eq:ps_proxy_argmax_noiseless}の多変量定式化は、古典的な1次元PS手法\citep{piyavskii1972absolute_extremum,shubert1972sequential}を拡張したものであり、近年の多変量解析\citep{bouttier2020ps}でも用いられている。
各ラウンドで、PS則は既評価の $t$ 点から上側包絡線 $\hat f_t$ を構成し、その最大点を次に評価して、データ集合 $\mathcal D_t$ に加える。
図~\ref{fig:ps_1d}に1次元の例を示す。

\begin{figure}[!htb]
    \centering
    \includegraphics[
        width=0.4\linewidth
    ]{figures/PS_figure_python_corrected.pdf}
    \caption{
    ノイズなしの1次元設定におけるPiyavskii--Shubert（PS）アルゴリズムの4回の評価と次のクエリ。
    青線は真の目的関数\(f\)、黒線は4点\(\{(x_i,f_i)\}_{i=1}^4\)から構成したLipschitz上側包絡線\(\hat f_4(x)=\min_{1\le i\le4}\{f_i+L|x-x_i|\}\)を表す。
    黒丸は既評価値\(f_i=f(x_i)\)、灰色の点線はそれ以前の上側包絡線、白丸は各包絡線の最大点を表す。
    最終の白丸は次のクエリ\(x_5\in\operatorname*{arg\,max}_{x\in\mathcal X}\hat f_4(x)\)であり、横軸の\(0\)と\(1\)は探索領域\(\mathcal X=[0,1]\)の端点である。
    }
    \label{fig:ps_1d}
\end{figure}

\subsection{ノイズ下における反復平均Piyavskii--Shubert法}
\label{app:comparison_repeated_sampling_ps}

\subsubsection{比較の範囲}
\label{app:repeated_sampling_scope}
"""
src = replace_span(src, '\\section{ノイズ下における反復平均Piyavskii--Shubert法との比較}', '\n\\citet[定理~7]{gokcesu2024ps_aaai}は、各候補点を反復観測し', appA_head, 'appA-head')
for sub in ['期待値保証と高確率保証', '経験平均の直接代入による不可逆性', '不可逆な候補棄却の可視化', '理論的な解釈と主張の限界']:
    src = replace_once(src, '\\subsection{' + sub + '}', '\\subsubsection{' + sub + '}', 'appA-sub-' + sub)

# Figure 2 and its contrast paragraph, placed before the interpretation subsubsection
fig2 = fig2.replace('\\begin{figure*}[t]', '\\begin{figure*}[p]')
contrast = r"""\subsubsection{LiP-UCBによる自己修正との対比}
\label{app:lipucb_self_correction}

反復平均法では、過大評価された経験平均は同じ点を再観測しない限り修正されない。
LiP-UCBでは、過大評価された観測点の近傍で後から得た観測がLipschitz錐として伝播し、その点の上界を再観測なしに引き下げる。
図~\ref{fig:lip_ucb_mechanism_four_frames}は、Gaussianノイズ下の2ピーク関数に対する一つの実行で、この自己修正を示す。

""" + fig2 + "\n"
src = replace_once(src, '\\subsubsection{理論的な解釈と主張の限界}', contrast + '\\subsubsection{理論的な解釈と主張の限界}', 'appA-contrast')

# ------------------------------------------------------------------ equation numbering (same rule as apply_edits.py)
def referenced_labels(s):
    refs = set()
    for m in re.finditer(r'\\(?:eqref|ref|cref|Cref|autoref|pageref|nameref)\{([^}]*)\}', s):
        refs.update(x.strip() for x in m.group(1).split(','))
    for m in re.finditer(r'\\hyperref\[([^\]]*)\]', s): refs.add(m.group(1).strip())
    return refs
def split_rows(body):
    out = []; depth = 0; i = 0; cur = ''
    while i < len(body):
        if body[i] == '\\' and i + 1 < len(body) and body[i+1] in '{}': cur += body[i:i+2]; i += 2; continue
        if body.startswith('\\\\', i) and depth == 0: out.append(cur); cur = ''; i += 2; continue
        if body.startswith('\\begin{', i): depth += 1
        elif body.startswith('\\end{', i): depth -= 1
        elif body[i] == '{': depth += 1
        elif body[i] == '}': depth -= 1
        cur += body[i]; i += 1
    out.append(cur); return out
def fix_numbering(s):
    refs = referenced_labels(s)
    pat = re.compile(r'\\begin\{(equation|align|gather|multline)\}(.*?)\\end\{\1\}', re.S)
    stats = {'starred': 0, 'notag_label': 0, 'notag_row': 0}
    def repl(m):
        env, body = m.group(1), m.group(2)
        labels = re.findall(r'\\label\{([^}]*)\}', body)
        if not any(l in refs for l in labels):
            stats['starred'] += 1
            body2 = re.sub(r'[ \t]*\\label\{[^}]*\}[ \t]*\n', '', body); body2 = re.sub(r'\\label\{[^}]*\}', '', body2)
            return '\\begin{' + env + '*}' + body2 + '\\end{' + env + '*}'
        rows = []
        for r in split_rows(body):
            ls = re.findall(r'\\label\{([^}]*)\}', r)
            if ls and not any(l in refs for l in ls):
                for l in ls: r = r.replace('\\label{' + l + '}', '\\notag'); stats['notag_label'] += 1
            elif not ls and r.strip() and '\\notag' not in r and '\\nonumber' not in r:
                st = r.rstrip(); r = st + '\\notag' + r[len(st):]; stats['notag_row'] += 1
            rows.append(r)
        return '\\begin{' + env + '}' + '\\\\'.join(rows) + '\\end{' + env + '}'
    return pat.sub(repl, s), stats
src, st = fix_numbering(src)
print('numbering:', st)

# sanity: no dangling references to removed items
for bad in ['alg:ps_proxy_noiseless', 'v3:remark-ps', 'sec:ps_algorithm']:
    if re.search(r'\\(?:ref|eqref)\{' + re.escape(bad) + r'\}', src): sys.exit(f'dangling reference to {bad}')
JA.write_text(src, encoding='utf-8')
print('done; lines', src.count('\n'))
