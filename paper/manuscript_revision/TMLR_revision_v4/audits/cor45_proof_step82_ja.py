"""v4 step 82 (Japanese): proof of Corollary 4.5: first paragraph without repetition; disclaimer removed; "アルゴリズムを
delta = T^{-2} で実行する"; eq:lip-main-general cited instead of Theorem 4.3; trailing blank line removed.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


start = "\\begin{proof}[系~\\ref{cor:fixed_positive_noise_rate}の証明]\n"
end = "補題~\\ref{lem:clean_event_probability}より $\\Prob(\\mathcal E_T^c)\\le T^{-2}$ なので\n"
i = t.index(start)
j = t.index(end, i)
t = t[:i] + start + r"""$\sigma>0$ なので、幾何項と統計項の比は $(L/\sigma)^{2/(d+2)}\Lambda_T^{-1/(d+2)}T^{-2/(d(d+2))}$ である。これが1以下となるのは $T\ge(L/\sigma)^d\Lambda_T^{-d/2}$ のときであり、$\Lambda_T>1$ なので $T\ge(L/\sigma)^d$ で十分である。
このとき式\eqref{eq:lip-main-general}の右辺は統計項の $2C_{d,c,C_{\mathcal Z}}$ 倍以下であり、これが第1の主張である。「十分大きい $T$」の範囲は $L$ と $\sigma$ に依存するが、$O(\cdot)$ が隠す定数は $d,c,C_{\mathcal Z}$ のみに依存する。

アルゴリズムを $\delta=T^{-2}$ で実行する。良事象 $\mathcal E_T$ 上では式\eqref{eq:lip-main-general}の上界が成り立ち、全事象では式\eqref{eq:gap-cap}から従う自明な上界 $R_T\le T\min\{1,L\sqrt d\}$ が成り立つ。
""" + t[j:]
sub("のみに依存する定数倍以下となり、式\\eqref{eq:expected-bound}を得る。\n\n\\end{proof}",
    "のみに依存する定数倍以下となり、式\\eqref{eq:expected-bound}を得る。\n\\end{proof}")
P.write_text(t, encoding="utf-8")
print("ok")
