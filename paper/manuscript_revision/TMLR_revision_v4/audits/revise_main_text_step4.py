"""v4 step 4: weaken the optimality claims of the main text.

- Title and abstract.
- Noisy claims: upper bound matches the lower bound of the new Gaussian-noise
  proposition up to (log T)^{1/(d+2)}; Singh (2021, Thm 9) is listed in Table 1
  but not used for the comparison.
- The proposition moves to the end of Section 5; Appendix C.10 keeps its proof.
- New Discussion section after the Conclusion.
Every replacement must match exactly once. Run once, after insert_step3.py.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
SINGH = r"\citeauthor{pmlr-v130-singh21a}~(\citeyear{pmlr-v130-singh21a})"


def sub1(text, old, new, tag):
    n = text.count(old)
    assert n == 1, (tag, n, old[:70])
    return text.replace(old, new)


def between(text, start, end, new, tag, keep_start=True):
    """Replace the text strictly between `start` and `end` (both unique)."""
    i = text.index(start)
    assert text.count(start) == 1, (tag, "start")
    j = text.index(end, i + len(start))
    s = i + len(start) if keep_start else i
    return text[:s] + new + text[j:]


# --------------------------------------------------------------------------
# Japanese
# --------------------------------------------------------------------------
JA_ABSTRACT = r"""Piyavskii--Shubert（PS）法は、Lipschitz定数 $L$ の関数を最適化する古典的な手法であるが、Lipschitzバンディットにおいて達成する累積リグレットのオーダーは十分に明らかにされていない。
本研究では、PS法とそのノイズあり観測への拡張について、入力次元 $d$ の元の空間で累積リグレットを解析する。
ノイズなしでは、任意の $d$ について、PS法の累積リグレットの上界が下界と同じオーダーで一致することを示す。特に一次元では、累積リグレットがホライズン $T$ によらず $2L$ 以下となる。
ノイズありでは、近傍の観測から推定した信頼区間をLipschitz連続性によって空間へ伝播させるLipschitz伝播上側信頼限界（LiP-UCB）を提案する。LiP-UCBは同一点を反復観測することなく高確率の累積リグレット上界を満たし、その期待累積リグレットは、Gaussianノイズの下で本稿が示す下界のオーダーと対数因子を除いて一致する。
"""

JA_MAIN_PROP = r"""
\paragraph{期待累積リグレットの下界}
系~\ref{cor:fixed_positive_noise_rate}の期待値上界と比較するため、Gaussianノイズの下での期待累積リグレットの下界を示す。
観測を $Y_t=f(x_t)+\eta_t$ とし、$\eta_1,\ldots,\eta_T$ は独立に $N(0,\sigma^2)$ に従い、方策の内部乱数とも独立であるとする。
このノイズは仮定~\ref{ass:conditional_subgaussian_noise}を満たすので、以下の下界は同仮定の下でのミニマックス値の下界でもある。
方策 $\mathcal A$ は適応的な乱択方策でよく、$d,L,\sigma,T$ を知ってよい。
ミニマックス値を
\begin{equation*}
 V_T^{\mathrm G}(L,\sigma)=\inf_{\mathcal A}\sup_{f\in\F}\E_f[R_T(\mathcal A,f)]
\end{equation*}
とする。ここで $\F$ は節~\ref{sec:problem_setting}の値域 $[0,1]$ のLipschitzクラス、$\E_f$ は関数 $f$ の下での観測ノイズと内部乱数についての期待値である。

\begin{proposition}[Gaussianノイズ下の累積リグレット下界]
\label{prop:gaussian_lower_bound}
$d\ge1$、$L>0$、$\sigma>0$、整数 $T\ge1$ とする。このとき
\begin{equation}
 V_T^{\mathrm G}(L,\sigma)\ge\frac1{16}\min\Bigl\{T,\;LT,\;L^{d/(d+2)}\sigma^{2/(d+2)}T^{(d+1)/(d+2)}\Bigr\}
 \label{eq:gaussian-lower}
\end{equation}
が成り立つ。特に $T\ge\sigma^2\max\{L^{-2},L^d\}$ ならば
\begin{equation}
 V_T^{\mathrm G}(L,\sigma)\ge\frac1{16}L^{d/(d+2)}\sigma^{2/(d+2)}T^{(d+1)/(d+2)}.
 \label{eq:gaussian-lower-large-T}
\end{equation}
\end{proposition}
証明は付録~\ref{app:gaussian_lower_bound}に示す。
山の位置だけが異なる候補関数を作り、零関数の下での訪問回数を、KLダイバージェンスの連鎖律とPinskerの不等式によって各候補の下での訪問回数と比較する。
$T$ の指数は、表~\ref{tab:regret_comparison_combined}の $d'$ 列にある距離バンディットの下界\citep{bubeck2011xarmed,kleinberg2019metric}で $d'=d$ とした形と同じであり、命題~\ref{prop:gaussian_lower_bound}は、値域 $[0,1]$ のLipschitzクラスについて $L$ と $\sigma$ への依存性を明示してこれを述べる。
系~\ref{cor:fixed_positive_noise_rate}の期待値上界\eqref{eq:expected-bound}と比べると、$L,\sigma,T$ の指数は一致し、差は因子 $(\log T)^{1/(d+2)}$ と定数に限られる。
したがって、LiP-UCBの期待累積リグレットは、命題~\ref{prop:gaussian_lower_bound}の下界のオーダーと対数因子を除いて一致する。
対数因子を含む下界は\citet[定理~9]{pmlr-v130-singh21a}が与えているが、その証明には節~\ref{sec:discussion}で述べる疑問があるため、本稿の比較には用いない。
"""

JA_DISCUSSION = r"""\section{考察}
\label{sec:discussion}

