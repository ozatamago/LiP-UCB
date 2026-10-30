"""v4 step 70 (Japanese): undo step 69; the line Delta_i <= 2L||x_j - x_i|| is restored in Lemma C.3.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = "             <\\Delta_i/2+L\\norm{x_j-x_i},\\\\\n \\Delta_j&\\le\\Delta_i+L\\norm{x_j-x_i}\\le3L\\norm{x_j-x_i}.\n"
new = ("             <\\Delta_i/2+L\\norm{x_j-x_i},\\\\\n \\Delta_i&\\le2L\\norm{x_j-x_i},\\\\\n"
       " \\Delta_j&\\le\\Delta_i+L\\norm{x_j-x_i}\\le3L\\norm{x_j-x_i}.\n")
assert t.count(old) == 1
P.write_text(t.replace(old, new), encoding="utf-8")
print("ok")
