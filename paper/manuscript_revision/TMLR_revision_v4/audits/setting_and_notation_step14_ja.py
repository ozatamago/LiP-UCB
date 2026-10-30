"""v4 step 14 (Japanese): rewrite Section 2 and remove unneeded notation.

Section 2: no subsections; paragraphs 記法 / 目的関数 / 方策と観測 / 評価基準. Implicit premises
(f fixed before the run; the policy knows d, L, T and sigma; arbitrary tie-breaking) are stated in
the text, not as assumptions. Notation removed: closed ball B (cells written directly), open ball
B^circ (plain B inside the proof of Proposition 4), O_{d,c,C_Z} and O_d, half-width w_t,
overline gamma_T(n). Duplicate definition of C_m(z) removed; a_T defined before M.
Bug fixes: active set A_s -> C_s in the definition of E_T (both languages); stale pointer to a
deleted remark (Japanese).
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
J = ROOT / "japanese_reference" / "main.tex"
E = ROOT / "tmlr_anonymous" / "main.tex"
t = J.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


SEC2 = r"""\section{問題設定}
\label{sec:preliminaries}
\label{sec:problem_setting}

\paragraph{記法}
整数\(n\ge1\)に対して\([n]\coloneqq\{1,\dots,n\}\)と書く。
\(x\in\mathbb R^d\)に対し、\(\|x\|\equiv\|x\|_2\coloneqq\bigl(\sum_{j=1}^d x_j^2\bigr)^{1/2}\)とする。
\(\log\)は自然対数、\(\log_2\)は底を2とする対数を表す。

\paragraph{目的関数}
次元\(d\ge1\)の超立方体\(\mathcal X\coloneqq[0,1]^d\)上で、ブラックボックス関数\(f:\mathcal X\to[0,1]\)の大域最大値\(f^\star\coloneqq\max_{x\in\mathcal X}f(x)\)を求める問題を考える。
\(f\)は非凸でもよく、勾配は利用できない。

\begin{assumption}[Lipschitz連続性]
\label{asm:lipschitz}
既知の定数\(L>0\)が存在し、\(f\)は\(\|\cdot\|\)に関して\(\mathcal X\)上で\(L\)-Lipschitz連続である。すなわち、
\[
|f(x)-f(y)| \le L\|x-y\|, \qquad \forall x,y\in\mathcal X.
\]
\end{assumption}

\(L\)はLipschitz定数の上限であればよく、最小のLipschitz定数と一致する必要はない。
値域が\([0,1]\)で仮定~\ref{asm:lipschitz}を満たす関数の族を\(\F\coloneqq\{f:\mathcal X\to[0,1]:f\text{ は }L\text{-Lipschitz}\}\)と書く。
仮定~\ref{asm:lipschitz}の下で\(f\)はコンパクト集合\(\mathcal X\)上で連続なので、最大化点が存在する。その一つを\(x^\star\in\arg\max_{x\in\mathcal X}f(x)\)と書く。
\(\mathcal X=[0,1]^d\)と値域\([0,1]\)は正規化であり、他の有界な直方体と有界な値域は再スケーリングで扱える。このとき\(L\)は1より小さくなりうる。

\paragraph{方策と観測}
\(T\)ラウンドの逐次的な問い合わせを考える。
方策\(\mathcal A\)は、各ラウンド\(t\in[T]\)でクエリ点\(x_t\in\mathcal X\)を選び、観測\(Y_t=f(x_t)+\eta_t\)を受け取る。
方策は過去のクエリ点と観測に依存してよく、内部乱数を用いてもよい。
方策は\(d\)、\(L\)、ホライズン\(T\)、およびノイズあり設定では\(\sigma\)を知っており、計算量は制限しない。
関数\(f\)は試行開始前に固定され、方策の内部乱数や観測に応じて変更されない。
\(\{\mathcal F_t\}_{t\ge0}\)を、方策の内部乱数と、ラウンド\(t\)までのクエリ点と観測が生成するfiltrationとする。
\(x_t\)は\(\mathcal F_{t-1}\)可測であり、\(\eta_t\)と\(Y_t\)は\(\mathcal F_t\)可測である。