本節では、表~\ref{tab:regret_comparison_combined}に挙げたノイズあり下界のうち、\citet[定理~9]{pmlr-v130-singh21a}の証明について疑問を述べる。
同定理は、分散代理 $\eta^2$ のsub-Gaussianノイズの下で、期待累積リグレットの下界 $T^{(d+1)/(d+2)}(\eta^2\log(T/\eta^2))^{1/(d+2)}$ を与える。
この下界が成り立てば、系~\ref{cor:fixed_positive_noise_rate}の期待値上界は、$T$ と $\log T$ への依存性まで下界と一致する。

しかし、同定理の証明が用いるFano型の補題\citep[補題~8]{pmlr-v130-singh21a}は、引用元の\citet[定理~2.5]{tsybakov2009}とKLダイバージェンスの向きが逆になっている。
引用元の定理は、仮説の分布を第1引数に置いた和 $\frac1M\sum_{j=1}^M\kl(P_j\|P_0)$ の評価を仮定するが、補題~8は逆向きの和 $\frac1{|\Theta|}\sum_{P\in\Theta}\kl(P_0\|P)$ の評価を仮定する。
逆向きの条件だけでは、意図された識別誤りの下界は一般に成り立たない。その例を付録~\ref{app:singh_lower_bound_proof}に示す。
適応的な観測では二つの向きのKLダイバージェンスは一般に一致せず、定理~9の証明が零関数の下の訪問回数から得る評価は、逆向きの和を抑えるにとどまる。
したがって、同証明におけるFano型下界の適用は、引用元の定理によっては正当化されない。
この指摘は同論文の補題~8とノイズありの定理~9の証明に関するものであり、同定理の結論が誤りであることも、同論文の他の結果が誤りであることも主張しない。

本稿は、ノイズありの比較に命題~\ref{prop:gaussian_lower_bound}を用いる。
同命題は、既存の下界定理を用いずに、訪問回数、KLダイバージェンスの連鎖律、Pinskerの不等式から導かれ、対数因子を含まない。
対数因子を含む下界が正しい証明で確立されれば、LiP-UCBの期待累積リグレットは $T$ と $\log T$ への依存性まで下界と一致する。
逆に、ミニマックスのオーダーが対数因子を含まないなら、上界から対数因子を除くには別の解析または手法が必要となる。
本稿の結果からは、どちらが成り立つかは判断できない。

