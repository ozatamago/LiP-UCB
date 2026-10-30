"""v4 step 77 (Japanese): Proposition C.8 (premise "仮定2.1の下で、r_m = eps_m/(8L)"; disclaimers removed; reason for the
last equality; grouping bracket [ ] → ( ) in the proof).
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("仮定~\\ref{asm:lipschitz}、\\ref{ass:conditional_subgaussian_noise}の下で、各スケールが被覆であり、$r_m=\\eps_m/(8L)$ とする。\n"
    "良事象 $\\mathcal E_T$ 上で厳密最大化を行えば、全てのスケール $m\\in\\{0,\\dots,M\\}$ について\n",
    "仮定~\\ref{asm:lipschitz}の下で、$r_m=\\eps_m/(8L)$ とする。良事象 $\\mathcal E_T$ 上で厳密最大化を行えば、全てのスケール $m\\in\\{0,\\dots,M\\}$ について\n")
sub("       +8\\sigma\\sqrt{2\\Lambda_T|\\mathcal Z_m|T}.\n\\end{equation*}\n$b_d$ は補題~\\ref{v3:lem-post-one}のとおりである。\n"
    "この命題は、スケールを一つだけ使う別アルゴリズムの解析ではない。\n全スケールを使う元の実行を、任意の一スケールで上から評価している。\n",
    "       +8\\sigma\\sqrt{2\\Lambda_T|\\mathcal Z_m|T}\n\\end{equation*}\nである。ここで $b_d$ は補題~\\ref{v3:lem-post-one}のとおりである。\n")
sub("\\ref{v3:lem-radius-sum}を順に使うと\n", "\\ref{v3:lem-radius-sum}を順に使い、最後に $8Lr_m=\\eps_m$ を用いると\n")
sub("        [4Lr_m+2\\gamma_t(z_t,m)]\\\\", "        (4Lr_m+2\\gamma_t(z_t,m))\\\\")
sub("\\end{align*}\n初回の観測後にもセルが活性であるため、$t=1$ を除く必要はない。\n\\end{proof}", "\\end{align*}\n\\end{proof}")
P.write_text(t, encoding="utf-8")
print("ok")
