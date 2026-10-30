"""v4 step 58 (Japanese): shorter premise of Proposition 4.6 so the inline bound fits without stretched spaces.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = r"""$d\ge1$、$L>0$、$\sigma>0$、整数 $T\ge1$ とする。このとき $V_T(L,\sigma)\ge"""
assert t.count(old) == 1
t = t.replace(old, r"""整数 $d,T\ge1$ と $L,\sigma>0$ に対し、$V_T(L,\sigma)\ge""")
P.write_text(t, encoding="utf-8")
print("ok")
