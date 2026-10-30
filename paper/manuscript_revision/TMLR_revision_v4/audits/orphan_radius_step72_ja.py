"""v4 step 72 (Japanese): the leftover paragraph between Lemmas C.4 and C.5 (bound gamma_t <= sigma sqrt(2 Lambda_T/N_t)
and a disclaimer on monotonicity) is removed; the reason Lambda_t <= Lambda_T is given in the proof of Lemma C.6.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub(r"""$t\le T$ なので $\Lambda_t\le\Lambda_T$ であり、全ての活性セルについて
\begin{equation*}
 \gamma_t(z,m)\le\sigma\sqrt{2\Lambda_T/N_t(z,m)}.
\end{equation*}
ラウンド依存の $\gamma_t$ 自体は、セルを訪問しなければ増大し得るため、
無条件に $t$ について減少するとは述べない。
""", "")
sub("$\\gamma_t(z,m)\\le\\sigma\\sqrt{2\\Lambda_T/N_t(z,m)}$、$\\sum_{k=1}^{a}k^{-1/2}\\le2\\sqrt a$ およびCauchy--Schwarzの不等式から",
    "$\\Lambda_t\\le\\Lambda_T$（$t\\le T$）から $\\gamma_t(z,m)\\le\\sigma\\sqrt{2\\Lambda_T/N_t(z,m)}$ であり、これと $\\sum_{k=1}^{a}k^{-1/2}\\le2\\sqrt a$ およびCauchy--Schwarzの不等式から")
t = t.replace("\\end{proof}\n\n\n\\begin{lemma}\n\\label{v3:lem-post-cell}", "\\end{proof}\n\n\\begin{lemma}\n\\label{v3:lem-post-cell}")
P.write_text(t, encoding="utf-8")
print("ok")
