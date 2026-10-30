"""v4 step 36 (Japanese): the numbered display in 4.1 is the cell statistics (hat mu_t, gamma_t);
S_M and Lambda_t are defined inline. References are updated to the confidence radius.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub(r"""目標失敗確率\(\delta\in(0,1)\)を固定し、
\begin{equation}
\label{eq:confidence-allocation}
S_M\coloneqq\sum_{m=0}^{M}|\mathcal Z_m|,
\qquad
\Lambda_t\coloneqq\log\frac{\pi^2t^2S_M}{3\delta}
\end{equation}
と定義する。
各セルについて、訪問回数を\(N_t(z,m)\coloneqq\sum_{s=1}^t\mathbf 1\{x_s\in C_m(z)\}\)と定義する。\(N_t(z,m)\ge1\)のとき、標本平均と信頼半径を\(\hat\mu_t(z,m)\coloneqq N_t(z,m)^{-1}\sum_{s=1}^tY_s\mathbf 1\{x_s\in C_m(z)\}\)、\(\gamma_t(z,m)\coloneqq\sigma\sqrt{2\Lambda_t/N_t(z,m)}\)と定義する。また、""",
    r"""目標失敗確率\(\delta\in(0,1)\)を固定し、セルの総数を\(S_M\coloneqq\sum_{m=0}^{M}|\mathcal Z_m|\)、対数因子を\(\Lambda_t\coloneqq\log\bigl(\pi^2t^2S_M/(3\delta)\bigr)\)とおく。
各セルについて、訪問回数を\(N_t(z,m)\coloneqq\sum_{s=1}^t\mathbf 1\{x_s\in C_m(z)\}\)と定義する。\(N_t(z,m)\ge1\)のとき、標本平均と信頼半径を
\begin{equation}
\hat\mu_t(z,m)\coloneqq\frac{1}{N_t(z,m)}\sum_{s=1}^tY_s\mathbf 1\{x_s\in C_m(z)\},
\qquad
\gamma_t(z,m)\coloneqq\sigma\sqrt{\frac{2\Lambda_t}{N_t(z,m)}}
\label{eq:cell-statistics}
\end{equation}
と定義する。また、""")
sub("ここで $\\Lambda_T$ は式\\eqref{eq:confidence-allocation}の $\\Lambda_t$ で $t=T$ としたものであり",
    "ここで $\\Lambda_T$ は、式\\eqref{eq:cell-statistics}の信頼半径に現れる $\\Lambda_t$ で $t=T$ としたものであり")
sub("式\\eqref{eq:confidence-allocation}で $t=T$ とした $\\Lambda_T$",
    "式\\eqref{eq:cell-statistics}の信頼半径に現れる $\\Lambda_t$ で $t=T$ とした $\\Lambda_T$")
sub("式\\eqref{eq:confidence-allocation}の $\\Lambda_t$ による信頼半径を用いると",
    "式\\eqref{eq:cell-statistics}の信頼半径を用いると")
assert "confidence-allocation" not in t
P.write_text(t, encoding="utf-8")
print("ok")
