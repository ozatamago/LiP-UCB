"""v4 step 38 (Japanese): remove the heading and lead-in of「定理で用いるスケール族」at the start of 4.2.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = ("\\paragraph{定理で用いるスケール族}\n"
       "アルゴリズム~\\ref{alg:noisy_ps_ucb_interval_tightening}は、有限な被覆セル族を入力として受け取る。\n"
       "定理では、ホライズンと問題パラメータからスケール深さとセル半径を定める。\n")
assert t.count(old) == 1
t = t.replace(old, "")
P.write_text(t, encoding="utf-8")
print("ok")
