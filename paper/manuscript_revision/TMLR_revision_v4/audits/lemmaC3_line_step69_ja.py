"""v4 step 69 (Japanese): Lemma C.3 drops the intermediate line Delta_i <= 2L||x_j - x_i|| from the three-line step.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = " \\Delta_i&\\le2L\\norm{x_j-x_i},\\\\\n"
assert t.count(old) == 1
P.write_text(t.replace(old, ""), encoding="utf-8")
print("ok")
