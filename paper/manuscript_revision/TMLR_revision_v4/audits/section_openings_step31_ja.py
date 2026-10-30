"""v4 step 31 (Japanese): opening paragraphs of Sections 3 and 4.

- Section 4: the old opening (LiP-UCB, PS型包絡線最大化, 補間上界) is replaced by five sentences:
  why the noiseless envelope fails under noise, LiP-UCB with its full name and Algorithm 1,
  the cell-wise upper confidence bound, its Lipschitz propagation, and the results in words.
- Section 3: a new two-sentence opening (setting and results in words) before 3.1.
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
cut("本節ではLiP-UCBを導入し、PS型包絡線最大化を",
    "この下界と対数因子を除いて一致する。\n",
    r"""第~\ref{sec:noiseless_ps_policy}節のPSアルゴリズムは観測値を頂点とする錐から包絡線を作るが、ノイズのある観測 \(Y_t=f(x_t)+\eta_t\) から同じ錐を作っても、その包絡線は \(f\) の信頼上界にならない。
本節では、PSアルゴリズムをノイズあり設定に対して頑健にした、Lipschitz伝播上側信頼限界（LiP-UCB、アルゴリズム~\ref{alg:noisy_ps_ucb_interval_tightening}）を導入する。
LiP-UCBは、入力空間を覆う複数のスケールのセルごとに、セルに入った近傍の観測の標本平均に観測数で決まる信頼半径を加えて、関数値の上側信頼限界を作る。
この上側信頼限界をLipschitz連続性によって入力空間全体へ伝播し空間全体に対して上側包絡線を構成する。
LiP-UCBの累積リグレットは、高確率で、ノイズなしと同じ次数の幾何項と統計項の和で抑えられ、その期待値版の上界は、Gaussianノイズの下での下界と対数因子を除いて一致する。
""")

# Section 3 opening.
sub("\\section{ノイズがない場合}\\label{sec:noiseless_ps_policy}\n\\subsection{Piyavskii--Shubertアルゴリズム}",
    "\\section{ノイズがない場合}\\label{sec:noiseless_ps_policy}\n"
    "本節では、ノイズのない観測の下で、PSアルゴリズムの累積リグレットを解析する。\n"
    "PSアルゴリズムの累積リグレットは、一次元ではホライズン \\(T\\) によらない定数で抑えられ、多次元では任意の方策について定数倍を除いて改善できない次数で抑えられる。\n\n"
    "\\subsection{Piyavskii--Shubertアルゴリズム}")

P.write_text(t, encoding="utf-8")
print("ok")
