"""v4 step 68 (Japanese): Lemma C.3: index sets I, B inline; the remark on cell construction removed; the remark on
recursive tightening rewritten in positive form. Other displays are kept.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("\\end{equation*}\nこの結果は、包絡線のセルによる具体的な構成を必要としない。\n\\end{lemma}", "\\end{equation*}\n\\end{lemma}")
sub("この不等式は再帰的な区間縮小に依存する。過去の上界を保持しない方策には、\n同じ不等式を仮定なしに適用できない。\n",
    "第3の不等式で、包絡線の時間についての単調性、すなわち過去の包絡線との最小値を取る更新を使う。\n")
sub(r"""\begin{equation*}
 \mathcal I=\{t\le T:\Delta_t>2\omega_t\},\qquad
 \mathcal B=[T]\setminus\mathcal I
\end{equation*}
とする。$\omega_t\ge0$ なので""",
    r"""$\mathcal I=\{t\le T:\Delta_t>2\omega_t\}$、$\mathcal B=[T]\setminus\mathcal I$ とする。$\omega_t\ge0$ なので""")
P.write_text(t, encoding="utf-8")
print("ok")