"""

JA_APPC_INTRO = r"""
本節では命題~\ref{prop:gaussian_lower_bound}を証明する。
観測モデル、方策のクラス、ミニマックス値 $V_T^{\mathrm G}(L,\sigma)$ は節~\ref{sec:noisy_regret_analysis}のとおりである。
"""


def revise_ja(t):
    T = "ja"
    # Title.
    t = sub1(t, "pdftitle={Piyavskii--Shubert法はLipschitzバンディットの累積リグレットに対してミニマックス最適である}",
             "pdftitle={Piyavskii--Shubert法のLipschitzバンディットにおける累積リグレット解析}", T)
    t = sub1(t, "pdfsubject={Japanese reference manuscript, TMLR revision v3}",
             "pdfsubject={Japanese reference manuscript, TMLR revision v4}", T)
    t = sub1(t, "\\title{Piyavskii--Shubert法はLipschitzバンディットの\\\\\n累積リグレットに対してミニマックス最適である}",
             "\\title{Piyavskii--Shubert法のLipschitzバンディットにおける\\\\\n累積リグレット解析}", T)
    # Abstract.
    t = between(t, "\\begin{abstract}\n", "\\footnote{", JA_ABSTRACT, T)
    # Table 1: caption and noisy lower-bound cells.
    t = sub1(t, "ノイズあり下界の $\\sigma^2$ は、\\citet{pmlr-v130-singh21a}のsub-Gaussianノイズの分散代理 $\\eta^2$ を本稿の記号で書いたものであり、固定した $\\sigma^2>0$ の下では $\\log(T/\\sigma^2)$ は漸近的に $\\log T$ と一致する。",
             "\\citet{pmlr-v130-singh21a}のノイズあり下界の $\\sigma^2$ は、同論文のsub-Gaussianノイズの分散代理 $\\eta^2$ を本稿の記号で書いたものであり、固定した $\\sigma^2>0$ の下では $\\log(T/\\sigma^2)$ は漸近的に $\\log T$ と一致する。"
             "本研究のノイズあり下界は、Gaussianノイズの下で $T\\ge\\sigma^2\\max\\{L^{-2},L^d\\}$ のときに成り立ち、対数因子を含まない。"
             "\\citet{pmlr-v130-singh21a}の下界の証明に関する疑問は節~\\ref{sec:discussion}に述べる。", T)
    t = sub1(t, "\\parbox[c][18mm][c]{\\linewidth}", "\\parbox[c][25mm][c]{\\linewidth}", T)
    t = sub1(t, "\\RegCellLower{\n\\(\\Omega\\!\\bigl((\\sigma^2\\log(T/\\sigma^2))^{1/3}T^{2/3}\\bigr)\\)\\\\\n{\\footnotesize " + SINGH + "}\n}",
             "\\RegCellLowerTall{\n\\(\\Omega\\!\\bigl((\\sigma^2\\log(T/\\sigma^2))^{1/3}T^{2/3}\\bigr)\\)\\\\\n{\\footnotesize " + SINGH + "}\\\\[0.8mm]\n"
             "\\(\\Omega\\!\\bigl((L\\sigma^2)^{1/3}T^{2/3}\\bigr)\\)\\\\\n{\\footnotesize 本稿の命題~\\ref{prop:gaussian_lower_bound}}\n}", T)
    t = sub1(t, "\\RegCellLower{\n\\(\\Omega\\!\\bigl((\\sigma^2\\log(T/\\sigma^2))^{\\frac1{d+2}}T^{\\frac{d+1}{d+2}}\\bigr)\\)\\\\\n{\\footnotesize " + SINGH + "}\n}",
             "\\RegCellLowerTall{\n\\(\\Omega\\!\\bigl((\\sigma^2\\log(T/\\sigma^2))^{\\frac1{d+2}}T^{\\frac{d+1}{d+2}}\\bigr)\\)\\\\\n{\\footnotesize " + SINGH + "}\\\\[0.8mm]\n"
             "\\(\\Omega\\!\\bigl((L^d\\sigma^2)^{\\frac1{d+2}}T^{\\frac{d+1}{d+2}}\\bigr)\\)\\\\\n{\\footnotesize 本稿の命題~\\ref{prop:gaussian_lower_bound}}\n}", T)
    # Introduction.
    t = sub1(t, "本研究が取り組む課題は、PS法をLipschitzバンディットの方策として用いたとき、ミニマックス最適な累積リグレットを達成できるか、である。",
             "本研究が取り組む課題は、PS法をLipschitzバンディットの方策として用いたとき、累積リグレットをどのオーダーで抑えられ、そのオーダーが下界とどこまで一致するか、である。", T)
    t = sub1(t, "そして多次元でもミニマックス最適な率に達するかは明らかでない。",
             "そして多次元でも下界と一致する率に達するかは明らかでない。", T)
    t = sub1(t, "ノイズの有無をまたいでミニマックス最適な累積リグレットのオーダーを達成できるだろうか。",
             "ノイズの有無をまたいで、下界のオーダーと（ノイズありでは対数因子を除いて）一致する累積リグレットを達成できるだろうか。", T)
    t = sub1(t, "前者が成り立てばPS方策はノイズなしLipschitzバンディットのミニマックス率を達成し、",
             "前者が成り立てばPS方策の累積リグレットはノイズなしの下界とオーダーが一致し、", T)
    t = sub1(t, "本論文の貢献は、PS法の上側包絡線を最大化するという基本原理が、ノイズの有無をまたいでLipschitzバンディットの最適な累積リグレットを実現することを示した点にある。",
             "本論文の貢献は、PS法の上側包絡線を最大化するという基本原理に基づく方策の累積リグレットを元の $d$ 次元入力空間で上から抑え、その上界が下界のオーダーと、ノイズなしでは定数倍の範囲で、ノイズありでは対数因子を除いて一致することを示した点にある。", T)
    t = sub1(t, "$\\delta=T^{-2}$ として期待値をとると、固定した $d,L,\\sigma$ の下で $O\\bigl(T^{(d+1)/(d+2)}(\\log T)^{1/(d+2)}\\bigr)$ となり、$T$ と $\\log T$ への依存性が\\citet[定理~9]{pmlr-v130-singh21a}の下界と一致する（系~\\ref{cor:fixed_positive_noise_rate}）。",
             "$\\delta=T^{-2}$ として期待値をとると、固定した $d,L,\\sigma$ の下で $O\\bigl((L^d\\sigma^2\\log T)^{1/(d+2)}T^{(d+1)/(d+2)}\\bigr)$ となる（系~\\ref{cor:fixed_positive_noise_rate}）。"
             "Gaussianノイズの下では、$T\\ge\\sigma^2\\max\\{L^{-2},L^d\\}$ のとき期待累積リグレットの下界 $\\Omega\\bigl((L^d\\sigma^2)^{1/(d+2)}T^{(d+1)/(d+2)}\\bigr)$ を示す（命題~\\ref{prop:gaussian_lower_bound}）。上界の $L,\\sigma,T$ の指数はこれと一致し、差は因子 $(\\log T)^{1/(d+2)}$ である。"
             "また、この対数因子を含む既存の下界\\citep[定理~9]{pmlr-v130-singh21a}の証明が用いるFano型の補題は、引用元の定理とKLダイバージェンスの向きが逆であることを指摘する（節~\\ref{sec:discussion}）。", T)
    t = sub1(t, "比較の前提と既存手法の詳細は付録~\\ref{app:table_assumptions}以降に、すべての証明は付録に示す。",
             "比較の前提と既存手法の詳細は付録~\\ref{app:table_assumptions}以降に、すべての証明は付録に示す。結論の後の節~\\ref{sec:discussion}では、既存のノイズあり下界の証明を検討する。", T)
    t = sub1(t, "有限格子上の最大化は、格子の被覆半径が与える一様な最大化誤差を許容する近似選択則の補題に帰着する。",
             "有限格子上の最大化は、格子の被覆半径が与える一様な最大化誤差を許容する近似選択則の補題に帰着する。ノイズあり下界では、山の位置だけが異なる候補関数を作り、零関数の下での訪問回数を、KLダイバージェンスの連鎖律とPinskerの不等式によって各候補の下での訪問回数と比較する。", T)
    # Section 5.
    t = sub1(t, "\\(d,L,\\sigma>0\\)を固定して期待リグレットへ移すと、統計項は、対応するLipschitzクラスの既知のminimax下界と\\(T\\)および\\(\\log T\\)への依存性が一致する\n\\citep{pmlr-v130-singh21a}。",
             "また、Gaussianノイズの下での期待累積リグレットの下界も示す。\\(d,L,\\sigma>0\\)を固定して期待リグレットへ移した統計項は、この下界と対数因子を除いて一致する。", T)
    t = sub1(t, "以下では、固定した正のノイズ水準において、定理~\\ref{thm:regret_bound_local_threshold_maintext}の上界が漸近的に既知のminimaxオーダーと一致することを示す。\n"
                "比較対象である\\citet[定理~9]{pmlr-v130-singh21a}の下界は期待累積リグレットに対する下界であるため、同じ評価量でminimaxオーダーを比較するために期待値上界へ移行する。",
             "以下では、固定した正のノイズ水準において、定理~\\ref{thm:regret_bound_local_threshold_maintext}の上界を期待累積リグレットの上界へ移す。\n"
             "後述する命題~\\ref{prop:gaussian_lower_bound}の下界は期待累積リグレットに対するものなので、この移行により同じ評価量で二つの界を比較できる。", T)
    t = sub1(t, "したがって、固定した $d,L,\\sigma>0$ の下で、期待累積リグレットの $T$ と $\\log T$ への依存性は、\\citet[定理~9]{pmlr-v130-singh21a}の対応するLipschitzクラスの下界と一致する。\n", "", T)
    t = sub1(t, "系~\\ref{cor:finite_grid_maximization}の条件は同じ次数を保証する十分条件であり、必要条件とは主張しない。\n",
             "系~\\ref{cor:finite_grid_maximization}の条件は同じ次数を保証する十分条件であり、必要条件とは主張しない。\n" + JA_MAIN_PROP, T)
    # Conclusion.
    t = sub1(t, "上界を満たし、一致する下界により、値域 $[0,1]$ のLipschitzクラスのミニマックス率を $d$ に依存しない定数の範囲で達成することを示した（定理~\\ref{thm:regret_bound_d_geometric}、命題~\\ref{v3:cor-minimax}）。",
             "上界を満たし、同じオーダーの下界により、この上界が値域 $[0,1]$ のLipschitzクラスに対して $d$ に依存しない定数倍を除いて改善できないことを示した（定理~\\ref{thm:regret_bound_d_geometric}、命題~\\ref{v3:cor-minimax}）。", T)
    t = sub1(t, "同一点の反復観測を要求せずに高確率上界を満たし、固定した $d,L,\\sigma$ の下で $T$ と $\\log T$ への依存性が既知の下界と一致することを示した（定理~\\ref{thm:regret_bound_local_threshold_maintext}、系~\\ref{cor:fixed_positive_noise_rate}）。",
             "同一点の反復観測を要求せずに高確率上界を満たし、その期待累積リグレットが、Gaussianノイズの下で本稿が示した下界のオーダーと因子 $(\\log T)^{1/(d+2)}$ を除いて一致することを示した（定理~\\ref{thm:regret_bound_local_threshold_maintext}、系~\\ref{cor:fixed_positive_noise_rate}、命題~\\ref{prop:gaussian_lower_bound}）。", T)
    t = sub1(t, "残る課題は、近似包絡線最大化を含む計算効率の改善、",
             "残る課題は、ノイズありの上界と下界の間に残る因子 $(\\log T)^{1/(d+2)}$ の扱い、近似包絡線最大化を含む計算効率の改善、", T)
    # Discussion after the conclusion (before the acknowledgments).
    t = sub1(t, "\\subsection*{謝辞}", JA_DISCUSSION + "\\subsection*{謝辞}", T)
    # Appendix A.1 and A.4.
    t = sub1(t, "同定理の証明に関する本稿の検討は付録~\\ref{app:singh_lower_bound_proof}に述べる。",
             "本研究のノイズあり下界の欄は命題~\\ref{prop:gaussian_lower_bound}であり、Gaussianノイズの下で $T\\ge\\sigma^2\\max\\{L^{-2},L^d\\}$ のときの次数を示した。同定理の証明に関する本稿の検討は付録~\\ref{app:singh_lower_bound_proof}に述べる。", T)
    t = sub1(t, "表~\\ref{tab:regret_comparison_combined}のノイズあり下界は\\citet[定理~9]{pmlr-v130-singh21a}に基づく。\n本節では、",
             "表~\\ref{tab:regret_comparison_combined}のノイズあり下界のうち、\\citet{pmlr-v130-singh21a}の欄は同論文の定理~9に基づく。\n本節は節~\\ref{sec:discussion}の指摘の詳細であり、", T)
    t = sub1(t, "Gaussianノイズの場合の下界は、同論文の定理を用いずに付録~\\ref{app:gaussian_lower_bound}の命題~\\ref{prop:gaussian_lower_bound}で示す。",
             "Gaussianノイズの場合の下界は、同論文の定理を用いずに命題~\\ref{prop:gaussian_lower_bound}（節~\\ref{sec:noisy_regret_analysis}、証明は付録~\\ref{app:gaussian_lower_bound}）で示す。", T)
    # Appendix C: proof of the corollary no longer compares with Singh.
    t, n = re.subn(r"\n\\step\{下界と比較する。\}\n[^\n]*\n[^\n]*これと一致する。\n", "\n", t)
    assert n == 1, (T, "cor step")
    # Appendix C.10: statement moved to Section 5; keep the proof.
    t = between(t, "\\label{app:gaussian_lower_bound}\n", "証明は、訪問回数、KLダイバージェンスの連鎖律", JA_APPC_INTRO, T)
    t = sub1(t, "\\begin{proof}\n山の位置だけが異なる多数の候補関数を作る。",
             "\\begin{proof}[命題~\\ref{prop:gaussian_lower_bound}の証明]\n山の位置だけが異なる多数の候補関数を作る。", T)
    return t


# --------------------------------------------------------------------------
# English
# --------------------------------------------------------------------------
EN_ABSTRACT = r"""The Piyavskii--Shubert (PS) method is a classical method for optimizing functions with Lipschitz constant $L$, but the order of the cumulative regret that it attains in Lipschitz bandits is not well understood.
We analyze the cumulative regret of the PS method and of its extension to noisy observations in the original space of input dimension $d$.
In the noiseless setting, we show for every $d$ that the upper bound on the cumulative regret of the PS method matches a lower bound in order. In particular, for $d=1$ the cumulative regret is at most $2L$ for every horizon $T$.
In the noisy setting, we propose Lipschitz Propagation Upper Confidence Bound (LiP-UCB), which propagates confidence intervals estimated from nearby observations across the space through Lipschitz continuity. LiP-UCB satisfies a high-probability upper bound on the cumulative regret without repeated observations at the same point, and its expected cumulative regret matches, up to a logarithmic factor, the order of a lower bound that we prove under Gaussian noise.
"""

EN_MAIN_PROP = r"""
\paragraph{Lower bound on the expected cumulative regret.}
To assess the expected-regret upper bound of Corollary~\ref{cor:fixed_positive_noise_rate}, we prove a lower bound on the expected cumulative regret under Gaussian noise.
The observations are $Y_t=f(x_t)+\eta_t$, where $\eta_1,\ldots,\eta_T$ are independent $N(0,\sigma^2)$ variables that are also independent of the internal randomization of the policy.
This noise satisfies Assumption~\ref{ass:conditional_subgaussian_noise}, so the lower bound below also bounds the minimax value under that assumption.
The policy $\mathcal A$ may be adaptive and randomized, and it may know $d$, $L$, $\sigma$, and $T$.
We define the minimax value
\begin{equation*}
 V_T^{\mathrm G}(L,\sigma)=\inf_{\mathcal A}\sup_{f\in\F}\E_f[R_T(\mathcal A,f)],
