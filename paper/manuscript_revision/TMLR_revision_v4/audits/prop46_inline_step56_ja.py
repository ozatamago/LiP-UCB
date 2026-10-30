"""v4 step 56 (Japanese): Proposition 4.6 states the general lower bound inline; only the large-T bound is displayed.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub(r"""$d\ge1$、$L>0$、$\sigma>0$、整数 $T\ge1$ とする。このとき
\begin{equation}
 V_T(L,\sigma)\ge\frac1{16}\min\Bigl\{T,\;LT,\;L^{d/(d+2)}\sigma^{2/(d+2)}T^{(d+1)/(d+2)}\Bigr\}
 \label{eq:gaussian-lower}
\end{equation}
が成り立つ。特に $T\ge\sigma^2\max\{L^{-2},L^d\}$ ならば""",
    r"""$d\ge1$、$L>0$、$\sigma>0$、整数 $T\ge1$ とする。このとき $V_T(L,\sigma)\ge\frac1{16}\min\bigl\{T,LT,L^{d/(d+2)}\sigma^{2/(d+2)}T^{(d+1)/(d+2)}\bigr\}$ が成り立つ。特に $T\ge\sigma^2\max\{L^{-2},L^d\}$ ならば""")
sub("方策について下限を取れば式\\eqref{eq:gaussian-lower}を得る。",
    "方策について下限を取れば命題~\\ref{prop:gaussian_lower_bound}の第1の不等式を得る。")
assert "eq:gaussian-lower}" not in t
P.write_text(t, encoding="utf-8")
print("ok")
