"""v4 step 39 (Japanese): Assumption (scale depth) displays M; eps_T^star is inline with its meaning.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = r"""\(d\ge1\)、\(L>0\)、\(\sigma\ge0\)、\(T\ge2\)とし、
\[
\eps_T^\star
\coloneqq
\max\left\{
L T^{-1/d},
\left(\frac{L^d\sigma^2}{T}\right)^{1/(d+2)}
\right\}.
\]
アルゴリズムはスケール深さ\(M\coloneqq\lceil\log_2(2/\min\{1,\eps_T^\star\})\rceil\)を用いる。
"""
new = r"""\(d\ge1\)、\(L>0\)、\(\sigma\ge0\)、\(T\ge2\)とし、\(\eps_T^\star\coloneqq\max\bigl\{LT^{-1/d},(L^d\sigma^2/T)^{1/(d+2)}\bigr\}\)とおく。
\(\eps_T^\star\)は幾何誤差と統計誤差が釣り合う1ラウンドあたりの精度であり、\(T\eps_T^\star\)は定理~\ref{thm:regret_bound_local_threshold_maintext}の上界から対数因子を除いたものと同じ次数である。
アルゴリズムはスケール深さ
\[
M\coloneqq\left\lceil\log_2\frac{2}{\min\{1,\eps_T^\star\}}\right\rceil
\]
を用いる。
"""
assert t.count(old) == 1
t = t.replace(old, new)
P.write_text(t, encoding="utf-8")
print("ok")
