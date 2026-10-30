"""v4 step 63 (Japanese): the union-bound conclusion of Lemma C.1 is displayed (unnumbered).
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = "を用いると、$\\Prob(\\mathcal E_T^c)\\le S_M\\sum_{n\\ge1}6\\delta/(\\pi^2n^2S_M)=\\delta$ を得る。\n"
new = ("を用いると\n\\begin{equation*}\n \\Prob(\\mathcal E_T^c)\\le S_M\\sum_{n\\ge1}\\frac{6\\delta}{\\pi^2n^2S_M}=\\delta\n\\end{equation*}\nを得る。\n")
assert t.count(old) == 1
t = t.replace(old, new)
P.write_text(t, encoding="utf-8")
print("ok")
