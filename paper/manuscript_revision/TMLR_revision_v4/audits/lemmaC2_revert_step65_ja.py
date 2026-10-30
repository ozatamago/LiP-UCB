"""v4 step 65 (Japanese): Lemma C.2 restored to its step-63 form; only (1) "仮定2.1の下で" (no "式(8)、(9)の下で")
and (2) the trivial bound ub_t <= 1 removed from the statement are kept.
"""
import pathlib

root = pathlib.Path(__file__).resolve().parents[1]
P = root / "japanese_reference" / "main.tex"
B = root / "audits" / "japanese_main_after_step63.tex"
t, b = P.read_text(encoding="utf-8"), B.read_text(encoding="utf-8")
start = "\\begin{lemma}\n\\label{lem:validity_interval_tightening}\n"


def block(s):
    i = s.index(start)
    return i, s.index("\\end{proof}\n", i) + len("\\end{proof}\n")


bi, bj = block(b)
old = b[bi:bj]
for o, n in [
    ("仮定~\\ref{asm:lipschitz}と式\\eqref{eq:propagated-ucb}、\\eqref{eq:upper-envelope}の下で、$\\mathcal E_t$ 上では",
     "仮定~\\ref{asm:lipschitz}の下で、$\\mathcal E_t$ 上では"),
    (" f(x)\\le\\ub_t(x)\\le1\\qquad(x\\in\\X).", " f(x)\\le\\ub_t(x)\\qquad(x\\in\\X)."),
]:
    assert old.count(o) == 1, o
    old = old.replace(o, n)
ti, tj = block(t)
t = t[:ti] + old + t[tj:]
P.write_text(t, encoding="utf-8")
print("ok")
