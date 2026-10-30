"""v4 step 64 (Japanese): Lemma C.2 rewritten (statement without the trivial bound <= 1 and without a numbered
display; one-sided chain in the proof; "伝播上界" as in the main text).
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
start = "\\begin{lemma}\n\\label{lem:validity_interval_tightening}\n"
i = t.index(start)
j = t.index("\\end{proof}\n", i) + len("\\end{proof}\n")
assert t.count(start) == 1 and "eq:validity" in t[i:j]
t = t[:i] + r"""\begin{lemma}
\label{lem:validity_interval_tightening}
仮定~\ref{asm:lipschitz}の下で、$0\le t\le T$ について、$\mathcal E_t$ 上ではすべての $x\in\X$ で $f(x)\le\ub_t(x)$ である。
また、良事象によらず、$t\ge1$ で $\ub_t\le\ub_{t-1}$ であり、各 $\ub_t$ は $L$-Lipschitzである。
\end{lemma}
\begin{proof}
活性セル $(z,m)\in\mathcal C_t$ を固定する。$x_s\in C_m(z)$ なら $\norm{x_s-z}\le r_m$ なので、仮定~\ref{asm:lipschitz}から $|\mu_t(z,m)-f(z)|\le Lr_m$ である。
したがって $\mathcal E_t$ 上では、任意の $x\in\X$ について
\begin{align*}
 f(x)&\le f(z)+L\norm{x-z}\le\mu_t(z,m)+Lr_m+L\norm{x-z}\\
 &\le\hat\mu_t(z,m)+\gamma_t(z,m)+Lr_m+L\norm{x-z}=U_{t,z,m}(x)
\end{align*}
であり、活性セルについて最小値を取っても成り立つ。
$\ub_0\equiv1\ge f$ であり、$\mathcal E_t\subseteq\mathcal E_{t-1}$ なので、帰納法の仮定 $f\le\ub_{t-1}$、$f\le1$ と上の不等式を式\eqref{eq:upper-envelope}に用いて第1の主張を得る。

単調性は、式\eqref{eq:upper-envelope}の最小値が $\ub_{t-1}$ 以下であることから従う。
各伝播上界 $U_{t,z,m}$ と定数関数 $1$ は $L$-Lipschitzであり、有限個の $L$-Lipschitz関数の最小値も $L$-Lipschitzなので、式\eqref{eq:upper-envelope}への帰納法で各 $\ub_t$ も $L$-Lipschitzである。
\end{proof}
""" + t[j:]
assert "eq:validity}" not in t and "伝播錐" not in t
P.write_text(t, encoding="utf-8")
print("ok")