\begin{assumption}[条件付きsub-Gaussianノイズ]
\label{ass:conditional_subgaussian_noise}
既知の定数$\sigma\geq 0$が存在し、すべての$t\in[T]$および$\lambda\in\mathbb R$に対して、$\mathbb E[\eta_t\mid\mathcal F_{t-1}]=0$かつ$\mathbb E[\exp(\lambda\eta_t)\mid\mathcal F_{t-1}]\le\exp(\lambda^2\sigma^2/2)$がほとんど確実に成立する。
\end{assumption}

ノイズなし設定は\(\sigma=0\)、すなわち\(\eta_t=0\)の場合であり、このとき\(Y_t=f(x_t)\)である。
条件付きsub-Gaussianノイズは確率的線形バンディットの高確率解析\citep{abbasi2011improved}で標準的な仮定であり、連続腕バンディットの下界\citep{pmlr-v130-singh21a}が仮定するIIDのsub-Gaussianノイズを特殊な場合として含む。
下界（節~\ref{sec:noisy_regret_analysis}）では、IIDのGaussianノイズを用いる。
包絡線の最大点が複数あるときの選び方（同点処理）は任意の可測な規則でよく、以下の上界はどの規則についても成り立つ。

\paragraph{評価基準}
\(x\in\mathcal X\)の最適性ギャップを\(\Delta(x)\coloneqq f^\star-f(x)\)とし、\(\Delta_t\coloneqq\Delta(x_t)\)と書く。
性能は、初回を含むすべての評価についての累積リグレット
\[
R_T=R_T(\mathcal A,f)\coloneqq\sum_{t=1}^T\Delta_t
\]
で測る。
ノイズなしの上界は、方策の内部乱数のすべての実現について成り立つ。
ノイズありの上界は、観測ノイズと内部乱数についての確率\(1-\delta\)以上で成り立ち、その期待値版も与える。
ノイズなしのミニマックス値を
\begin{equation*}
 V_T(L)\coloneqq\inf_{\mathcal A}\sup_{f\in\F}\E_{\mathcal A}[R_T(\mathcal A,f)]
\end{equation*}
とする。ここで期待値は方策の内部乱数について取る。
ノイズありのミニマックス値は節~\ref{sec:noisy_regret_analysis}で定義する。

