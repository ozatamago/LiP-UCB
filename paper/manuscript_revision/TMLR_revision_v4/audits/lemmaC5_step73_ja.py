"""v4 step 73 (Japanese): Lemma C.5 with the reasons stated (covering, Lipschitz continuity, definition of the envelope);
wording fixes. Displays unchanged.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("$\\mathcal E_T$ 上で、スケール $m$ と時刻 $t$ を固定する。\n$x_t\\in C_m(z_t)$ となる中心 $z_t$ を一つ選ぶ。\n",
    "$\\mathcal E_T$ 上で、スケール $m$ と時刻 $t$ を固定する。各スケールのセル族は $\\X$ を被覆するので（節~\\ref{sec:noisy_algorithm}）、$x_t\\in C_m(z_t)$ となる中心 $z_t$ を一つ選べる。\n")
sub("現在の観測 $x_t$ 自体が当該セルに入るので $N_t\\ge1$。\nこのセルの過去の任意の観測点 $x_s$ に対して\n",
    "$x_t$ 自体がこのセルに入るので $N_t(z_t,m)\\ge1$ である。このセルに入った任意の観測点 $x_s$（$s\\le t$）に対して\n")
sub(" \\norm{x_s-x_t}\\le\\norm{x_s-z_t}+\\norm{x_t-z_t}\\le2r_m.\n\\end{equation*}\nしたがって\n",
    " \\norm{x_s-x_t}\\le\\norm{x_s-z_t}+\\norm{x_t-z_t}\\le2r_m\n\\end{equation*}\nなので、仮定~\\ref{asm:lipschitz}から\n")
sub("$\\mathcal E_T$ 上で $\\hat\\mu_t\\le\\mu_t+\\gamma_t$ であり、$\\norm{x_t-z_t}\\le r_m$ なので\n",
    "$(z_t,m)$ は活性セルなので、式\\eqref{eq:upper-envelope}から $\\ub_t(x_t)\\le U_{t,z_t,m}(x_t)$ である。さらに $\\mathcal E_T$ 上で $\\hat\\mu_t\\le\\mu_t+\\gamma_t$ であり、$\\norm{x_t-z_t}\\le r_m$ なので\n")
sub("$f(x_t)$ を引く。非負性は補題~\\ref{lem:validity_interval_tightening}による。",
    "両辺から $f(x_t)$ を引けば上界を得る。非負性は補題~\\ref{lem:validity_interval_tightening}による。")
P.write_text(t, encoding="utf-8")
print("ok")
