"""v4 step 40 (Japanese): eps_m and r_m inline in Assumption (scale depth).
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = r"""各\(m\in\{0,\dots,M\}\)について、二進幅とセル半径をそれぞれ
\[
\varepsilon_m\coloneqq2^{-m},
\qquad
r_m\coloneqq\frac{\varepsilon_m}{8L}
\]
と定義する。
"""
new = r"""各\(m\in\{0,\dots,M\}\)について、二進幅とセル半径をそれぞれ\(\varepsilon_m\coloneqq2^{-m}\)、\(r_m\coloneqq\varepsilon_m/(8L)\)と定義する。
"""
assert t.count(old) == 1
t = t.replace(old, new)
P.write_text(t, encoding="utf-8")
print("ok")
