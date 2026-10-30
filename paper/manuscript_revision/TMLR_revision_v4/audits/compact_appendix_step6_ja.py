"""v4 step 6: compact the Japanese appendices (approved items only).

Kept on purpose (not approved): B.4 derivation via Malherbe--Vayatis,
B.4 one-dimensional first-round bound, C.9 tensor-grid paragraph.
Every edit must match exactly once. Run once, after step 5.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
P = ROOT / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def cut(start, end, new="", keep_end=True):
    """Replace from `start` (inclusive) up to `end` (exclusive if keep_end)."""
    global t
    assert t.count(start) == 1, ("start", start[:60], t.count(start))
    i = t.index(start)
    j = t.index(end, i + len(start))
    if not keep_end:
        j += len(end)
    t = t[:i] + new + t[j:]


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


# ---------------------------------------------------------------- A.1
A1 = r"""\subsection{表~\ref{tab:regret_comparison_combined}の比較の前提}
\label{app:table_assumptions}

表~\ref{tab:regret_comparison_combined}の各欄を読む際の前提を述べる。

\citet{gokcesu2024ps_aaai}の上界では、$\alpha$ はH\"older正則性指数を表し、$0<\alpha\le1$ である。
同論文に帰属させた $d>1$ のノイズあり率は、同論文の定理6におけるノイズなし指数 $\alpha/d$ に定理7を適用して得られるものであり、独立した多次元ノイズあり定理として明記されたものではない。
同論文のノイズあり上界は、i.i.d.\ Gaussianノイズ下での反復平均を仮定した期待リグレット上界であり、その証明に関する本稿の指摘は付録~\ref{app:comparison_repeated_sampling_ps}に述べる。

$d'$ 列の距離バンディット上界\citep{bubeck2011xarmed,kleinberg2019metric}とノイズあり下界は、いずれも期待リグレットに関するものである。
本研究のノイズありの欄には、$\delta=T^{-2}$ とした期待リグレット版（系~\ref{cor:fixed_positive_noise_rate}）の統計項を示した。一般の高確率上界では $\log T$ の位置に $\Lambda_T$ が入り、これに加えて幾何項 $O_d(LT^{(d-1)/d})$ が含まれる。

ノイズなしの本研究の上下界は、命題~\ref{v3:cor-minimax}の範囲 $0<L\le T^{1/d}/\sqrt d$ で比較する。
\citet{gokcesu2022minimax}に帰属させた $d>1$ のノイズなし上界と下界は、同論文が平均リグレット $r_T=R_T/T$ について示した $O(L\sqrt d\,T^{-1/d})$ と $\Omega(L\sqrt d\,T^{-1/d})$ をそれぞれ $T$ 倍した累積形である。
上界は、PS型の包絡線を構成せず所定の規則でクエリ点を生成する非適応的な手法に対するものである。
下界は、実数値のLipschitz関数について被覆半径の議論で固定した $L$ に対する漸近的なオーダーを与えるものであり、乱択方策の期待値、値域制約による $\min\{T,\cdot\}$ の飽和、および定数は扱われない。

\citet[定理~9]{pmlr-v130-singh21a}は、分散代理 $\eta^2$ のsub-Gaussianノイズの下で、期待累積リグレットの次数 $T^{(d+1)/(d+2)}(\eta^2\log(T/\eta^2))^{1/(d+2)}$ を与える。同定理はLipschitz半ノルムの半径を固定した級に対するものであり、$L$ への依存性は明示しないので、表でも $L$ を書かない。同定理の証明に関する本稿の検討は付録~\ref{app:singh_lower_bound_proof}に述べる。

"""
cut("\\subsection{表~\\ref{tab:regret_comparison_combined}の比較の前提}",
    "\\subsection{ノイズなしPiyavskii--Shubert法}", A1)

# ---------------------------------------------------------------- A.2 and its pointer
cut("\\subsection{ノイズなしPiyavskii--Shubert法}", "\\subsection{ノイズ下における反復平均Piyavskii--Shubert法}")
sub("\n1次元の例と古典的な手法との関係は、付録~\\ref{app:noiseless_ps_method}に示す。", "")

# ---------------------------------------------------------------- A.3
A3 = r"""\subsection{ノイズ下における反復平均Piyavskii--Shubert法}
\label{app:comparison_repeated_sampling_ps}

