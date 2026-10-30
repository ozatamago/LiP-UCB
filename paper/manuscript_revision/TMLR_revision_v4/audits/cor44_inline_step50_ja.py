"""v4 step 50 (Japanese): Corollary 4.4 with inline conditions; zeta is quantified before t.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub(r"""定理~\ref{thm:regret_bound_local_threshold_maintext}の条件で、$t\ge2$ の選択を
$x_t\in\argmax_{g\in\mathcal G}\ub_{t-1}(g)$ に置き換える。
有限集合 $\mathcal G\subset\X$ の被覆半径
\begin{equation*}
 \rho(\mathcal G)=\sup_{x\in\X}\min_{g\in\mathcal G}\norm{x-g}
\end{equation*}
が
\begin{equation}
 \rho(\mathcal G)\le\frac{\eps_M}{4L}\label{eq:grid_compatibility}
\end{equation}
を満たすなら、
定理~\ref{thm:regret_bound_local_threshold_maintext}と同じ次数の上界が、$d$ のみに依存する定数で成立する。
より一般に、すべての $t\ge2$ で
\begin{equation}
 \sup_{x\in\X}\ub_{t-1}(x)-\ub_{t-1}(x_t)\le\zeta,
 \qquad \zeta\le\eps_M/4
 \label{eq:approx-rule}
\end{equation}
を満たす選択則にも同じ結論が成立する。
""", r"""定理~\ref{thm:regret_bound_local_threshold_maintext}の条件で、$t\ge2$ の選択を、有限集合 $\mathcal G\subset\X$ 上の最大化 $x_t\in\argmax_{g\in\mathcal G}\ub_{t-1}(g)$ に置き換える。
$\mathcal G$ の被覆半径 $\rho(\mathcal G)=\sup_{x\in\X}\min_{g\in\mathcal G}\norm{x-g}$ が $\rho(\mathcal G)\le\eps_M/(4L)$ を満たすなら、定理~\ref{thm:regret_bound_local_threshold_maintext}と同じ次数の上界が、$d$ のみに依存する定数で成立する。
より一般に、ある $\zeta\le\eps_M/4$ について、すべての $t\ge2$ で $\sup_{x\in\X}\ub_{t-1}(x)-\ub_{t-1}(x_t)\le\zeta$ を満たす選択則にも同じ結論が成立する。
""")
sub("$t\\ge2$ に対して式\\eqref{eq:approx-rule}の最初の不等式が、ある固定した $\\zeta\\ge0$ で成立するとする。",
    "$t\\ge2$ に対して系~\\ref{cor:finite_grid_maximization}の近似条件 $\\sup_{x\\in\\X}\\ub_{t-1}(x)-\\ub_{t-1}(x_t)\\le\\zeta$ が、ある固定した $\\zeta\\ge0$ で成立するとする。")
sub("格子では式\\eqref{eq:grid_compatibility}から $\\zeta=L\\rho(\\mathcal G)\\le\\eps_M/4$",
    "格子では系~\\ref{cor:finite_grid_maximization}の被覆半径の条件から $\\zeta=L\\rho(\\mathcal G)\\le\\eps_M/4$")
sub("従って格子条件\\eqref{eq:grid_compatibility}は $Lh\\sqrt d\\le\\eps_M/2$ と同値である。",
    "従って系~\\ref{cor:finite_grid_maximization}の格子条件は $Lh\\sqrt d\\le\\eps_M/2$ と同値である。")
assert "eq:grid_compatibility" not in t and "eq:approx-rule" not in t
P.write_text(t, encoding="utf-8")
print("ok")