\end{equation*}
where $\F$ is the Lipschitz class with range $[0,1]$ of Section~\ref{sec:problem_setting}, and $\E_f$ is the expectation over the observation noise and the internal randomization under the function $f$.

\begin{proposition}[Lower bound on the cumulative regret under Gaussian noise]
\label{prop:gaussian_lower_bound}
Let $d\ge1$, $L>0$, $\sigma>0$, and let $T\ge1$ be an integer. Then
\begin{equation}
 V_T^{\mathrm G}(L,\sigma)\ge\frac1{16}\min\Bigl\{T,\;LT,\;L^{d/(d+2)}\sigma^{2/(d+2)}T^{(d+1)/(d+2)}\Bigr\}.
 \label{eq:gaussian-lower}
\end{equation}
In particular, if $T\ge\sigma^2\max\{L^{-2},L^d\}$, then
\begin{equation}
 V_T^{\mathrm G}(L,\sigma)\ge\frac1{16}L^{d/(d+2)}\sigma^{2/(d+2)}T^{(d+1)/(d+2)}.
 \label{eq:gaussian-lower-large-T}
\end{equation}
\end{proposition}
The proof is given in Appendix~\ref{app:gaussian_lower_bound}.
It constructs candidate functions that differ only in the location of a bump and compares the visit counts under the zero function with those under each candidate through the chain rule for the KL divergence and Pinsker's inequality.
The exponent of $T$ has the same form as in the lower bounds for metric bandits~\citep{bubeck2011xarmed,kleinberg2019metric} in the $d'$ column of Table~\ref{tab:regret_comparison_combined} with $d'=d$; Proposition~\ref{prop:gaussian_lower_bound} states the bound for the Lipschitz class with range $[0,1]$ with explicit dependence on $L$ and $\sigma$.
Compared with the expected-regret upper bound \eqref{eq:expected-bound} of Corollary~\ref{cor:fixed_positive_noise_rate}, the exponents of $L$, $\sigma$, and $T$ agree, and the two bounds differ only by the factor $(\log T)^{1/(d+2)}$ and constants.
The expected cumulative regret of LiP-UCB therefore matches the order of the lower bound of Proposition~\ref{prop:gaussian_lower_bound} up to a logarithmic factor.
A lower bound that contains the logarithmic factor is given by \citet[Theorem~9]{pmlr-v130-singh21a}, but we do not use it in this comparison because of the question about its proof raised in Section~\ref{sec:discussion}.
"""

EN_DISCUSSION = r"""\section{Discussion}
\label{sec:discussion}