\citet[定理~7]{gokcesu2024ps_aaai}は、各候補点を $K$ 回観測し、その経験平均をノイズなし関数値としてPiyavskii--Shubert法に渡す構成について、期待累積リグレット上界を与えている。
以下では、原手法の符号を反転し、本研究の最大化問題に合わせて記述する。

\paragraph{証明に必要な追加議論}
同論文の解析は、各経験平均に残るノイズの値域を制御し、その影響をノイズなしリグレットに加える。
しかし、ノイズなしリグレット上界は真の関数値から生成されたクエリ列に対する結果であり、ノイズありの手続きでは、候補点、候補スコアおよび棄却判定が経験平均に依存する。
したがって、残留ノイズの値域を制御するだけでは、ノイズありのクエリ列がノイズなしのクエリ列に対して安定であることは示されない。
同定理の証明には、この安定性を示す追加議論か、この安定性を必要としないリグレット解析が必要である。
本研究は同定理が偽であるとは主張せず、反証に必要な期待リグレット下界（早期終了の確率、出力された点のギャップ、終了後のラウンドの数え方を定量化したもの）も主張しない。

\paragraph{保証の比較}
ノイズなしリグレットが $\widetilde O(T^{1-\alpha})$（$0\le\alpha\le1$）であり、観測ノイズが未知の平均と分散をもつi.i.d.\ Gaussianであるとき、同定理は $K=\lceil T^{2\alpha/(1+2\alpha)}\rceil$ に対して $\mathbb E[R_T]\le\widetilde O(T^{(1+\alpha)/(1+2\alpha)})$ を与える。
1次元Lipschitz問題では $\alpha=1$ なので $K=\lceil T^{2/3}\rceil$、$\mathbb E[R_T]=\widetilde O(T^{2/3})$ であり、系~\ref{cor:fixed_positive_noise_rate}が $\delta=T^{-2}$ で与えるLiP-UCBの期待累積リグレットと同じホライズン指数をもつ。
したがって、本研究は同論文より良いホライズン指数を主張しない。
違いは保証の形式にある。同論文はi.i.d.\ Gaussianノイズの下で期待リグレットを抑え、本研究は条件付きsub-Gaussianノイズの下で、包絡線の被覆性とリグレット上界を少なくとも $1-\delta$ の確率で保証する。
仮定の異なる設定まで含めた優越性は主張しない。

\paragraph{経験平均の直接代入による不可逆性}
評価点 $x_i$ における $K$ 個の観測の経験平均を $\widehat\mu_i$ とし、診断のため、すべての経験平均から大域包絡線 $U_{\mathrm{all}}(x)\coloneqq\min_i\{\widehat\mu_i+L|x-x_i|\}$ を定める。
真値 $f(x_i)$ を用いればこの包絡線は $U_{\mathrm{all}}\ge f$ を満たすが、ある $\widehat\mu_i$ が過小評価されると、その錐が $U_{\mathrm{all}}$ を $f$ より下へ押し下げ得る。
\citet{gokcesu2024ps_aaai}のAlgorithm~1は、この大域包絡線を保持せず、隣接する評価点 $x_l<x_r$ から区間局所の候補とスコア
\[
x_c
=
\frac12\left(
x_l+x_r+\frac{\widehat\mu_r-\widehat\mu_l}{L}
\right),
\qquad
s_c
=
\frac12\left(
\widehat\mu_l+\widehat\mu_r+L(x_r-x_l)
\right)
\]
を作る。
Lipschitz整合的な関数値ではこの候補は大域包絡線の対応する山と一致するが、経験平均は $|\widehat\mu_i-\widehat\mu_j|\le L|x_i-x_j|$ を満たすとは限らないので、保存された候補は後で再構成した $U_{\mathrm{all}}$ の上にあるとは限らない。
Algorithm~1の更新規則の下では、次の連鎖が起こり得る。
\begin{enumerate}
    \item 経験平均の誤差により、評価値のLipschitz整合性が失われる。
    \item 診断用の大域包絡線\(U_{\mathrm{all}}\)が\(f\)を覆わなくなり得る。
    \item 新しい評価が分割した区間だけに新しい候補（高々2個）が作られ、評価されなかった候補は変更されない。
    \item スコアが、過大評価された最良経験平均を改善できない候補は、候補集合へ追加されない。
    \item 候補集合が空になると、Algorithm~1は棄却済み区間の候補を再構築せずに終了する。
