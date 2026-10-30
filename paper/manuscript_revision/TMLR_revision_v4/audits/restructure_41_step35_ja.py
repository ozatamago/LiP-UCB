"""v4 step 35 (Japanese): Section 4.1 describes only the algorithm; theorem-only choices move to 4.2.

4.1: run-in paragraphs「複数スケールのセル」「セルごとの上側信頼限界」「Lipschitz伝播と上側包絡線」, Algorithm 1,
     Remark 4.x (comparison). The exact-maximization note is one clause in the selection-rule sentence.
4.2: paragraph「定理で用いるスケール族」(Assumption scale depth, Definition packing number, Assumption on the
     number of centers; covering is already required in 4.1), then the theorem.
The note on the coarse case is removed; Appendix C handles it (step 2 of the main proof and the "1+" in the cell bound).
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


def take(start, end):
    """Return the block from start through end (inclusive) and remove it."""
    global t
    assert t.count(start) == 1, ("start", start[:50], t.count(start))
    i = t.index(start)
    j = t.index(end, i) + len(end)
    block = t[i:j]
    t = t[:i] + t[j:]
    return block


# ---- 4.1 body before the algorithm.
cut("試行前に有限深さ\\(M\\ge0\\)", "で再帰的に定める。\n", r"""\paragraph{複数スケールのセル}
試行前に有限深さ\(M\ge0\)、正の半径\(\{r_m\}_{m=0}^M\)、有限な中心集合\(\mathcal Z_m\subseteq\mathcal X\)（\(m=0,\dots,M\)）を固定する。
\(z\in\mathcal Z_m\)に対してセルを\(C_m(z)\coloneqq\{x\in\mathcal X:\|x-z\|\le r_m\}\)と定義し、各スケール\(m\)でセル族\(\{C_m(z):z\in\mathcal Z_m\}\)が\(\mathcal X\)を被覆することを要求する。
被覆により、各クエリは少なくとも一つのセルに属する。
\(M\)、\(r_m\)、\(\mathcal Z_m\)の値は、節~\ref{sec:noisy_regret_analysis}で定理のために定める。

\paragraph{セルごとの上側信頼限界}
目標失敗確率\(\delta\in(0,1)\)を固定し、
\begin{equation}
\label{eq:confidence-allocation}
S_M\coloneqq\sum_{m=0}^{M}|\mathcal Z_m|,
\qquad
\Lambda_t\coloneqq\log\frac{\pi^2t^2S_M}{3\delta}
\end{equation}
と定義する。
各セルについて、訪問回数を\(N_t(z,m)\coloneqq\sum_{s=1}^t\mathbf 1\{x_s\in C_m(z)\}\)と定義する。\(N_t(z,m)\ge1\)のとき、標本平均と信頼半径を\(\hat\mu_t(z,m)\coloneqq N_t(z,m)^{-1}\sum_{s=1}^tY_s\mathbf 1\{x_s\in C_m(z)\}\)、\(\gamma_t(z,m)\coloneqq\sigma\sqrt{2\Lambda_t/N_t(z,m)}\)と定義する。また、\(\mathcal C_t\coloneqq\{(z,m):N_t(z,m)\ge1\}\)を活性セル集合とする。

