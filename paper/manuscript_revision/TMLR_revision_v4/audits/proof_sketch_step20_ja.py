"""v4 step 20 (Japanese): proof sketch of Theorem 3.1 written plainly and qualitatively."""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
start = "\\noindent\\textbf{証明の概略.}\n核となるのは"
end = "この議論は、任意の点列の最近傍距離和を定数で抑えるものではない。\n"
assert t.count(start) == 1 and t.count(end) == 1
i = t.index(start)
j = t.index(end) + len(end)
new = r"""\noindent\textbf{証明の概略.}
任意の $i\ne j$ について、PSアルゴリズムの選択則とLipschitz性から
\begin{equation}
 \Delta_i+\Delta_j\le3L\norm{x_i-x_j}
 \label{eq:ps-pair}
\end{equation}
が成り立つ（補題~\ref{lem:inst_regret_2L_d}）。
$d\ge2$ では、各評価点のまわりにギャップに比例する大きさの立方体を置くと、式\eqref{eq:ps-pair}からこれらは互いに交わらない。体積を比べて $\sum_t\Delta_t^d$ を抑え（補題~\ref{v3:lem-gap-packing}）、H\"olderの不等式を適用して式\eqref{eq:ps-final}を得る。
$d=1$ では、最適点を解析上加えて評価点を座標順に並べ、隣接する対ごとに式\eqref{eq:ps-pair}を足し合わせる。
"""
t = t[:i] + new + t[j:]
P.write_text(t, encoding="utf-8")
print("ok")