This section raises a question about the proof of the noisy lower bound of \citet[Theorem~9]{pmlr-v130-singh21a}, one of the lower bounds listed in Table~\ref{tab:regret_comparison_combined}.
That theorem gives the lower bound $T^{(d+1)/(d+2)}(\eta^2\log(T/\eta^2))^{1/(d+2)}$ on the expected cumulative regret under sub-Gaussian noise with variance proxy $\eta^2$.
If this lower bound holds, the expected-regret upper bound of Corollary~\ref{cor:fixed_positive_noise_rate} matches the lower bound in its dependence on both $T$ and $\log T$.

The Fano-type lemma used in the proof of that theorem~\citep[Lemma~8]{pmlr-v130-singh21a}, however, reverses the direction of the KL divergence relative to the theorem it cites, \citet[Theorem~2.5]{tsybakov2009}.
The cited theorem assumes a bound on the sum $\frac1M\sum_{j=1}^M\kl(P_j\|P_0)$, with the hypothesis distributions as the first argument, whereas Lemma~8 assumes a bound on the reverse sum $\frac1{|\Theta|}\sum_{P\in\Theta}\kl(P_0\|P)$.
The reverse condition alone does not in general give the intended lower bound on the identification error; Appendix~\ref{app:singh_lower_bound_proof} gives an example.
Under adaptive observations the two directions of the KL divergence generally differ, and the bound that the proof of Theorem~9 obtains from the visit counts under the zero function controls only the reverse sum.
The application of the Fano-type lower bound in that proof is therefore not justified by the cited theorem.
This observation concerns Lemma~8 and the proof of the noisy Theorem~9 of that paper; we claim neither that the conclusion of that theorem is false nor that other results of that paper are incorrect.

