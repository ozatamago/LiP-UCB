"""v4 step 61 (Japanese): omega_t displayed in C.1 and the depth inequality inline; Lemma C.1 rewritten
(one-sentence statement for any policy; Lambda_n instead of delta^vis; one display; sigma = 0 first).
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


# C.1: omega_t displayed, depth inequality inline.
sub("観測後誤差を $\\omega_t\\coloneqq\\ub_t(x_t)-f(x_t)$ とする。",
    "観測後誤差を\n\\begin{equation*}\n \\omega_t\\coloneqq\\ub_t(x_t)-f(x_t)\\qquad(1\\le t\\le T)\n\\end{equation*}\nとする。")
sub(r"""仮定~\ref{ass:scale_depth}の深さは $M=\lceil\log_2(2/a_T)\rceil$ なので
\begin{equation}
 \frac{a_T}{4}<\eps_M\le\frac{a_T}{2}.
 \label{eq:depth-interval}
\end{equation}
""", "仮定~\\ref{ass:scale_depth}の深さは $M=\\lceil\\log_2(2/a_T)\\rceil$ なので、$a_T/4<\\eps_M\\le a_T/2$ である。\n")
sub("\\eqref{eq:depth-interval}から $\\eps_M\\le\\eps_T^\\star/2$ である。", "$\\eps_M\\le a_T/2$ から $\\eps_M\\le\\eps_T^\\star/2$ である。")
sub("これと\\eqref{eq:depth-interval}、$\\Lambda_T>1$ から", "これと $\\eps_M\\le a_T/2$、$\\Lambda_T>1$ から")

# Lemma C.1.
start = "\\begin{lemma}\n\\label{lem:clean_event_probability}\n"
i = t.index(start)
j = t.index("\\end{proof}\n", i) + len("\\end{proof}\n")
old = t[i:j]
assert "delta^{\\mathrm{vis}}" in old and old.count("\\begin{proof}") == 1
t = t[:i] + r"""\begin{lemma}
\label{lem:clean_event_probability}
仮定~\ref{ass:conditional_subgaussian_noise}の下で、任意の方策と、観測前に固定した任意の有限セル族について $\Prob(\mathcal E_T)\ge1-\delta$ である。
\end{lemma}
\begin{proof}
$\sigma=0$ では、仮定~\ref{ass:conditional_subgaussian_noise}と条件付きJensenの不等式から $\eta_t=0$ がほとんど確実に成り立ち、$\hat\mu_t=\bar f_t$ となるので主張は自明である。以下 $\sigma>0$ とする。

セル $(z,m)$ を固定し、$I_t=\ind\{x_t\in C_m(z)\}$、$W_t=\sum_{s\le t}I_s\eta_s$、$N_t=\sum_{s\le t}I_s$ とする。
$I_t$ は $\mathcal F_{t-1}$-可測なので、仮定~\ref{ass:conditional_subgaussian_noise}から、任意の $\lambda\in\R$ について $Q_t(\lambda)=\exp(\lambda W_t-\lambda^2\sigma^2N_t/2)$ は $Q_0=1$ の非負優マルチンゲールである。
$n$ 回目の訪問時刻 $\tau_n=\inf\{t\ge1:N_t=n\}$（到達しなければ $\infty$）は停止時刻なので、任意停止定理から $\E[Q_{\tau_n\wedge T}(\lambda)]\le1$ である。
$\{\tau_n\le T,\ W_{\tau_n}\ge a\}$ 上では $Q_{\tau_n\wedge T}(\lambda)\ge e^{\lambda a-\lambda^2\sigma^2n/2}$ なので、Markovの不等式で $\lambda=a/(n\sigma^2)$、$a=\sigma\sqrt{2n\Lambda_n}$ とし、$-\eta_t$ にも同じ議論を使うと
\begin{equation}
 \Prob\left(\tau_n\le T,\ \frac{|W_{\tau_n}|}{n}>\sigma\sqrt{\frac{2\Lambda_n}{n}}\right)\le2e^{-\Lambda_n}=\frac{6\delta}{\pi^2n^2S_M}
 \label{eq:visit-tail}
\end{equation}
を得る。ここで $\Lambda_n$ は $\Lambda_t$ の $t$ を $n$ に置き換えたものである。

$N_t(z,m)=n\ge1$ なら、$\tau_n\le t$ でそれ以降 $t$ まで追加訪問はないので、$\hat\mu_t(z,m)-\bar f_t(z,m)=W_{\tau_n}/n$ である。$n\le t$ より $\Lambda_n\le\Lambda_t$ なので、$\gamma_t(z,m)$ は式\eqref{eq:visit-tail}の半径以上である。
全セルと $n\le T$ について和集合上界を取り、$\sum_{n\ge1}n^{-2}=\pi^2/6$ を用いると、$\Prob(\mathcal E_T^c)\le S_M\sum_{n\ge1}6\delta/(\pi^2n^2S_M)=\delta$ を得る。
\end{proof}
""" + t[j:]
assert "eq:depth-interval" not in t and "delta^{\\mathrm{vis}}" not in t
P.write_text(t, encoding="utf-8")
print("ok")
