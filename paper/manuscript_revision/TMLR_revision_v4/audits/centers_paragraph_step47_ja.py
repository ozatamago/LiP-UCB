"""v4 step 47 (Japanese): the paragraph after Assumption 4.3 is shortened from six sentences to three.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
start = "この条件により、各スケールのセル数は"
end = "を満たす（付録の式\\eqref{eq:total-cells}）。\n"
assert t.count(start) == 1
i = t.index(start)
j = t.index(end, i) + len(end)
t = t[:i] + r"""この条件は各スケールのセル数を抑え、セル数は信頼半径の総和を通じて定理~\ref{thm:regret_bound_local_threshold_maintext}の統計項に、全セルについての和集合上界を通じて対数因子\(\Lambda_T\)に現れる。
例えば、極大な\(r_m\)-分離集合を中心に選ぶと、その\(r_m\)-球は\(\mathcal X\)を被覆し、中心の数は定義から\(\mathrm{Pack}(\mathcal X,r_m)\)以下なので、仮定~\ref{ass:multiscale_cover}を満たす。
立方格子などのより一般の構成は付録~\ref{app:noisy_setup}で扱う。
""" + t[j:]
P.write_text(t, encoding="utf-8")
print("ok")