"""
i = t.index("\\section{問題設定}")
j = t.index("\\section{ノイズなしPS型楽観的方策}")
t = t[:i] + SEC2 + t[j:]

# Cells written directly; one definition only.
sub("\\(z\\in\\mathcal Z_m\\)に対して\\(C_m(z)\\coloneqq\\mathcal X\\cap B(z,r_m)\\)と定義し、各スケール\\(m\\)でセル族\\(\\{C_m(z):z\\in\\mathcal Z_m\\}\\)が\\(\\mathcal X\\)を被覆することを要求する。ここで、\\(B(z,r)\\coloneqq\\{x\\in\\mathbb R^d:\\ \\|x-z\\|\\le r\\}\\)は中心\\(z\\)、半径\\(r\\)の閉球である。",
    "\\(z\\in\\mathcal Z_m\\)に対してセルを\\(C_m(z)\\coloneqq\\{x\\in\\mathcal X:\\|x-z\\|\\le r_m\\}\\)と定義し、各スケール\\(m\\)でセル族\\(\\{C_m(z):z\\in\\mathcal Z_m\\}\\)が\\(\\mathcal X\\)を被覆することを要求する。")
sub("保持した各スケールで、有限な中心集合\\(\\mathcal Z_m\\subseteq\\mathcal X\\)は、\\(z\\in\\mathcal Z_m\\)に対するセル\\(C_m(z)\\coloneqq\\mathcal X\\cap B(z,r_m)\\)を定め、",
    "保持した各スケールで、中心集合\\(\\mathcal Z_m\\)とセル\\(C_m(z)\\)は")

# a_T before M; small-L remark moved here from Section 2.
sub("アルゴリズムは、最小のスケール深さ\\(M\\coloneqq\\lceil\\log_2(2/\\min\\{1,\\eps_T^\\star\\})\\rceil\\)を用いる。",
    "\\(a_T\\coloneqq\\min\\{1,\\eps_T^\\star\\}\\)とし、アルゴリズムはスケール深さ\\(M\\coloneqq\\lceil\\log_2(2/a_T)\\rceil\\)を用いる。")
sub("この選択により、主定理で釣り合わせる幾何スケールと統計スケールが、保持した二進族に含まれる。",
    "この選択により、主定理で釣り合わせる幾何スケールと統計スケールが、保持した二進族に含まれる。"
    "再スケーリングで\\(L\\)が小さく\\(\\eps_T^\\star\\ge1\\)となる場合は\\(a_T=1\\)であり、この粗い場合は主定理の証明（付録~\\ref{v3:proof-lip-main}）で別に扱う。")
sub("\\(a_T\\coloneqq\\min\\{1,\\eps_T^\\star\\}\\)とすると、仮定~\\ref{ass:multiscale_cover}と補題~\\ref{lem:cube_packing_bound}から",
    "仮定~\\ref{ass:multiscale_cover}と補題~\\ref{lem:cube_packing_bound}から")
sub("（付録~\\ref{app:cube_packing}の注意を参照）", "（付録~\\ref{app:cube_packing}）")

# Half-width w_t removed.
sub("はアルゴリズム~\\ref{alg:noisy_ps_ucb_interval_tightening}のとおりとし、半幅を\n\\[\nw_t(x)\\coloneqq\\frac{\\overline f_t(x)-\\underline f_t(x)}{2}\n\\]\nと定義する。\n\\(w_t(x)\\)は、大域的な区間縮小の後に位置\\(x\\)に残る不確実性を表す。\n",
    "はアルゴリズム~\\ref{alg:noisy_ps_ucb_interval_tightening}のとおりとする。\n")
sub("\n\\(\\mathcal E_T\\)の上では、妥当性とclippingより、すべての\\(t\\le T\\)と\\(x\\in\\mathcal X\\)について\\(0\\le w_t(x)\\le 1/2\\)である。", "")
sub("また、良事象とは無関係に $\\ub_t\\le\\ub_{t-1}$、$\\lb_t\\ge\\lb_{t-1}$、\n$w_t\\le w_{t-1}$、$w_t\\le1/2$ である。",
    "また、良事象とは無関係に $\\ub_t\\le\\ub_{t-1}$、$\\lb_t\\ge\\lb_{t-1}$ である。")
sub("$\\ub_t\\le1$ と $\\lb_t\\ge0$ から $w_t\\le1/2$ である。\n良事象の外では下限が上限を超え得るため、$w_t\\ge0$ までは主張しない。\n", "")

# Active set in E_T (bug fix).
sub("(z,m)\\in\\mathcal A_s", "(z,m)\\in\\mathcal C_s")

# overline gamma_T removed.
sub(" \\Lambda_T=\\log\\frac{\\pi^2T^2S_M}{3\\delta},\n \\qquad \\overline\\gamma_T(n)=\\sigma\\sqrt{\\frac{2\\Lambda_T}{n}}\n \\quad(n\\ge1).\n",
    " \\Lambda_T=\\log\\frac{\\pi^2T^2S_M}{3\\delta}.\n")
sub(" \\gamma_t(z,m)&\\le\\overline\\gamma_T(N_t(z,m)).", " \\gamma_t(z,m)&\\le\\sigma\\sqrt{2\\Lambda_T/N_t(z,m)}.")
sub("$\\overline\\gamma_T(n)$ は $n$ について非増加である。\n", "")
sub("$\\gamma_t(z,m)\\le\\overline\\gamma_T(N_t(z,m))$、", "$\\gamma_t(z,m)\\le\\sigma\\sqrt{2\\Lambda_T/N_t(z,m)}$、")

# O with subscripts.
assert t.count("O_{d,c,C_{\\mathcal Z}}\\!\\left(") == 2
t = t.replace("O_{d,c,C_{\\mathcal Z}}\\!\\left(", "O\\!\\left(")
sub("これに加えて幾何項 $O_d(LT^{(d-1)/d})$ が含まれる。", "これに加えて幾何項 $LT^{(d-1)/d}$ の定数倍が含まれる。")

# Open ball in the proof of Proposition 4.
n = t.count("B^\\circ(")
assert n == 4, n
t = t.replace("B^\\circ(", "B(")

# Section 4.2: the class of policies is that of Section 2.
sub("方策 $\\mathcal A$ は適応的な乱択方策でよく、$d,L,\\sigma,T$ を知ってよい。\n", "")

J.write_text(t, encoding="utf-8")

# English: same bug fix for the active set.
e = E.read_text(encoding="utf-8")
assert e.count("(z,m)\\in\\mathcal A_s") == 1
E.write_text(e.replace("(z,m)\\in\\mathcal A_s", "(z,m)\\in\\mathcal C_s"), encoding="utf-8")
print("ok")
