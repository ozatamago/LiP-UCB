"""v4 step 71 (Japanese): proof of Lemma C.4 with the reasons stated, terms as in the proof of Theorem 3.1,
and the conclusion 2R_T <= 4L + 4 sum omega_t displayed.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
start = "\\begin{proof}\n式\\eqref{eq:post-past-gap}と $\\Delta_j\\le\\Delta_i+L|x_j-x_i|$ より"
assert t.count(start) == 1
i = t.index(start)
j = t.index("\\end{proof}\n", i) + len("\\end{proof}\n")
t = t[:i] + r"""\begin{proof}
式\eqref{eq:post-past-gap}と、$\Delta$ の $L$-Lipschitz性（節~\ref{sec:problem_setting}）から従う $\Delta_j\le\Delta_i+L|x_j-x_i|$ より、$i<j$ について
\begin{equation}
 \Delta_i+\Delta_j\le2\omega_i+3L|x_i-x_j|.
 \label{eq:post-pair-one}
\end{equation}
定理~\ref{thm:regret_bound_d_geometric}の証明と同じく、$T$ 個の評価点と解析用の $x^\star$ を座標順に並べ、隣接する対ごとに足す。
隣接する二つの評価点には式\eqref{eq:post-pair-one}を使う。一方が $x^\star$ なら、式\eqref{eq:gap-cap}から他方のギャップは距離の $L$ 倍以下であり、誤差項は現れない。
各評価点は高々二つの隣接対に含まれ、先に評価された側である場合だけ $2\omega_t$ を数えるので、誤差項の総和は高々 $4\sum_t\omega_t$ である。
したがって、定理~\ref{thm:regret_bound_d_geometric}の証明の評価は
\begin{equation*}
 2R_T\le4L+4\sum_{t=1}^{T}\omega_t
\end{equation*}
に変わり、両辺を2で割れば主張を得る。
\end{proof}
""" + t[j:]
P.write_text(t, encoding="utf-8")
print("ok")
