"""v4 step 21 (Japanese): Proposition 3.2 states only the d-free two-sided bound.

The explicit-volume lower bound becomes an intermediate display of the appendix proof, the
special cases move to one sentence after the proposition, and V_d is defined where it is used.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def cut(start, end, new):
    global t
    assert t.count(start) == 1, ("start", start[:50], t.count(start))
    i = t.index(start)
    j = t.index(end, i) + len(end)
    t = t[:i] + new + t[j:]


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


# Statement and the paragraph after it.
cut("\\begin{proposition}\n\\label{v3:cor-minimax}\n", "固定した $d,L$ に対して、条件 $L\\le T^{1/d}/\\sqrt d$ は十分長いホライズンで成立する。\n",
    r"""\begin{proposition}
\label{v3:cor-minimax}
任意の $d\ge1$、$T\ge1$、$L>0$ について、節~\ref{sec:problem_setting}で定義した $V_T(L)$ は
\begin{equation}
 \frac{1}{4\sqrt{2\pi e}}\min\{T,\sqrt d\,LT^{(d-1)/d}\}
 \le V_T(L)\le3\min\{T,\sqrt d\,LT^{(d-1)/d}\}
 \label{eq:literature-lower}
\end{equation}
を満たす。
\end{proposition}
特に $0<L\le T^{1/d}/\sqrt d$ では $V_T(L)=\Theta(\sqrt d\,LT^{(d-1)/d})$ であり（$d=1$ では $\Theta(L)$）、隠れた定数は $d,L,T$ に依存しない。固定した $d,L$ に対して、この条件は十分長いホライズンで成立する。
""")

# Appendix proof: define V_d, number the explicit lower bound.
sub("\\begin{proof}[命題~\\ref{v3:cor-minimax}の証明]\n$\\rho=(2TV_d)^{-1/d}$",
    "\\begin{proof}[命題~\\ref{v3:cor-minimax}の証明]\n$V_d=\\pi^{d/2}/\\Gamma(d/2+1)$ を $\\mathbb R^d$ の単位球の体積とし、$\\rho=(2TV_d)^{-1/d}$")
sub(r""" \ge\frac T2\min\{1,L\rho\}
 =\frac12\min\bigl\{T,(2V_d)^{-1/d}LT^{(d-1)/d}\bigr\}.
\end{equation*}
任意の方策について成立するので、式\eqref{eq:direct-lower}の下界を得る。
""", r""" \ge\frac T2\min\{1,L\rho\}
 =\frac12\min\bigl\{T,(2V_d)^{-1/d}LT^{(d-1)/d}\bigr\}.
 \label{eq:direct-lower}
\end{equation}
右辺は方策に依存しないので、$V_T(L)$ も同じ下界を満たす。
""")
sub(r"""内部乱数の期待値を取ると
\begin{equation*}
 \sup_{f\in\F}""", r"""内部乱数の期待値を取ると
\begin{equation}
 \sup_{f\in\F}""")
sub("なので、\\eqref{eq:direct-lower}の下界は $\\frac{1}{4\\sqrt{2\\pi e}}\\min\\{T,\\sqrt d\\,LT^{(d-1)/d}\\}$ 以上である。\n",
    "なので、\\eqref{eq:direct-lower}の右辺は $\\frac{1}{4\\sqrt{2\\pi e}}\\min\\{T,\\sqrt d\\,LT^{(d-1)/d}\\}$ 以上であり、式\\eqref{eq:literature-lower}の下界を得る。\n")
cut("\\step{上界と特別な場合。}\n", "\\end{proof}\n",
    r"""\step{上界と特別な場合。}
定理~\ref{thm:regret_bound_d_geometric}と、値域 $[0,1]$ から従う $R_T\le T$ により、$R_T\le\min\{T,3\sqrt d\,LT^{(d-1)/d}\}\le3\min\{T,\sqrt d\,LT^{(d-1)/d}\}$ であり、式\eqref{eq:literature-lower}の上界を得る。
$0<L\le T^{1/d}/\sqrt d$ では両辺の最小値が $\sqrt d\,LT^{(d-1)/d}$ となる。
\end{proof}
""")

# Packing lemma uses V_d.
sub("\\begin{equation*}\n C_d^{\\mathrm{pack}}=\\frac{2^d(1+\\sqrt d)^d}{V_d}\n\\end{equation*}\nと置くと、",
    "$\\mathbb R^d$ の単位球の体積 $V_d=\\pi^{d/2}/\\Gamma(d/2+1)$ を用いて\n\\begin{equation*}\n C_d^{\\mathrm{pack}}=\\frac{2^d(1+\\sqrt d)^d}{V_d}\n\\end{equation*}\nと置くと、")

P.write_text(t, encoding="utf-8")
print("ok")