\paragraph{Lipschitz伝播と上側包絡線}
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
各ラウンド\(t\ge2\)では\(x_t\in\arg\max_{x\in\mathcal X}\overline f_{t-1}(x)\)を選ぶ。この最大化は\(\mathcal X\)上で厳密に行うとし、有限格子上での近似は系~\ref{cor:finite_grid_maximization}で扱う。
""")

# ---- Take the theorem-only block out of 4.1.
block = take("\\paragraph{主定理用に較正した複数スケール族}",
             "を満たす（付録の式\\eqref{eq:total-cells}）。\n")
remark = take("\\begin{remark}\n\\label{rem:repeated_sampling}", "\\end{remark}\n")
cut("\n\\paragraph{厳密な最大化と有限格子上の最大化}", "連続領域版と同じ次数を保証する。\n", "")

# Remark right after the algorithm.
sub("\\end{algorithmic}\n\\end{algorithm}\n", "\\end{algorithmic}\n\\end{algorithm}\n\n" + remark)

# ---- Rewrite the theorem-only block.
block = block.replace(
    "\\paragraph{主定理用に較正した複数スケール族}\n"
    "アルゴリズム~\\ref{alg:noisy_ps_ucb_interval_tightening}は、有限な被覆セル族を入力として受け取る。\n"
    "主定理では、まずホライズンと問題パラメータからスケール深さとセル半径を定める。\n",
    "\\paragraph{定理で用いるスケール族}\n"
    "アルゴリズム~\\ref{alg:noisy_ps_ucb_interval_tightening}は、有限な被覆セル族を入力として受け取る。\n"
    "定理では、ホライズンと問題パラメータからスケール深さとセル半径を定める。\n")
old_note = ("この選択により、主定理で釣り合わせる幾何スケールと統計スケールが、保持した二進族に含まれる。"
            "再スケーリングで\\(L\\)が小さく\\(\\eps_T^\\star\\ge1\\)となる粗い場合は主定理の証明（付録~\\ref{v3:proof-lip-main}）で別に扱う。\n")
assert block.count(old_note) == 1
block = block.replace(old_note, "この選択により、定理で釣り合わせる幾何スケールと統計スケールが、保持した二進族に含まれる。\n")
old_asm = r"""\begin{assumption}[複数スケール被覆]
\label{ass:multiscale_cover}
定数\(C_{\mathcal Z}>0\)と\(c\in(0,1]\)が存在し、どちらもスケールの添字とホライズンに依存しないと仮定する。
保持した各スケールで、中心集合\(\mathcal Z_m\)とセル\(C_m(z)\)は
\begin{equation*}
\mathcal X\subseteq\bigcup_{z\in\mathcal Z_m}C_m(z),
\qquad
|\mathcal Z_m|
\le C_{\mathcal Z}\,\mathrm{Pack}(\mathcal X,c r_m)
\end{equation*}
を満たす。
\end{assumption}

被覆条件は、各クエリが少なくとも一つのセルに属することを保証する。
濃度条件は、各スケールで更新・計数するセルの数を制御する。
"""
assert block.count(old_asm) == 1
block = block.replace(old_asm, r"""\begin{assumption}[中心集合の大きさ]
\label{ass:multiscale_cover}
定数\(C_{\mathcal Z}>0\)と\(c\in(0,1]\)が存在し、どちらもスケールの添字とホライズンに依存しないと仮定する。
各スケールの中心集合は\(|\mathcal Z_m|\le C_{\mathcal Z}\,\mathrm{Pack}(\mathcal X,c r_m)\)を満たす。
\end{assumption}

この条件は、各スケールで更新・計数するセルの数を制御する。
""")
sub("\\subsection{リグレット解析}\\label{sec:noisy_regret_analysis}\n",
    "\\subsection{リグレット解析}\\label{sec:noisy_regret_analysis}\n" + block + "\n")

# After the theorem: the standard construction is already stated before it.
sub("極大な分離集合を中心に選ぶ標準的な被覆では $c=C_{\\mathcal Z}=1$ とでき、定数は $d$ のみに依存する（付録~\\ref{app:cube_packing}）。",
    "標準的な構成（$c=C_{\\mathcal Z}=1$）では、定数は $d$ のみに依存する。")

# Lead-in to the grid corollary.
sub("\\begin{corollary}\n\\label{cor:finite_grid_maximization}",
    "計算上は、\\(\\overline f_t\\)を有限格子上で最大化することもできる。次の系は、そのように近似最大化する実行の累積リグレットを評価する。\n\n"
    "\\begin{corollary}\n\\label{cor:finite_grid_maximization}")

P.write_text(t, encoding="utf-8")
print("ok")
