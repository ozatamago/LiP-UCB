"""v4 step 45 (Japanese): the sentence after Assumption 4.2 says what the depth M guarantees.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = "この選択により、定理で釣り合わせる幾何スケールと統計スケールが、保持した二進族に含まれる。\n"
new = ("この深さ\\(M\\)により、定理~\\ref{thm:regret_bound_local_threshold_maintext}の証明で選ぶスケール、"
       "すなわち幾何誤差と統計誤差が釣り合うスケールが、アルゴリズムの持つスケール\\(\\varepsilon_0,\\dots,\\varepsilon_M\\)の中に必ず含まれる。\n")
assert t.count(old) == 1
t = t.replace(old, new)
P.write_text(t, encoding="utf-8")
print("ok")
