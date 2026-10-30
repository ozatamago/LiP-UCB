"""v4 step 62 (Japanese): the cell mean of f is mu_s(z,m) instead of bar f_s(z,m), so that it is not confused with
the upper envelope overline f_t(x).
"""
import pathlib
import re

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
assert re.search(r"(?<!hat)\\mu_", t) is None  # plain mu_ is unused before the rename
n = t.count("\\bar f_")
t = t.replace("\\bar f_", "\\mu_")
assert n == 11, n and "\\bar f" not in t
P.write_text(t, encoding="utf-8")
print("ok", n)
