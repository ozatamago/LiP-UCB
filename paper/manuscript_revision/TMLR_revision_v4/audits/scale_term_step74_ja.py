"""v4 step 74 (Japanese): 「保持スケール」(not defined in the main text) → 「スケール m∈{0,…,M}」 in Appendix C.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("任意の保持スケール $m$ について、各時刻に", "任意のスケール $m\\in\\{0,\\dots,M\\}$ について、各時刻に")
sub("より、任意の保持スケールで", "より、任意のスケール $m\\in\\{0,\\dots,M\\}$ で")
sub("全ての保持スケール $m$ について", "全てのスケール $m\\in\\{0,\\dots,M\\}$ について")
sub("任意の保持スケール $m$ について\n", "任意のスケール $m\\in\\{0,\\dots,M\\}$ について\n")
assert "保持スケール" not in t
P.write_text(t, encoding="utf-8")
print("ok")
