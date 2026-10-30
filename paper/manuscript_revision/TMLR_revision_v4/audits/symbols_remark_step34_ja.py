"""v4 step 34 (Japanese): Section 4.1 keeps only symbols the main text uses; comparison becomes a remark.

- delta_{t,m,z} is replaced by Lambda_t = log(pi^2 t^2 S_M/(3 delta)); gamma_t = sigma sqrt(2 Lambda_t/N_t).
  Definition 4.4 (Lambda_T) is removed; Lambda_T is Lambda_t at t = T.
- a_T is defined in Appendix C.2; Assumption 4.1 writes M with min{1, eps_T^star}.
- The S_M bound with C_d^pack is left to the appendix (eq:total-cells); the main text keeps log S_M = O(log T).
- The good event E_T and bar f_s(z,m) are defined in Appendix C.2.
- The comparison paragraph becomes Remark (rem:repeated_sampling), cited from Appendix A.2.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


def cut(start, end, new):
    global t
    assert t.count(start) == 1, ("start", start[:50], t.count(start))
    i = t.index(start)
    j = t.index(end, i) + len(end)
    t = t[:i] + new + t[j:]


# 4.1: Lambda_t instead of delta_{t,m,z}.
sub(r"""\delta_{t,m,z}\coloneqq\frac{6\delta}{\pi^2t^2S_M}""",
    r"""\Lambda_t\coloneqq\log\frac{\pi^2t^2S_M}{3\delta}""")
sub(r"""\(\gamma_t(z,m)\coloneqq\sigma\sqrt{2\log(2/\delta_{t,m,z})/N_t(z,m)}\)""",
    r"""\(\gamma_t(z,m)\coloneqq\sigma\sqrt{2\Lambda_t/N_t(z,m)}\)""")

# Assumption 4.1: no a_T.
sub(r"""\(a_T\coloneqq\min\{1,\eps_T^\star\}\)とし、アルゴリズムはスケール深さ\(M\coloneqq\lceil\log_2(2/a_T)\rceil\)を用いる。""",
    r"""アルゴリズムはスケール深さ\(M\coloneqq\lceil\log_2(2/\min\{1,\eps_T^\star\})\rceil\)を用いる。""")
sub(r"""\(\eps_T^\star\ge1\)となる場合は\(a_T=1\)であり、この粗い場合は""",
    r"""\(\eps_T^\star\ge1\)となる粗い場合は""")

# S_M bound: only log S_M = O(log T) in the main text.
cut("仮定~\\ref{ass:multiscale_cover}と補題~\\ref{lem:cube_packing_bound}から（付録~\\ref{app:noisy_setup}）",
    "を固定すると\\(\\log S_M=O(\\log T)\\)である。\n",
    "仮定~\\ref{ass:scale_depth}、\\ref{ass:multiscale_cover}の下で、\\(d\\)、\\(L\\)、\\(\\sigma\\)、\\(c\\)、\\(C_{\\mathcal Z}\\)を固定すると、"
    "セルの総数は\\(\\log S_M=O(\\log T)\\)を満たす（付録の式\\eqref{eq:total-cells}）。\n")

# Comparison paragraph -> remark.
cut("\\paragraph{中心的な考え方と、既存のノイズありPS型手法との比較}",
    "上側信頼限界に置き換えたものである。\n",
    r"""\begin{remark}
