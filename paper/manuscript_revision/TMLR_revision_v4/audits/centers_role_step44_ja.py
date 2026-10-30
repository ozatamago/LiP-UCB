"""v4 step 44 (Japanese): the sentence after Assumption 4.3 states its role in the analysis.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
old = "この条件は、各スケールで更新・計数するセルの数を制御する。\n"
new = ("この条件により、各スケールのセル数は\\(1+(L/\\varepsilon_m)^d\\)の\\(d\\)のみに依存する定数倍以下となる（付録の式\\eqref{eq:cell-bound}）。\n"
       "セル数は、信頼半径の総和を通じて定理~\\ref{thm:regret_bound_local_threshold_maintext}の統計項に、全セルについての和集合上界を通じて対数因子\\(\\Lambda_T\\)に現れる。\n")
assert t.count(old) == 1
t = t.replace(old, new)
P.write_text(t, encoding="utf-8")
print("ok")