\end{enumerate}
定理~7の $K$ の較正を用いても、有限標本の実現ではこの連鎖によって候補集合が空になり得る。
一方、LiP-UCBは経験平均ではなく信頼上界 $\hat\mu_t(z,m)+\gamma_t(z,m)+Lr_m+L\|x-z\|$ を伝播し、良事象 $\mathcal E_T$ 上ではその逐次的な最小値も $f$ を覆う。
また、近傍セルの観測も包絡線に入るため、同一点を再観測せずに孤立した過大評価を修正できる。

"""
cut("\\subsection{ノイズ下における反復平均Piyavskii--Shubert法}",
    "\\subsection{ノイズあり下界の既存の証明について}", A3)

# ---------------------------------------------------------------- A.4
cut("表~\\ref{tab:regret_comparison_combined}のノイズあり下界のうち、\\citet{pmlr-v130-singh21a}の欄は同論文の定理~9に基づく。",
    "\\paragraph{KLダイバージェンスの向き。}",
    "本節は、節~\\ref{sec:discussion}で述べた指摘の詳細である。\n"
    "\\citet[定理~9]{pmlr-v130-singh21a}の証明で用いられるFano型の補題について、KLダイバージェンス $\\kl(P\\|Q)=\\int\\log(dP/dQ)\\,dP$ の向きを検討する。\n"
    "本稿は同証明を修復しない。\n\n")
cut("\\paragraph{まとめ。}", "\\section{ノイズなし解析の証明}")

# ---------------------------------------------------------------- B.1
sub("\\begin{lemma}[二点間のギャップ評価と最近傍上界]", "\\begin{lemma}[二点間のギャップ評価]")
B1_PROOF = r"""\begin{proof}
$1\le i<j\le T$ を固定する。$x_j$ の選択直前の包絡線は $i$ 回目の評価を含むので、式\eqref{eq:ps_proxy_noiseless}の楽観性と選択則から
\begin{equation*}
 f^\star\le\hat f_{j-1}(x^\star)\le\hat f_{j-1}(x_j)\le f(x_i)+L\norm{x_j-x_i}
\end{equation*}
であり、$\Delta_i\le L\norm{x_j-x_i}$ を得る。
Lipschitz性から $\Delta_j\le\Delta_i+|f(x_i)-f(x_j)|\le\Delta_i+L\norm{x_j-x_i}\le2L\norm{x_j-x_i}$ であり、
さらに $\Delta_i+\Delta_j\le2\Delta_i+L\norm{x_j-x_i}\le3L\norm{x_j-x_i}$ である。
最後の不等式は二点について対称であるから、時刻の大小を問わず使える。
\end{proof}
"""
cut("\\begin{proof}\n任意の $1\\le i<j\\le T$ を固定する。$x_j$ の選択直前には", "\\noindent\\textbf{重複点。}", B1_PROOF + "\n")

# ---------------------------------------------------------------- B.2 and the auxiliary proposition
cut("\\subsection{最近傍距離が大きいラウンドの充填上界}", "\\subsection{ギャップの乗和と累積リグレットの評価}")
cut("\\begin{proposition}[任意の点列の最近傍距離和]", "\\subsection{既存下界からの導出と乱択を含む直接構成}")

# Theorem 3 proof: trivial remark and a sentence that repeats Section 2.
sub("この議論は $T=1$ にも適用できる。\nより直接には $R_1\\le L$ である。\n全ての不等式は一つの固定関数と一つの実現した評価点列に対して成立する。\n", "")

# ---------------------------------------------------------------- B.4
cut("\\noindent\\textbf{使用しない総和。}", "\\section{ノイズあり解析の証明}")

# ---------------------------------------------------------------- C.1
C1 = r"""\subsection{証明の見取り図}
\label{app:noisy_roadmap}
証明は節~\ref{sec:noisy_regret_analysis}の証明の概略に沿う。
良事象 $\mathcal E_T$ の確率を補題~\ref{lem:clean_event_probability}で評価し、その事象上での包絡線の性質（補題~\ref{lem:validity_interval_tightening}）と選択則から
\begin{equation*}
 R_T\le b_dLT^{(d-1)/d}+2\sum_{t=1}^{T}\omega_t
