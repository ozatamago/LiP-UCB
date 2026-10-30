"""v4 step 32 (Japanese): wording of the Section 4 opening.

- 「信頼上界」→「上側信頼限界」(the term used everywhere else).
- Fourth sentence: the upper confidence bound at each point is propagated once to the whole input space.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("その包絡線は \\(f\\) の信頼上界にならない。",
    "その包絡線は \\(f\\) の上側信頼限界にならない。")
sub("この上側信頼限界をLipschitz連続性によって入力空間全体へ伝播し空間全体に対して上側包絡線を構成する。",
    "この各点における上側信頼限界をLipschitz連続性によって入力空間全体へ伝播し、上側包絡線を構成する。")

P.write_text(t, encoding="utf-8")
print("ok")
