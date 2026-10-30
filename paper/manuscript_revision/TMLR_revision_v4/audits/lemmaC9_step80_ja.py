"""v4 step 80 (Japanese): Lemma C.9 rewritten (statement without the disclaimer, second claim under the conditions of
Proposition C.8; proof reduces to the proofs of Lemmas C.3 and C.4 with Delta replaced by q; sentences completed).
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
start = "\\begin{lemma}\n\\label{v3:lem-approx}\n"
i = t.index(start)
j = t.index("\\end{proof}\n", i) + len("\\end{proof}\n")
old = t[i:j]
chain_s = old.index("\\begin{align*}")
chain_e = old.index("\\end{align*}") + len("\\end{align*}")
chain = old[chain_s:chain_e]
assert "\\ub_{j-1}(x_j)+\\zeta" in chain
t = t[:i] + r"""\begin{lemma}
\label{v3:lem-approx}
補題~\ref{v3:lem-post-reduction}の包絡線の条件を仮定し、$t\ge2$ で系~\ref{cor:finite_grid_maximization}の近似条件 $\sup_{x\in\X}\ub_{t-1}(x)-\ub_{t-1}(x_t)\le\zeta$ が、ある固定した $\zeta\ge0$ で成立するとする。このとき
\begin{equation*}
 R_T\le b_dLT^{(d-1)/d}+2\sum_{t=1}^{T}\omega_t+T\zeta.
\end{equation*}
さらに命題~\ref{v3:prop-single-scale}の条件の下では、任意のスケール $m\in\{0,\dots,M\}$ について
\begin{equation}
 R_T\le b_dLT^{(d-1)/d}+\eps_mT+8\sigma\sqrt{2\Lambda_T|\mathcal Z_m|T}+T\zeta.
 \label{eq:approx-scale}
\end{equation}
\end{lemma}
\begin{proof}
$i<j$ とする。妥当性、近似条件、時間についての単調性、空間についてのLipschitz性を用いると、補題~\ref{v3:lem-post-reduction}の証明の連鎖は
""" + chain + r"""
に変わり、$\Delta_i-\zeta\le\omega_i+L\norm{x_j-x_i}$ である。
補正したギャップ関数を $q(x)=(\Delta(x)-\zeta)_+$、$q_t=q(x_t)$ とする。正部分を取る写像は1-Lipschitzであり、$\Delta$ は $L$-Lipschitzなので、式\eqref{eq:gap-cap}とあわせて
\begin{equation*}
 |q(x)-q(y)|\le L\norm{x-y},\qquad
 0\le q(x)\le\Delta(x)\le\min\{L\sqrt d,\,L\norm{x-x^\star}\}
\end{equation*}
である。また $\omega_i\ge0$ から、$i<j$ に対して
\begin{equation}
 q_i\le\omega_i+L\norm{x_j-x_i}.
 \label{eq:approx-corrected}
\end{equation}
したがって $q$ は、補題~\ref{v3:lem-post-reduction}、\ref{v3:lem-post-one}の証明で $\Delta$ が用いた性質を満たす。両証明で式\eqref{eq:post-past-gap}を式\eqref{eq:approx-corrected}に、$\Delta_t$ を $q_t$ に置き換えると、$\sum_tq_t\le b_dLT^{(d-1)/d}+2\sum_t\omega_t$ を得る。全ての $t$ で $\Delta_t\le q_t+\zeta$ なので、第1の主張が従う。
第2の主張は、補題~\ref{v3:lem-post-cell}、\ref{v3:lem-radius-sum}が選択則に依存しないので、命題~\ref{v3:prop-single-scale}と同じ総和により得る。
\end{proof}
""" + t[j:]
P.write_text(t, encoding="utf-8")
print("ok")
