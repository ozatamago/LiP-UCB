"""v4 step 75 (Japanese): proof of Lemma C.6 with the time sets T_z instead of the counts a_z.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
start = "\\begin{proof}\n中心 $z$ に割り当てた回数を $a_z$ とすると"
assert t.count(start) == 1
i = t.index(start)
j = t.index("\\end{proof}\n", i) + len("\\end{proof}\n")
t = t[:i] + r"""\begin{proof}
各中心 $z\in\mathcal Z_m$ について、$z$ を割り当てた時刻の集合を $\mathcal T_z\coloneqq\{t\le T:z_t=z\}$ とする。各時刻にはちょうど一つの中心を割り当てるので、$\{\mathcal T_z\}_{z\in\mathcal Z_m}$ は $[T]$ の分割であり、$\sum_{z\in\mathcal Z_m}|\mathcal T_z|=T$ である。
$\mathcal T_z$ の $k$ 番目の時刻 $t$ では、$x_t$ を含めてセル $C_m(z)$ に $k$ 点以上が入っているので $N_t(z,m)\ge k$ であり、$\Lambda_t\le\Lambda_T$（$t\le T$）から $\gamma_t(z,m)\le\sigma\sqrt{2\Lambda_T/k}$ である。
したがって、$\sum_{k=1}^{a}k^{-1/2}\le2\sqrt a$ とCauchy--Schwarzの不等式から
\begin{equation*}
 \sum_{t=1}^{T}\gamma_t(z_t,m)
 =\sum_{z\in\mathcal Z_m}\sum_{t\in\mathcal T_z}\gamma_t(z,m)
 \le2\sigma\sqrt{2\Lambda_T}\sum_{z\in\mathcal Z_m}\sqrt{|\mathcal T_z|}
 \le2\sigma\sqrt{2\Lambda_T|\mathcal Z_m|T}.
\end{equation*}
\end{proof}
""" + t[j:]
P.write_text(t, encoding="utf-8")
print("ok")
