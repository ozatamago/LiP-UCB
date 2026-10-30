"""v4 step 53 (Japanese): proof sketch of Theorem 4.3 moved right after the theorem and rewritten around the
loosened two-point inequality of Theorem 3.1.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


old_sketch = r"""
\noindent\textbf{証明の概略.}
良事象上では、上側包絡線は真の関数を上から抑え、時間について単調非増加であり、空間について $L$-Lipschitzである。
観測後誤差 $\omega_t=\overline f_t(x_t)-f(x_t)$ を用いると、
リグレットは幾何項と $2\sum_t\omega_t$ の和で抑えられる（補題~\ref{v3:lem-post-reduction}、\ref{v3:lem-post-one}）。
各 $\omega_t$ を、観測点を含むセルの半径と観測後の信頼半径で評価し、訪問回数について和を取る。
その結果、元の多重スケール方策のリグレットを任意の保持スケールで評価できる（命題~\ref{v3:prop-single-scale}）。
保持スケールの中で空間近似誤差と統計誤差を釣り合わせることで、定理~\ref{thm:regret_bound_local_threshold_maintext}を得る。
"""
sub(old_sketch, "\n")

new_sketch = r"""
\noindent\textbf{証明の概略.}
全てのセルと時刻で標本平均が信頼半径の範囲に入る良事象は確率 $1-\delta$ 以上で起こり、その上で上側包絡線は $f$ を上から抑え、時間について単調非増加であり、$L$-Lipschitzである。
観測後誤差 $\omega_t=\ub_t(x_t)-f(x_t)$ を用いると、任意の $i<j$ について $\Delta_i\le\omega_i+L\norm{x_j-x_i}$ が成り立つ。これは式\eqref{eq:ps-pair}が $\omega_i$ だけ緩んだ形なので、$\Delta_t>2\omega_t$ となる時刻には定理~\ref{thm:regret_bound_d_geometric}と同じ充填の議論が使え、リグレットは幾何項と $2\sum_t\omega_t$ の和で抑えられる（補題~\ref{v3:lem-post-reduction}、\ref{v3:lem-post-one}）。
任意のスケール $m$ で、$\omega_t$ は $x_t$ を含むセルの半径と信頼半径で抑えられ（補題~\ref{v3:lem-post-cell}）、信頼半径の和は訪問回数について和を取ると $\sigma\sqrt{\Lambda_T|\mathcal Z_m|T}$ の定数倍以下になる（補題~\ref{v3:lem-radius-sum}）。
近似誤差 $\varepsilon_mT$ と統計誤差が釣り合うスケールを解析上選ぶと、定理~\ref{thm:regret_bound_local_threshold_maintext}を得る。
"""
sub("定数の明示式は式~\\eqref{eq:explicit-main-constant}に示すが、最適化はしていない。\n",
    "定数の明示式は式~\\eqref{eq:explicit-main-constant}に示すが、最適化はしていない。\n" + new_sketch)
P.write_text(t, encoding="utf-8")
print("ok")
