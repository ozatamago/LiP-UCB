"""v4 step 28 (Japanese): proof of Proposition 3.2 shortened.

Same structure as the lower-bound proof of Malherbe & Vayatis (zero-function run, hidden peak,
indistinguishability); one-line facts are stated in one line and repeated claims are removed.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
s = "\\begin{proof}[命題~\\ref{v3:cor-minimax}の証明]\n"
assert t.count(s) == 1
i = t.index(s)
j = t.index("\\end{proof}\n", i) + len("\\end{proof}\n")
new = r"""\begin{proof}[命題~\ref{v3:cor-minimax}の証明]
$V_d=\pi^{d/2}/\Gamma(d/2+1)$ を $\mathbb R^d$ の単位球の体積とし、$\rho=(2TV_d)^{-1/d}$、$a=\min\{1,L\rho\}$ とおく。
各 $z\in\X$ について $f_z(x)=\pos{a-L\norm{x-z}}$ とすると、$f_z$ は距離関数と正部分の合成なので $L$-Lipschitzであり、$0\le f_z\le f_z(z)=a\le1$ から $f_z\in\F$ である。また $a/L\le\rho$ なので、$f_z$ は開球 $B(z,\rho)$ の外で0である。

任意の適応的乱択方策を取り、内部乱数を $u$ に固定する。すべての観測が0のときの評価点列を $x_1^0(u),\ldots,x_T^0(u)$ とし、$E(u)=\bigcup_{t\le T}B(x_t^0(u),\rho)$ とおく。
$z\notin E(u)$ なら $f_z$ はこれらの点で0なので、方策は $f_z$ の下でも同じ点列を選び、$R_T(\mathcal A,f_z;u)=Ta$ である。

中心 $z$ を方策の乱数と独立に $\X$ 上の一様分布から選ぶと、$\Vol(E(u))\le TV_d\rho^d=1/2$ から $\Pr(z\notin E(u))\ge1/2$ である。$u$ についても期待値を取ると
\begin{equation}
 \sup_{f\in\F}\E_{\mathcal A}[R_T(\mathcal A,f)]
 \ge\E_z\E_{\mathcal A}[R_T(\mathcal A,f_z)]
 \ge\frac{Ta}{2}
 =\frac12\min\bigl\{T,(2V_d)^{-1/d}LT^{(d-1)/d}\bigr\}
 \label{eq:direct-lower}
\end{equation}
であり、右辺は方策に依存しないので $V_T(L)$ も同じ下界を満たす。

$\Gamma(x+1)\ge(x/e)^x$ から $(2V_d)^{-1/d}=2^{-1/d}\Gamma(d/2+1)^{1/d}/\sqrt\pi\ge c\sqrt d$（$c=1/(2\sqrt{2\pi e})\le1$）である。これを式\eqref{eq:direct-lower}に代入し、$\min\{T,cv\}\ge c\min\{T,v\}$ を使うと式\eqref{eq:literature-lower}の下界を得る。
上界は、定理~\ref{thm:regret_bound_d_geometric}と $R_T\le T$ から $R_T\le\min\{T,3\sqrt d\,LT^{(d-1)/d}\}\le3\min\{T,\sqrt d\,LT^{(d-1)/d}\}$ として得る。
\end{proof}
"""
t = t[:i] + new + t[j:]
P.write_text(t, encoding="utf-8")
print("ok")
