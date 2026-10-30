"""v4 step 60 (Japanese): Appendix C.1 ordered by kind (generalized centers, good event, post-observation error,
scale constants); b_d moves to Lemma C.4; short formulas inline; the disclaimer on cell means is removed.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


start = "\\subsection{設定と記法}\n\\label{app:noisy_setup}\n"
end = "ここで $b_d$ は幾何項の係数である。\n"
assert t.count(start) == 1 and t.count(end) == 1
i = t.index(start)
j = t.index(end, i) + len(end)
t = t[:i] + start + r"""本付録では、仮定~\ref{ass:scale_depth}の中心集合の条件を一般化した $|\mathcal Z_m|\le C_{\mathcal Z}\Pack(\X,cr_m)$（$m=0,\dots,M$）の下で証明する。
ここで $C_{\mathcal Z}>0$ と $c\in(0,1]$ はスケールの添字とホライズンに依存しない定数であり、$c=C_{\mathcal Z}=1$ が同仮定の条件である。
立方格子では、間隔 $h=2r_m/\sqrt d$ の格子点が被覆を与え、格子点間の距離 $h$ は $r_m/\sqrt d$ より大きいので、$c=1/\sqrt d$、$C_{\mathcal Z}=1$ とできる。
以下では、定理~\ref{thm:regret_bound_local_threshold_maintext}の定数 $C_d$ を $d,c,C_{\mathcal Z}$ のみに依存する定数 $C_{d,c,C_{\mathcal Z}}$ に置き換えた形を示す。系~\ref{cor:finite_grid_maximization}、\ref{cor:fixed_positive_noise_rate}の定数も同様である。

セル統計と包絡線は節~\ref{sec:noisy_algorithm}のとおりとする。良事象を、時間一様なセル信頼事象
\[
\mathcal E_T\coloneqq\left\{\left|\hat\mu_s(z,m)-\bar f_s(z,m)\right|\le\gamma_s(z,m)\ \text{すべての }s\in[T]\text{ および }(z,m)\in\mathcal C_s\text{ に対して}\right\}
\]
とする。ここで $\bar f_s(z,m)\coloneqq N_s(z,m)^{-1}\sum_{i\le s:\,x_i\in C_m(z)}f(x_i)$ は、セルに入った観測点での $f$ の平均である。
$s\le t$ に制限した事象を $\mathcal E_t$ とし、$\mathcal E_0$ を全確率空間とすると、$\mathcal E_T\subseteq\mathcal E_t$ である。

観測後誤差を $\omega_t\coloneqq\ub_t(x_t)-f(x_t)$ とする。これは $Y_t$ を取り込んだ後の包絡線で測った誤差であり、$\mathcal E_T$ 上で非負である（補題~\ref{lem:validity_interval_tightening}）。

幾何誤差と統計誤差が釣り合う1ラウンドあたりの精度を $\eps_T^\star\coloneqq\max\{LT^{-1/d},(L^d\sigma^2/T)^{1/(d+2)}\}$ とし、$a_T\coloneqq\min\{1,\eps_T^\star\}$ とおく。仮定~\ref{ass:scale_depth}の深さは $M=\lceil\log_2(2/a_T)\rceil$ なので
\begin{equation}
 \frac{a_T}{4}<\eps_M\le\frac{a_T}{2}.
 \label{eq:depth-interval}
\end{equation}
""" + t[j:]

sub("したがって $b_d$ を式\\eqref{eq:base-constant}とすると、全次元で",
    "したがって $b_d=2$（$d=1$）、$b_d=5\\sqrt d$（$d\\ge2$）とおくと、全次元で")
sub("ここで $b_d$ は式\\eqref{eq:base-constant}である。", "$b_d$ は補題~\\ref{v3:lem-post-one}のとおりである。")
assert "eq:base-constant" not in t
P.write_text(t, encoding="utf-8")
print("ok")
