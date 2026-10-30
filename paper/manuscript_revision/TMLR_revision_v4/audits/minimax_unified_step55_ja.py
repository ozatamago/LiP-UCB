"""v4 step 55 (Japanese): one minimax value V_T(L, sigma) for sigma >= 0 in Section 2 (sup also over the noise
processes satisfying Assumption 2.2, as in Singh 2021); V_T(L) = V_T(L, 0). Proposition 4.6 bounds V_T(L, sigma);
its proof uses i.i.d. Gaussian noise, which belongs to the class.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


# Section 2.
sub(r"""ノイズなしのミニマックス値を
\begin{equation*}
 V_T(L)\coloneqq\inf_{\mathcal A}\sup_{f\in\F}\E_{\mathcal A}[R_T(\mathcal A,f)]
\end{equation*}
とする。ここで期待値は方策の内部乱数について取る。
ノイズありのミニマックス値は節~\ref{sec:noisy_regret_analysis}で定義する。
""", r"""\(\sigma\ge0\)に対し、仮定~\ref{ass:conditional_subgaussian_noise}を満たす観測ノイズの全体を\(\mathcal P_\sigma\)とし、ミニマックス値を
\begin{equation*}
 V_T(L,\sigma)\coloneqq\inf_{\mathcal A}\sup_{f\in\F}\sup_{\mathcal P_\sigma}\E[R_T(\mathcal A,f)]
\end{equation*}
とする。ここで期待値は観測ノイズと方策の内部乱数について取る。\(\sigma=0\)ではノイズはなく、\(V_T(L)\coloneqq V_T(L,0)\)と書く。
""")

# Section 4.2: lower-bound paragraph and proposition.
sub(r"""系~\ref{cor:fixed_positive_noise_rate}の期待値上界と比較するため、Gaussianノイズの下での期待累積リグレットの下界を示す。
観測を $Y_t=f(x_t)+\eta_t$ とし、$\eta_1,\ldots,\eta_T$ は独立に $N(0,\sigma^2)$ に従い、方策の内部乱数とも独立であるとする。
このノイズは仮定~\ref{ass:conditional_subgaussian_noise}を満たすので、以下の下界は同仮定の下でのミニマックス値の下界でもある。
ミニマックス値を
\begin{equation*}
 V_T^{\mathrm G}(L,\sigma)=\inf_{\mathcal A}\sup_{f\in\F}\E_f[R_T(\mathcal A,f)]
\end{equation*}
とする。ここで $\F$ は節~\ref{sec:problem_setting}の値域 $[0,1]$ のLipschitzクラス、$\E_f$ は関数 $f$ の下での観測ノイズと内部乱数についての期待値である。
""", r"""系~\ref{cor:fixed_positive_noise_rate}の期待値上界と比較するため、節~\ref{sec:problem_setting}のミニマックス値 $V_T(L,\sigma)$ の下界を示す。
""")
sub(" V_T^{\\mathrm G}(L,\\sigma)\\ge\\frac1{16}\\min\\Bigl\\{T,", " V_T(L,\\sigma)\\ge\\frac1{16}\\min\\Bigl\\{T,")
sub(" V_T^{\\mathrm G}(L,\\sigma)\\ge\\frac1{16}L^{d/(d+2)}", " V_T(L,\\sigma)\\ge\\frac1{16}L^{d/(d+2)}")
sub("\\end{proposition}\n証明は付録~\\ref{app:gaussian_lower_bound}に示す。\n",
    "\\end{proposition}\n証明は付録~\\ref{app:gaussian_lower_bound}に示す。"
    "証明では、仮定~\\ref{ass:conditional_subgaussian_noise}を満たす独立な $N(0,\\sigma^2)$ のノイズについて下界を示すので、この下界はノイズを Gaussian に限っても成り立つ。\n")

# Appendix.
sub("観測モデル、方策のクラス、ミニマックス値 $V_T^{\\mathrm G}(L,\\sigma)$ は節~\\ref{sec:noisy_regret_analysis}のとおりである。\n",
    "観測ノイズ $\\eta_1,\\ldots,\\eta_T$ は独立に $N(0,\\sigma^2)$ に従い、方策の内部乱数とも独立であるとする。"
    "このノイズは $\\mathcal P_\\sigma$ に属するので、このノイズの下での下界は $V_T(L,\\sigma)$ の下界である。"
    "以下の $\\E_f$ は、関数 $f$ とこのノイズの下での、観測ノイズと内部乱数についての期待値である。\n")
sub("任意の方策について成立するので、方策について下限を取れば式\\eqref{eq:gaussian-lower}を得る。",
    "任意の方策について成立し、Gaussianノイズは $\\mathcal P_\\sigma$ に属するので、方策について下限を取れば式\\eqref{eq:gaussian-lower}を得る。")

# Proof of Proposition 3.2: expectation notation.
sub(" \\sup_{f\\in\\F}\\E_{\\mathcal A}[R_T(\\mathcal A,f)]\n \\ge\\E_z\\E_{\\mathcal A}[R_T(\\mathcal A,f_z)]",
    " \\sup_{f\\in\\F}\\E[R_T(\\mathcal A,f)]\n \\ge\\E_z\\E[R_T(\\mathcal A,f_z)]")

assert "V_T^{\\mathrm G}" not in t and "\\E_{\\mathcal A}" not in t
P.write_text(t, encoding="utf-8")
print("ok")