\label{rem:repeated_sampling}
\citet{gokcesu2024ps_aaai}の反復観測法は、ホライズンから定めた同一回数だけ各クエリ点を反復し、その点での観測だけから計算した経験平均をノイズなし評価の代わりに用いるので、近傍の観測は推定に使われない。
LiP-UCBは、各観測をセルを通じて近傍で共有し、その上側信頼限界をLipschitz連続性で伝播するので、PSアルゴリズムの選択規則を保ったまま、近傍の観測によって劣最適領域の見かけ上の楽観性を補正できる。
両者の保証の形式の違いは付録~\ref{app:comparison_repeated_sampling_ps}で比較する。
\end{remark}
""")

# Good event: out of the main text.
cut("以下の形式的主張では、\\(\\mathcal E_T\\)を付録~\\ref{app:noisy_setup}の時間一様なセル信頼事象とする：",
    "補題~\\ref{lem:clean_event_probability}は\\(\\mathbb P(\\mathcal E_T)\\ge1-\\delta\\)を示す。\n", "")

# Definition 4.4 removed; Lambda_T explained in the theorem.
cut("\\begin{definition}[信頼区間の対数因子]", "\\end{definition}\n", "")
sub("定数は $L,\\sigma,T,\\delta$ に依存しない。\n",
    "ここで $\\Lambda_T$ は式\\eqref{eq:confidence-allocation}の $\\Lambda_t$ で $t=T$ としたものであり、定数は $L,\\sigma,T,\\delta$ に依存しない。\n")
sub("$\\log T$ の位置に定義~\\ref{def:confidence_log_factor}の $\\Lambda_T$ が入り",
    "$\\log T$ の位置に式\\eqref{eq:confidence-allocation}で $t=T$ とした $\\Lambda_T$ が入り")

# Appendix A.2 cites the remark.
sub("その経験平均をノイズなし関数値としてPiyavskii--Shubertアルゴリズムに渡す構成について、期待累積リグレット上界を与えている。",
    "その経験平均をノイズなし関数値としてPiyavskii--Shubertアルゴリズムに渡す構成について、期待累積リグレット上界を与えている（構成の違いは注意~\\ref{rem:repeated_sampling}）。")

# Appendix C.1 / C.2.
sub("良事象 $\\mathcal E_T$ の確率を補題~\\ref{lem:clean_event_probability}で評価し",
    "良事象 $\\mathcal E_T$（付録~\\ref{app:noisy_setup}）の確率を補題~\\ref{lem:clean_event_probability}で評価し")
sub("セル統計と包絡線は節~\\ref{sec:noisy_algorithm}のとおりとする。\n$t\\le T$ までに制限した良事象を",
    r"""セル統計と包絡線は節~\ref{sec:noisy_algorithm}のとおりとする。
良事象を時間一様なセル信頼事象
\[
\begin{aligned}
\mathcal E_T
&\coloneqq
\left\{
\left|\hat\mu_s(z,m)-\bar f_s(z,m)\right|
\le\gamma_s(z,m)
\ \text{すべての }s\in[T]\text{ および }(z,m)\in\mathcal C_s\text{ に対して}
\right\},\\
\text{ここで}\quad
\bar f_s(z,m)
&\coloneqq
N_s(z,m)^{-1}\sum_{i\le s:\,x_i\in C_m(z)}f(x_i)
\end{aligned}
\]
とする。
$t\le T$ までに制限した良事象を""")
sub("$M=\\lceil\\log_2(2/a_T)\\rceil$ より\n",
    "$a_T\\coloneqq\\min\\{1,\\eps_T^\\star\\}$ とおくと $M=\\lceil\\log_2(2/a_T)\\rceil$ なので\n")

# Appendix: uses of delta_{t,m,z}.
sub("式\\eqref{eq:confidence-allocation}の配分を用いると",
    "式\\eqref{eq:confidence-allocation}の $\\Lambda_t$ による信頼半径を用いると")
sub("$n\\le t$ より $\\delta_{t,m,z}\\le\\delta^{\\mathrm{vis}}_{n,m,z}$ なので、",
    "$n\\le t$ より $\\log(2/\\delta^{\\mathrm{vis}}_{n,m,z})\\le\\Lambda_t$ なので、")
sub(r"""$t\le T$ なので、全ての活性セルについて
\begin{align*}
 \log(2/\delta_{t,m,z})
 &=\log\frac{\pi^2t^2S_M}{3\delta}\le\Lambda_T,\\
 \gamma_t(z,m)&\le\sigma\sqrt{2\Lambda_T/N_t(z,m)}.
\end{align*}""",
    r"""$t\le T$ なので $\Lambda_t\le\Lambda_T$ であり、全ての活性セルについて
\begin{equation*}
 \gamma_t(z,m)\le\sigma\sqrt{2\Lambda_T/N_t(z,m)}.
\end{equation*}""")

assert "delta_{t,m,z}" not in t
P.write_text(t, encoding="utf-8")
print("ok")
