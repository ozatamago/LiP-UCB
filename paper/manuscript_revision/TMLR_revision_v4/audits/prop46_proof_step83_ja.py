"""v4 step 83 (Japanese): proof of Proposition 4.6: redundant sentences before/after the proof removed (title
duplicate, informal overview duplicating the main-text sketch, trailing remark); vartheta, k, kappa inline;
"環境 f_0 と f_j"; max norm named. Displays otherwise unchanged.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("\\label{app:gaussian_lower_bound}\n\n本節では命題~\\ref{prop:gaussian_lower_bound}を証明する。\n", "\\label{app:gaussian_lower_bound}\n")
sub("\\begin{proof}[命題~\\ref{prop:gaussian_lower_bound}の証明]\n山の位置だけが異なる多数の候補関数を作る。\n"
    "零関数の下では、方策はすべての候補位置を頻繁には訪問できない。\n"
    "観測の分布が零関数の下の分布に十分近ければ、真の山の位置への訪問回数も増えず、累積リグレットが残る。\n"
    "以下、任意の方策 $\\mathcal A$ を固定する。\n\n",
    "\\begin{proof}[命題~\\ref{prop:gaussian_lower_bound}の証明]\n任意の方策 $\\mathcal A$ を固定する。\n")
sub("その中心を $\\xi_1,\\ldots,\\xi_J$ とし、開立方体 $\\mathcal Q_j",
    "その中心を $\\xi_1,\\ldots,\\xi_J$ とし、最大値ノルム $\\|\\cdot\\|_\\infty$ について開立方体 $\\mathcal Q_j")
sub("二つの環境で同じ方策を用いるので、", "環境 $f_0$ と $f_j$ で同じ方策を用いるので、")
sub(r"""\begin{equation*}
 \vartheta=\left(\frac{L^2T}{\sigma^2}\right)^{1/(d+2)},\qquad
 k=\max\{2,\lceil\vartheta\rceil\},\qquad
 \kappa=\min\{1,L/(2k)\}
\end{equation*}
とおく。""", "$\\vartheta=(L^2T/\\sigma^2)^{1/(d+2)}$、$k=\\max\\{2,\\lceil\\vartheta\\rceil\\}$、$\\kappa=\\min\\{1,L/(2k)\\}$ とおく。")
sub("\\end{proof}\nこの証明は、各方策について候補関数 $f_1,\\ldots,f_J$ の期待リグレットを平均する。\n"
    "したがって各方策に対して、下界を満たす $f_j$ が少なくとも一つ存在する。\n"
    "この関数は試行開始前に固定され、実現した内部乱数を見て選ばれるものではない。\n",
    "\\end{proof}\n")
P.write_text(t, encoding="utf-8")
print("ok")
