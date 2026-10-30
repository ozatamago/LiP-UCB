"""v4 step 41 (Japanese): packing number defined in the notation paragraph of Section 2;
Assumption (scale depth) writes M explicitly and eps_T^star moves to Appendix C.2.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


# Section 2 notation.
sub("\\(\\log\\)は自然対数、\\(\\log_2\\)は底を2とする対数を表す。\n",
    "\\(\\log\\)は自然対数、\\(\\log_2\\)は底を2とする対数を表す。\n"
    "\\(A\\subseteq\\mathbb R^d\\)と\\(r>0\\)に対し、充填数\\(\\mathrm{Pack}(A,r)\\)を、すべての相異なる\\(x,y\\in S\\)に対して"
    "\\(\\|x-y\\|>r\\)を満たす部分集合\\(S\\subseteq A\\)の最大濃度とする。\n")

# Assumption: explicit M, no eps_T^star.
sub(r"""\(d\ge1\)、\(L>0\)、\(\sigma\ge0\)、\(T\ge2\)とし、\(\eps_T^\star\coloneqq\max\bigl\{LT^{-1/d},(L^d\sigma^2/T)^{1/(d+2)}\bigr\}\)とおく。
\(\eps_T^\star\)は幾何誤差と統計誤差が釣り合う1ラウンドあたりの精度であり、\(T\eps_T^\star\)は定理~\ref{thm:regret_bound_local_threshold_maintext}の上界から対数因子を除いたものと同じ次数である。
アルゴリズムはスケール深さ
\[
M\coloneqq\left\lceil\log_2\frac{2}{\min\{1,\eps_T^\star\}}\right\rceil
\]
を用いる。""",
    r"""\(d\ge1\)、\(L>0\)、\(\sigma\ge0\)、\(T\ge2\)とし、アルゴリズムはスケール深さ
\[
M\coloneqq\left\lceil\log_2\frac{2}{\min\bigl\{1,\max\bigl\{LT^{-1/d},(L^d\sigma^2/T)^{1/(d+2)}\bigr\}\bigr\}}\right\rceil
\]
を用いる。""")

# Definition environment removed.
sub(r"""各スケールのセル数を抑えるために、次の充填数を用いる。

\begin{definition}[充填数]
\label{def:packing_number}
\(A\subseteq\mathbb R^d\)と\(r>0\)に対し、\(\mathrm{Pack}(A,r)\)を、すべての相異なる\(x,y\in S\)に対して\(\|x-y\|>r\)を満たす部分集合\(S\subseteq A\)の最大濃度とする。
\end{definition}
""", "")
sub("定義~\\ref{def:packing_number}の充填数について、", "節~\\ref{sec:problem_setting}の充填数について、")

# Appendix C.2: eps_T^star and a_T.
sub("$a_T\\coloneqq\\min\\{1,\\eps_T^\\star\\}$ とおくと $M=\\lceil\\log_2(2/a_T)\\rceil$ なので\n",
    "幾何誤差と統計誤差が釣り合う1ラウンドあたりの精度を\n"
    "\\begin{equation*}\n \\eps_T^\\star\\coloneqq\\max\\left\\{LT^{-1/d},\\left(\\frac{L^d\\sigma^2}{T}\\right)^{1/(d+2)}\\right\\}\n\\end{equation*}\n"
    "とし、$a_T\\coloneqq\\min\\{1,\\eps_T^\\star\\}$ とおく。仮定~\\ref{ass:scale_depth}の深さは $M=\\lceil\\log_2(2/a_T)\\rceil$ なので\n")

assert "def:packing_number" not in t
P.write_text(t, encoding="utf-8")
print("ok")
