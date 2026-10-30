"""v4 step 54 (Japanese): the \\norm macro drops the subscript 2 (Section 2 sets ||x|| = ||x||_2).
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = "\\newcommand{\\norm}[1]{\\left\\lVert #1\\right\\rVert_2}"
assert t.count(old) == 1
t = t.replace(old, "\\newcommand{\\norm}[1]{\\left\\lVert #1\\right\\rVert}")
P.write_text(t, encoding="utf-8")
print("ok")
