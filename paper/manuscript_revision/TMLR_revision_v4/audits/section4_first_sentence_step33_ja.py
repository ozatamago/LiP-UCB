"""v4 step 33 (Japanese): first sentence of the Section 4 opening.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = ("第~\\ref{sec:noiseless_ps_policy}節のPSアルゴリズムは観測値を頂点とする錐から包絡線を作るが、"
       "ノイズのある観測 \\(Y_t=f(x_t)+\\eta_t\\) から同じ錐を作っても、その包絡線は \\(f\\) の上側信頼限界にならない。")
assert t.count(old) == 1
t = t.replace(old, "ノイズありの問題設定では、\\(f\\) の上側信頼限界を統計的に較正する必要がある。")
P.write_text(t, encoding="utf-8")
print("ok")
