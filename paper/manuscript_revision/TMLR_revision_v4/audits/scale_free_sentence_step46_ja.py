"""v4 step 46 (Japanese): add that the algorithm need not choose the balancing scale; drop the
corresponding sentence at the end of the proof sketch.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("の中に必ず含まれる。\n",
    "の中に必ず含まれる。\nアルゴリズムはすべてのスケールのセルを同時に用いるので、釣り合うスケールを事前に選ぶ必要はない。\n")
sub("この解析上のスケール選択は、アルゴリズムの深さや更新則を変更しない。\n", "")
P.write_text(t, encoding="utf-8")
print("ok")
