"""v4 step 66 (Japanese): the conclusion of Lemma C.1 is displayed (unnumbered).
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = "任意の方策と、観測前に固定した任意の有限セル族について $\\Prob(\\mathcal E_T)\\ge1-\\delta$ である。\n"
new = "任意の方策と、観測前に固定した任意の有限セル族について\n\\begin{equation*}\n \\Prob(\\mathcal E_T)\\ge1-\\delta\n\\end{equation*}\nである。\n"
assert t.count(old) == 1
P.write_text(t.replace(old, new), encoding="utf-8")
print("ok")
