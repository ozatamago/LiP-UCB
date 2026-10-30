"""v4 step 23 (Japanese): the basic gap facts move from Lemma B.1 to Section 2.

The Lipschitz property and the bound 0 <= Delta <= min{1, L||x-x*||} <= min{1, L sqrt d} are stated
once where Delta is defined (eq:gap-cap); every use in Appendices B and C refers to that equation.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


# Section 2: state the facts where Delta is defined.
sub("\\(x\\in\\mathcal X\\)の最適性ギャップを\\(\\Delta(x)\\coloneqq f^\\star-f(x)\\)とし、\\(\\Delta_t\\coloneqq\\Delta(x_t)\\)と書く。\n",
    r"""\(x\in\mathcal X\)の最適性ギャップを\(\Delta(x)\coloneqq f^\star-f(x)\)とし、\(\Delta_t\coloneqq\Delta(x_t)\)と書く。
仮定~\ref{asm:lipschitz}、\(f(\mathcal X)\subseteq[0,1]\)、\(\Delta(x^\star)=0\)と\(\mathcal X\)の直径\(\sqrt d\)から、\(\Delta\)は\(L\)-Lipschitzであり、
\begin{equation}
0\le\Delta(x)\le\min\{1,L\|x-x^\star\|\}\le\min\{1,L\sqrt d\}\qquad(x\in\mathcal X)
\label{eq:gap-cap}
\end{equation}
を満たす。
""")

# Appendix B: delete Lemma B.1.
s = "\\begin{lemma}\n\\label{lem:gap-basic}\n"
e = "$\\Delta(x^\\star)=0$ と $\\diam(\\X)=\\sqrt d$ から直ちに従う。\n\\end{proof}\n\n"
assert t.count(s) == 1 and t.count(e) == 1
i = t.index(s); j = t.index(e) + len(e)
t = t[:i] + t[j:]

# Uses in Appendix B.
sub("隣接対の一方が $x^\\star$ なら他方のギャップは距離の $L$ 倍以下なので、",
    "隣接対の一方が $x^\\star$ なら式\\eqref{eq:gap-cap}から他方のギャップは距離の $L$ 倍以下なので、")

# Uses in Appendix C.
sub("補題~\\ref{v3:lem-gap-packing}を $\\mathcal I$ 上、$a_t=\\Delta_t,K=5$ として使うと",
    "式\\eqref{eq:gap-cap}から $\\Delta_t\\le L\\sqrt d$ なので、補題~\\ref{v3:lem-gap-packing}を $\\mathcal I$ 上、$a_t=\\Delta_t,K=5$ として使うと")
sub("自明な $R_T\\le L\\sqrt d\\,T$ から、", "式\\eqref{eq:gap-cap}から従う自明な $R_T\\le L\\sqrt d\\,T$ から、")
sub("全事象では補題~\\ref{lem:gap-basic}の自明な上界 $R_T\\le T\\min\\{1,L\\sqrt d\\}$ が成り立つ。",
    "全事象では式\\eqref{eq:gap-cap}から従う自明な上界 $R_T\\le T\\min\\{1,L\\sqrt d\\}$ が成り立つ。")
sub(" 0\\le q(x)\\le\\Delta(x)\\le L\\sqrt d.\n\\end{equation*}\n",
    " 0\\le q(x)\\le\\Delta(x)\\le L\\sqrt d.\n\\end{equation*}\n最後の不等式は式\\eqref{eq:gap-cap}による。\n")

P.write_text(t, encoding="utf-8")
print("ok")