\end{equation*}
を得る（補題~\ref{v3:lem-post-reduction}、\ref{v3:lem-post-one}。$b_d$ と $\omega_t$ は付録~\ref{app:noisy_setup}で定義する）。
観測後誤差の和を任意の保持スケールでセル半径と信頼半径の和として抑え（補題~\ref{v3:lem-post-cell}、\ref{v3:lem-radius-sum}、命題~\ref{v3:prop-single-scale}）、セル数の充填上界（補題~\ref{lem:cube_packing_bound}）を代入して、スケールを解析上選ぶ。

"""
cut("\\subsection{証明の見取り図}", "\\subsection{設定と記法}", C1)

# ---------------------------------------------------------------- C.3: sigma = 0
cut("\\step{ノイズ上限が0の場合。}", "\\step{ラウンド時刻への変換と和集合上界。}",
    "\\step{ノイズ上限が0の場合。}\n"
    "$\\sigma=0$ なら、仮定~\\ref{ass:conditional_subgaussian_noise}と条件付きJensenの不等式から $\\eta_t=0$ がほとんど確実に成り立つので、式\\eqref{eq:visit-tail}の失敗確率は0である。\n\n")

# ---------------------------------------------------------------- C.4: one-dimensional coefficient
C4_PROOF = r"""\begin{proof}
式\eqref{eq:post-past-gap}と $\Delta_j\le\Delta_i+L|x_j-x_i|$ より、$i<j$ について
\begin{equation}
 \Delta_i+\Delta_j\le2\omega_i+3L|x_i-x_j|.
 \label{eq:post-pair-one}
\end{equation}
定理~\ref{thm:regret_bound_d_geometric}の証明と同じく、実評価点と解析用の最適点 $x^\star$ を座標順に並べ、隣接する対ごとに足す。
隣接する二つの実評価点には式\eqref{eq:post-pair-one}を使い、一方が最適点なら誤差項は不要である。
各実評価点は高々二つの隣接対に含まれ、先に評価された側である場合だけ $2\omega_t$ を数えるので、誤差項の総和は高々 $4\sum_t\omega_t$ である。
したがって、同証明の $2R_T\le4L$ は $2R_T\le4L+4\sum_t\omega_t$ に変わり、両辺を2で割れば主張を得る。
\end{proof}
"""
i = t.index("\\begin{lemma}[一次元における係数の改善]")
j = t.index("\\begin{proof}", i)
k = t.index("\\end{proof}\n", j) + len("\\end{proof}\n")
t = t[:j] + C4_PROOF + t[k:]

# ---------------------------------------------------------------- C.8: sentence repeated after Corollary 11
sub("この導出は一つの近似最大化の実行全体に対するものである。\n厳密最大化の別実行の損失に $T\\zeta$ を加える議論ではない。\n", "")

# ---------------------------------------------------------------- C.9: incremental update
cut("\\begin{remark}[包絡線の増分更新]", "\\noindent\\textbf{期待値上界への適用。}")

assert "\\begin{proposition}[任意の点列の最近傍距離和]" not in t
P.write_text(t, encoding="utf-8")
print("ok")
