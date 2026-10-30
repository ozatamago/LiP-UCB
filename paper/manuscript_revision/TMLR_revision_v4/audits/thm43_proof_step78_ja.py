"""v4 step 78 (Japanese): proof of Theorem 4.3: paragraph lead phrases (replacing the removed step headings),
two redundant sentences and the term-name reminder removed, the last case made explicit. Displays unchanged.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("補題~\\ref{lem:clean_event_probability}より $\\Prob(\\mathcal E_T)\\ge1-\\delta$。以下では $\\mathcal E_T$ 上で決定的に評価する。\n"
    "節~\\ref{sec:noisy_regret_analysis}のとおり、式\\eqref{eq:lip-main}の右辺の第1項を幾何項、第2項を統計項と呼ぶ。\n",
    "補題~\\ref{lem:clean_event_probability}より $\\Prob(\\mathcal E_T)\\ge1-\\delta$ である。以下では $\\mathcal E_T$ 上で決定的に評価する。\n")
sub("\n$\\Lambda_T>1$ は $T\\ge2,S_M\\ge1,\\delta<1$ から従う。\n",
    "\nまず、粗い場合を扱う。$\\Lambda_T>1$ は $T\\ge2,S_M\\ge1,\\delta<1$ から従う。\n")
sub("\n二つの条件\n\\begin{equation}\n \\eps_m\\ge LT^{-1/d}",
    "\n次に、解析で用いるスケールを選ぶ。二つの条件\n\\begin{equation}\n \\eps_m\\ge LT^{-1/d}")
sub("すなわち、必要なスケールは既に保持されている。\n$\\Lambda_T$ を使って $M$ を再定義してはいない。\n", "")
sub("\n式\\eqref{eq:scale-selection}と $\\max\\{a,b\\}\\le a+b$ から\n",
    "\nこのスケールで、近似誤差と統計誤差を評価する。式\\eqref{eq:scale-selection}と $\\max\\{a,b\\}\\le a+b$ から\n")
sub("$\\sigma\\sqrt{\\Lambda_TT}>LT$ なら同じ比較から統計項は $LT$ を超えるので、",
    "$\\sigma\\sqrt{\\Lambda_TT}>LT$ なら、$\\sigma^2\\Lambda_TT>(LT)^2$ から統計項の $d+2$ 乗 $(LT)^d\\sigma^2\\Lambda_TT$ は $(LT)^{d+2}$ を超え、統計項は $LT$ を超えるので、")
P.write_text(t, encoding="utf-8")
print("ok")
