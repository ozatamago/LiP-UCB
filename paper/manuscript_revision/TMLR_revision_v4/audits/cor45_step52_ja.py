"""v4 step 52 (Japanese): Corollary 4.5 displays only the expected bound; the remark on "sufficiently large T"
moves into the proof in the appendix.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub(r"""$\delta\in(0,1)$ も $T$ と独立に固定すると、十分大きい $T$ では、少なくとも $1-\delta$ の確率で
\begin{equation}
 R_T=O\!\left(
 (L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right).
 \label{eq:positive-noise}
\end{equation}
さらに $\delta=T^{-2}$ とすると、十分大きい $T$ で
\begin{equation}
 \E[R_T]=O\!\left(
 (L^d\sigma^2\log T)^{1/(d+2)}T^{(d+1)/(d+2)}\right).
 \label{eq:expected-bound}
\end{equation}""",
    r"""$\delta\in(0,1)$ も $T$ と独立に固定すると、十分大きい $T$ では、少なくとも $1-\delta$ の確率で $R_T=O\bigl((L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\bigr)$ である。
さらに $\delta=T^{-2}$ とすると、十分大きい $T$ で
\begin{equation}
 \E[R_T]=O\!\left((L^d\sigma^2\log T)^{1/(d+2)}T^{(d+1)/(d+2)}\right).
 \label{eq:expected-bound}
\end{equation}""")
sub("証明は付録~\\ref{v3:proof-positive-noise}に示す。\n"
    "二つの式の隠れた定数は $d$ のみに依存するが、「十分大きい $T$」の閾値は固定した $L,\\sigma$ にも依存する。\n",
    "証明は付録~\\ref{v3:proof-positive-noise}に示す。\n")

# Appendix: proof of the corollary.
sub("であり、固定した $L,\\sigma,d$ に対して0に収束する。\n",
    "であり、固定した $L,\\sigma,d$ に対して0に収束する。\n"
    "幾何項が統計項以下となるのは $T\\ge(L/\\sigma)^d\\Lambda_T^{-d/2}$ のときであり、$\\Lambda_T>1$ なので $T\\ge(L/\\sigma)^d$ で十分である。"
    "したがって「十分大きい $T$」の範囲は $L$ と $\\sigma$ に依存するが、$O(\\cdot)$ が隠す定数は $d,c,C_{\\mathcal Z}$ のみに依存する。\n")
sub("この評価が式\\eqref{eq:positive-noise}である。", "この評価が系~\\ref{cor:fixed_positive_noise_rate}の第1の主張である。")
assert "eq:positive-noise" not in t
P.write_text(t, encoding="utf-8")
print("ok")
