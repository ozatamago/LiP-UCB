"""v4 step 42 (Japanese): packing number written as a formula in the notation paragraph.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = ("\\(A\\subseteq\\mathbb R^d\\)と\\(r>0\\)に対し、充填数\\(\\mathrm{Pack}(A,r)\\)を、すべての相異なる\\(x,y\\in S\\)に対して"
       "\\(\\|x-y\\|>r\\)を満たす部分集合\\(S\\subseteq A\\)の最大濃度とする。\n")
new = ("\\(A\\subseteq\\mathbb R^d\\)と\\(r>0\\)に対し、充填数を"
       "\\(\\mathrm{Pack}(A,r)\\coloneqq\\max\\{|S|:S\\subseteq A,\\ \\|x-y\\|>r\\ (x,y\\in S,\\ x\\ne y)\\}\\)と書く。\n")
assert t.count(old) == 1
t = t.replace(old, new)
P.write_text(t, encoding="utf-8")
print("ok")