For the noisy comparison, this paper uses Proposition~\ref{prop:gaussian_lower_bound}.
That proposition is derived from the visit counts, the chain rule for the KL divergence, and Pinsker's inequality without invoking existing lower-bound theorems, and it contains no logarithmic factor.
If a lower bound with the logarithmic factor is established by a valid proof, the expected cumulative regret of LiP-UCB matches the lower bound in its dependence on both $T$ and $\log T$.
If instead the minimax order contains no logarithmic factor, removing the factor from the upper bound requires a further analysis or a different method.
The results of this paper do not decide which of the two holds.

"""

EN_APPC_INTRO = r"""
This subsection proves Proposition~\ref{prop:gaussian_lower_bound}.
The observation model, the class of policies, and the minimax value $V_T^{\mathrm G}(L,\sigma)$ are as in Section~\ref{sec:noisy_regret_analysis}.
"""


def revise_en(t):
    T = "en"
    t = sub1(t, "pdftitle={Piyavskii--Shubert Methods Are Minimax Optimal for Cumulative Regret in Lipschitz Bandits}",
             "pdftitle={Cumulative Regret Analysis of the Piyavskii--Shubert Method in Lipschitz Bandits}", T)
    t = sub1(t, "\\title{Piyavskii--Shubert Methods Are Minimax Optimal\\\\\nfor Cumulative Regret in Lipschitz Bandits}",
             "\\title{Cumulative Regret Analysis of the Piyavskii--Shubert Method\\\\\nin Lipschitz Bandits}", T)
    t = between(t, "\\begin{abstract}\n", "\\footnote{", EN_ABSTRACT, T)
    t = sub1(t, "In the noisy lower bounds, $\\sigma^2$ is the variance proxy $\\eta^2$ of the sub-Gaussian noise of \\citet{pmlr-v130-singh21a} written in our notation, and for fixed $\\sigma^2>0$ the factor $\\log(T/\\sigma^2)$ agrees asymptotically with $\\log T$.",
             "In the noisy lower bounds of \\citet{pmlr-v130-singh21a}, $\\sigma^2$ is the variance proxy $\\eta^2$ of the sub-Gaussian noise of that paper written in our notation, and for fixed $\\sigma^2>0$ the factor $\\log(T/\\sigma^2)$ agrees asymptotically with $\\log T$. "
             "Our noisy lower bounds hold under Gaussian noise for $T\\ge\\sigma^2\\max\\{L^{-2},L^d\\}$ and contain no logarithmic factor. "
             "Section~\\ref{sec:discussion} raises a question about the proof of the lower bound of \\citet{pmlr-v130-singh21a}.", T)
    t = sub1(t, "\\parbox[c][18mm][c]{\\linewidth}", "\\parbox[c][25mm][c]{\\linewidth}", T)
    t = sub1(t, "\\RegCellLower{\n\\(\\Omega\\!\\bigl((\\sigma^2\\log(T/\\sigma^2))^{1/3}T^{2/3}\\bigr)\\)\\\\\n{\\footnotesize " + SINGH + "}\n}",
             "\\RegCellLowerTall{\n\\(\\Omega\\!\\bigl((\\sigma^2\\log(T/\\sigma^2))^{1/3}T^{2/3}\\bigr)\\)\\\\\n{\\footnotesize " + SINGH + "}\\\\[0.8mm]\n"
             "\\(\\Omega\\!\\bigl((L\\sigma^2)^{1/3}T^{2/3}\\bigr)\\)\\\\\n{\\footnotesize Proposition~\\ref{prop:gaussian_lower_bound} (this work)}\n}", T)
    t = sub1(t, "\\RegCellLower{\n\\(\\Omega\\!\\bigl((\\sigma^2\\log(T/\\sigma^2))^{\\frac1{d+2}}T^{\\frac{d+1}{d+2}}\\bigr)\\)\\\\\n{\\footnotesize " + SINGH + "}\n}",
             "\\RegCellLowerTall{\n\\(\\Omega\\!\\bigl((\\sigma^2\\log(T/\\sigma^2))^{\\frac1{d+2}}T^{\\frac{d+1}{d+2}}\\bigr)\\)\\\\\n{\\footnotesize " + SINGH + "}\\\\[0.8mm]\n"
             "\\(\\Omega\\!\\bigl((L^d\\sigma^2)^{\\frac1{d+2}}T^{\\frac{d+1}{d+2}}\\bigr)\\)\\\\\n{\\footnotesize Proposition~\\ref{prop:gaussian_lower_bound} (this work)}\n}", T)
    t = sub1(t, "We ask whether the PS method, used as a policy for Lipschitz bandits, can attain the minimax-optimal cumulative regret.",
             "We ask at what order the cumulative regret of the PS method, used as a policy for Lipschitz bandits, can be bounded, and how closely this order matches a lower bound.", T)
    t = sub1(t, "and whether it reaches the minimax-optimal rate in multiple dimensions.",
             "and whether it reaches a rate that matches a lower bound in multiple dimensions.", T)
    t = sub1(t, "and thereby attain the minimax-optimal order of cumulative regret both with and without noise?",
             "and thereby attain, both with and without noise, a cumulative regret whose order matches a lower bound, up to a logarithmic factor in the noisy case?", T)
    t = sub1(t, "If the first property holds, the PS policy attains the minimax rate of noiseless Lipschitz bandits;",
             "If the first property holds, the cumulative regret of the PS policy matches the order of the noiseless lower bound;", T)
    t = sub1(t, "The contribution of this paper is to show that the basic principle of the PS method, maximizing the upper envelope, achieves the optimal cumulative regret of Lipschitz bandits both with and without noise.",
             "The contribution of this paper is to bound, in the original $d$-dimensional input space, the cumulative regret of policies built on the basic principle of the PS method, maximizing the upper envelope, and to show that these upper bounds match the order of lower bounds: up to constants without noise, and up to a logarithmic factor with noise.", T)
    t = sub1(t, "In the expected-regret version with $\\delta=T^{-2}$, for fixed $d,L,\\sigma$, the bound becomes $O\\bigl(T^{(d+1)/(d+2)}(\\log T)^{1/(d+2)}\\bigr)$, whose dependence on $T$ and $\\log T$ matches the lower bound of \\citet[Theorem~9]{pmlr-v130-singh21a} (Corollary~\\ref{cor:fixed_positive_noise_rate}).",
             "In the expected-regret version with $\\delta=T^{-2}$, for fixed $d,L,\\sigma$, the bound becomes $O\\bigl((L^d\\sigma^2\\log T)^{1/(d+2)}T^{(d+1)/(d+2)}\\bigr)$ (Corollary~\\ref{cor:fixed_positive_noise_rate}). "
             "Under Gaussian noise, we prove the lower bound $\\Omega\\bigl((L^d\\sigma^2)^{1/(d+2)}T^{(d+1)/(d+2)}\\bigr)$ on the expected cumulative regret for $T\\ge\\sigma^2\\max\\{L^{-2},L^d\\}$ (Proposition~\\ref{prop:gaussian_lower_bound}); the exponents of $L$, $\\sigma$, and $T$ in the upper bound agree with it, and the two differ by the factor $(\\log T)^{1/(d+2)}$. "
             "We also point out that the Fano-type lemma used in the proof of an existing lower bound with this logarithmic factor~\\citep[Theorem~9]{pmlr-v130-singh21a} reverses the direction of the KL divergence relative to the theorem it cites (Section~\\ref{sec:discussion}).", T)
    t = sub1(t, "and the appendices contain all proofs.",
             "and the appendices contain all proofs. Section~\\ref{sec:discussion}, after the conclusion, examines the proof of the existing noisy lower bound.", T)
    t = sub1(t, "Maximization over a finite grid reduces to a lemma on an approximate selection rule that tolerates a uniform maximization error given by the covering radius of the grid.",
             "Maximization over a finite grid reduces to a lemma on an approximate selection rule that tolerates a uniform maximization error given by the covering radius of the grid. "
             "The noisy lower bound uses candidate functions that differ only in the location of a bump and compares the visit counts under the zero function with those under each candidate through the chain rule for the KL divergence and Pinsker's inequality.", T)
    t = sub1(t, "For fixed \\(d,L,\\sigma>0\\), passing to expected regret makes the dependence of the statistical term on \\(T\\) and \\(\\log T\\) match the known minimax lower bound for the corresponding Lipschitz class\n\\citep{pmlr-v130-singh21a}.",
             "We also prove a lower bound on the expected cumulative regret under Gaussian noise; for fixed \\(d,L,\\sigma>0\\), the statistical term of the expected-regret version matches this lower bound up to a logarithmic factor.", T)
    t = sub1(t, "We next show that, at a fixed positive noise level, the upper bound of Theorem~\\ref{thm:regret_bound_local_threshold_maintext} asymptotically matches the known minimax order.\n"
                "The lower bound of \\citet[Theorem~9]{pmlr-v130-singh21a} to which we compare is a bound on expected cumulative regret, so we pass to an expected-regret upper bound in order to compare the minimax order for the same quantity.",
             "We next pass, at a fixed positive noise level, from the upper bound of Theorem~\\ref{thm:regret_bound_local_threshold_maintext} to an upper bound on the expected cumulative regret.\n"
             "The lower bound of Proposition~\\ref{prop:gaussian_lower_bound} below concerns the expected cumulative regret, so this passage lets us compare the two bounds for the same quantity.", T)
    t = sub1(t, "Hence, for fixed $d$, $L$, and $\\sigma>0$, the dependence of the expected cumulative regret on $T$ and $\\log T$ matches the lower bound of \\citet[Theorem~9]{pmlr-v130-singh21a} for the corresponding Lipschitz class.\n", "", T)
    t = sub1(t, "is a sufficient condition for the same order; we do not claim that it is necessary.\n",
             "is a sufficient condition for the same order; we do not claim that it is necessary.\n" + EN_MAIN_PROP, T)
    t = sub1(t, "With a matching lower bound, the PS policy therefore attains the minimax rate for the Lipschitz class with range $[0,1]$ up to constants independent of $d$ (Theorem~\\ref{thm:regret_bound_d_geometric}, Proposition~\\ref{v3:cor-minimax}).",
             "A lower bound of the same order shows that, for the Lipschitz class with range $[0,1]$, this upper bound cannot be improved beyond constants independent of $d$ (Theorem~\\ref{thm:regret_bound_d_geometric}, Proposition~\\ref{v3:cor-minimax}).", T)
    t = sub1(t, "satisfies a high-probability upper bound without requiring repeated observations at the same point, and that for fixed $d,L,\\sigma$ its dependence on $T$ and $\\log T$ matches the known lower bound (Theorem~\\ref{thm:regret_bound_local_threshold_maintext}, Corollary~\\ref{cor:fixed_positive_noise_rate}).",
             "satisfies a high-probability upper bound without requiring repeated observations at the same point, and that its expected cumulative regret matches the order of the lower bound that we proved under Gaussian noise up to the factor $(\\log T)^{1/(d+2)}$ (Theorem~\\ref{thm:regret_bound_local_threshold_maintext}, Corollary~\\ref{cor:fixed_positive_noise_rate}, Proposition~\\ref{prop:gaussian_lower_bound}).", T)
    t = sub1(t, "Improving computational efficiency, including approximate envelope maximization, adaptive estimation of $L$ and $\\sigma$, and extensions to high-dimensional problems remain as future work.",
             "The factor $(\\log T)^{1/(d+2)}$ between the noisy upper and lower bounds, computational efficiency, including approximate envelope maximization, adaptive estimation of $L$ and $\\sigma$, and extensions to high-dimensional problems remain as future work.", T)
    t = sub1(t, "% References\n", EN_DISCUSSION + "% References\n", T)
    t = sub1(t, " Our examination of the proof of that theorem is given in Appendix~\\ref{app:singh_lower_bound_proof}.",
             " The noisy lower-bound entries of this work are Proposition~\\ref{prop:gaussian_lower_bound}, stated for Gaussian noise and $T\\ge\\sigma^2\\max\\{L^{-2},L^d\\}$. Our examination of the proof of that theorem is given in Appendix~\\ref{app:singh_lower_bound_proof}.", T)
    t = sub1(t, "The noisy lower bound in Table~\\ref{tab:regret_comparison_combined} rests on \\citet[Theorem~9]{pmlr-v130-singh21a}.\nThis subsection examines",
             "Among the noisy lower bounds in Table~\\ref{tab:regret_comparison_combined}, the entries of \\citet{pmlr-v130-singh21a} rest on Theorem~9 of that paper.\nThis subsection gives the details of the observation in Section~\\ref{sec:discussion} and examines", T)
    t = sub1(t, "For Gaussian noise, Proposition~\\ref{prop:gaussian_lower_bound} in Appendix~\\ref{app:gaussian_lower_bound} proves a lower bound without using the theorems of that paper.",
             "For Gaussian noise, Proposition~\\ref{prop:gaussian_lower_bound} (Section~\\ref{sec:noisy_regret_analysis}, proof in Appendix~\\ref{app:gaussian_lower_bound}) proves a lower bound without using the theorems of that paper.", T)
    t, n = re.subn(r"\n\\step\{Comparison with the lower bound\.\}\n[^\n]*\n[^\n]*matches it\.\n", "\n", t)
    assert n == 1, (T, "cor step")
    t = between(t, "\\label{app:gaussian_lower_bound}\n", "The proof applies the standard argument", EN_APPC_INTRO, T)
    t = sub1(t, "\\begin{proof}\nWe construct many candidate functions",
             "\\begin{proof}[Proof of Proposition~\\ref{prop:gaussian_lower_bound}]\nWe construct many candidate functions", T)
    return t


for d, fn in (("japanese_reference", revise_ja), ("tmlr_anonymous", revise_en)):
    p = ROOT / d / "main.tex"
    p.write_text(fn(p.read_text(encoding="utf-8")), encoding="utf-8")
print("ok")
