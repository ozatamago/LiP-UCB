"""v4 step 30 (Japanese): Algorithm 1 keeps only what the selection rule and the analysis use.

- Lower envelopes (L_{t,z,m}, underline g_t, underline f_t) and the Ensure line are deleted.
- U_{t,z,m} and overline f_t are defined in the text before the algorithm (eq:propagated-ucb,
  eq:upper-envelope); overline g_t is no longer needed.
- The paragraph「包絡線と行動選択」is deleted; its last sentence closes the comparison paragraph.
- Lemma C.2 states only the upper-envelope properties.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


def cut(start, end, new):
    global t
    assert t.count(start) == 1, ("start", start[:50], t.count(start))
    i = t.index(start)
    j = t.index(end, i) + len(end)
    t = t[:i] + new + t[j:]


# Section 4 opening.
sub("大域的に狭めた上側包絡線と下側包絡線を維持する。そして、狭めた上側包絡線の最大点をクエリする。",
    "大域的に狭めた上側包絡線を維持して、その最大点をクエリする。")

# Definitions before the algorithm.
sub("また、\\(\\mathcal C_t\\coloneqq\\{(z,m):N_t(z,m)\\ge1\\}\\)を活性セル集合とする。\n",
    r"""また、\(\mathcal C_t\coloneqq\{(z,m):N_t(z,m)\ge1\}\)を活性セル集合とする。
活性セル\((z,m)\in\mathcal C_t\)の信頼区間をLipschitz連続性で伝播した上界を
\begin{equation}
U_{t,z,m}(x)\coloneqq\hat\mu_t(z,m)+\gamma_t(z,m)+Lr_m+L\|x-z\|
\label{eq:propagated-ucb}
\end{equation}
とし、上側包絡線を\(\overline f_0\equiv1\)と
\begin{equation}
\overline f_t(x)\coloneqq\min\Bigl\{1,\ \overline f_{t-1}(x),\ \min_{(z,m)\in\mathcal C_t}U_{t,z,m}(x)\Bigr\}\qquad(t\ge1)
\label{eq:upper-envelope}
\end{equation}
で再帰的に定める。
""")

# Algorithm box.
cut("\\Ensure クエリ--観測履歴", "\\end{algorithmic}\n",
    r"""\State すべての\(x\in\mathcal X\)について\(\overline f_0(x)\gets 1\)とし、あらかじめ定義したすべてのセルについて\(N_0(z,m)\gets0\)とする
\For{\(t=1,2,\dots,T\)}
    \If{\(t=1\)}
        \State 任意の\(x_t\in\mathcal X\)を選択する
    \Else
        \State \(x_t\in\arg\max_{x\in\mathcal X}\overline f_{t-1}(x)\)
    \EndIf
    \State \(x_t\)をクエリし、\(Y_t=f(x_t)+\eta_t\)を観測する
    \State \(x_t\in C_m(z)\)を満たすすべてのセルについて\(N_t(z,m)\)と\(\hat\mu_t(z,m)\)を更新し、すべての活性セル\((z,m)\in\mathcal C_t\)について\(\gamma_t(z,m)\)を計算する
    \State 伝播上界\eqref{eq:propagated-ucb}を用いて、式\eqref{eq:upper-envelope}で\(\overline f_t\)を更新する
\EndFor
\end{algorithmic}
""")

# Delete the paragraph「包絡線と行動選択」and move its last sentence.
cut("\\paragraph{包絡線と行動選択}\n", "に置き換える。\n\n", "")
sub("したがって、近傍観測によって劣最適領域の見かけ上の楽観性を補正できる。\n",
    "したがって、近傍観測によって劣最適領域の見かけ上の楽観性を補正できる。\n"
    "LiP-UCBは、楽観的包絡線を最大化するというPS型の原理を保ち、厳密なノイズなし包絡線を、Lipschitz連続性で伝播し大域的に狭めた上側信頼限界に置き換えたものである。\n")

# Lemma C.2.
cut("\\label{lem:validity_interval_tightening}\n", "\\end{lemma}\n",
    r"""\label{lem:validity_interval_tightening}
仮定~\ref{asm:lipschitz}と式\eqref{eq:propagated-ucb}、\eqref{eq:upper-envelope}の下で、$\mathcal E_t$ 上では
\begin{equation}
 f(x)\le\ub_t(x)\le1\qquad(x\in\X).
 \label{eq:validity}
\end{equation}
また、良事象とは無関係に $\ub_t\le\ub_{t-1}$ であり、各 $\ub_t$ は $L$-Lipschitzである。
\end{lemma}
""")
sub("よって $L_{t,z,m}(x)\\le f(x)\\le U_{t,z,m}(x)$。\n下限の最大値、上限の最小値を取っても $f$ を挟む。\n$t=0$ の妥当性は $f\\in[0,1]$ から従う。\n",
    "よって $f(x)\\le U_{t,z,m}(x)$ であり、活性セルについて最小値を取っても成り立つ。\n$t=0$ の妥当性は $f\\le1$ から従う。\n")
sub("単調性は $\\min\\{1,\\ub_{t-1},\\gu_t\\}\\le\\ub_{t-1}$ と\n$\\max\\{0,\\lb_{t-1},\\gl_t\\}\\ge\\lb_{t-1}$ から従い、良事象を使わない。\n",
    "単調性は式\\eqref{eq:upper-envelope}の最小値が $\\ub_{t-1}$ 以下であることから従い、良事象を使わない。\n")
sub("各伝播錐と定数関数 $0,1$ は $L$-Lipschitzであり、有限個の $L$-Lipschitz関数の最小値と最大値も $L$-Lipschitzなので、更新式への帰納法で結論を得る。",
    "各伝播錐と定数関数 $1$ は $L$-Lipschitzであり、有限個の $L$-Lipschitz関数の最小値も $L$-Lipschitzなので、更新式への帰納法で結論を得る。")

# Unused macros.
for m in ["\\newcommand{\\lb}{\\underline f}\n", "\\newcommand{\\gl}{\\underline g}\n", "\\newcommand{\\gu}{\\overline g}\n"]:
    sub(m, "")

P.write_text(t, encoding="utf-8")
print("ok")
