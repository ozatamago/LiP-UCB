"""v4 step 67 (Japanese): Lemma C.2 states the range of t, drops the repeated "良事象を使わない", and calls
U_{t,z,m} "伝播上界" as in the main text.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("仮定~\\ref{asm:lipschitz}の下で、$\\mathcal E_t$ 上では\n\\begin{equation}\n f(x)\\le\\ub_t(x)",
    "仮定~\\ref{asm:lipschitz}の下で、$0\\le t\\le T$ について、$\\mathcal E_t$ 上では\n\\begin{equation}\n f(x)\\le\\ub_t(x)")
sub("また、良事象とは無関係に $\\ub_t\\le\\ub_{t-1}$ であり、", "また、良事象とは無関係に、$t\\ge1$ で $\\ub_t\\le\\ub_{t-1}$ であり、")
sub("単調性は式\\eqref{eq:upper-envelope}の最小値が $\\ub_{t-1}$ 以下であることから従い、良事象を使わない。",
    "単調性は式\\eqref{eq:upper-envelope}の最小値が $\\ub_{t-1}$ 以下であることから従う。")
sub("各伝播錐と定数関数 $1$ は", "各伝播上界 $U_{t,z,m}$ と定数関数 $1$ は")
P.write_text(t, encoding="utf-8")
print("ok")
