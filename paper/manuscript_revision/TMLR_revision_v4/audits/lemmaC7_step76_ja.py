"""v4 step 76 (Japanese): Lemma C.7 states the packing bound in one line and includes the cell counts
(eq:cell-bound, eq:total-cells), which were stated in the text after the lemma; short definitions inline;
redundant sentences removed.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
start = "\\begin{lemma}\n\\label{lem:cube_packing_bound}\n"
end = "この評価には、上の充填上界を用いた。\n"
assert t.count(start) == 1 and t.count(end) == 1
i = t.index(start)
j = t.index(end, i) + len(end)
assert "\\begin{proposition}" not in t[i:j]
t = t[:i] + r"""\begin{lemma}
\label{lem:cube_packing_bound}
$V_d=\pi^{d/2}/\Gamma(d/2+1)$ を $\mathbb R^d$ の単位球の体積とし、$C_d^{\mathrm{pack}}\coloneqq2^d(1+\sqrt d)^d/V_d$ とおく。節~\ref{sec:problem_setting}の充填数について、全ての $r>0$ で
\begin{equation*}
 \Pack([0,1]^d,r)\le1+C_d^{\mathrm{pack}}r^{-d}.
\end{equation*}
したがって、付録~\ref{app:noisy_setup}の一般化した条件の下で $K_{\mathrm{cov}}\coloneqq\max\{1,C_{\mathcal Z}\max\{1,C_d^{\mathrm{pack}}(8/c)^d\}\}$ とおくと、各スケール $m\in\{0,\dots,M\}$ で
\begin{equation}
 |\mathcal Z_m|\le K_{\mathrm{cov}}\left(1+\left(\frac{L}{\eps_m}\right)^d\right)
 \label{eq:cell-bound}
\end{equation}
であり、セルの総数は
\begin{equation}
 S_M\le C_{\mathcal Z}(M+1)\left(1+C_d^{\mathrm{pack}}\left(\frac{32L}{ca_T}\right)^d\right)
 \label{eq:total-cells}
\end{equation}
を満たす。
\end{lemma}
\begin{proof}
相異なる点間距離が $r$ より大きい集合 $S$ の各点に半径 $r/2$ の開球を置くと、球は互いに交わらず $[-r/2,1+r/2]^d$ に入るので
\begin{equation*}
 |S|V_d(r/2)^d\le(1+r)^d.
\end{equation*}
$r\le\sqrt d$ なら $(1+r)^d\le(1+\sqrt d)^d$ から $|S|\le C_d^{\mathrm{pack}}r^{-d}$ であり、$r>\sqrt d=\diam(\X)$ なら二点を置けないので $|S|\le1$ である。$S$ について上限を取ると第1の主張を得る。

一般化した条件と $r_m=\eps_m/(8L)$ から $|\mathcal Z_m|\le C_{\mathcal Z}(1+C_d^{\mathrm{pack}}(8L/(c\eps_m))^d)$ であり、これは式\eqref{eq:cell-bound}の右辺以下である。この $1+$ を残すことで、$L$ が小さくセル半径が領域直径を超える場合も、同じ式で扱える。
また、$r_m$ は $m$ について減少し、$\eps_M>a_T/4$ から $cr_m\ge cr_M>ca_T/(32L)$ なので、各 $m$ で $|\mathcal Z_m|\le C_{\mathcal Z}(1+C_d^{\mathrm{pack}}(32L/(ca_T))^d)$ である。$M+1$ 個のスケールについて足すと、式\eqref{eq:total-cells}を得る。
\end{proof}
""" + t[j:]
P.write_text(t, encoding="utf-8")
print("ok")
