"""v4 step 12: symbols used before definition, undefined, unused, or reused, both languages.

Scoped renames (only inside the named block):
  App. A.3 and Section 6: number of hypotheses M -> J, hypothesis set Theta -> \\mathcal H;
                          App. A.3 also: pseudometric rho -> varrho, Tsybakov's alpha -> nu.
  App. A.2: exponent of Gokcesu's Theorem 7 alpha -> beta.
  Lemma on the good event: supermartingale M_t -> Q_t.
  Lemma on the post-observation reduction: index set \\mathcal G -> \\mathcal I.
  Proof of Proposition 4: open ball B -> B^\\circ.
  One-dimensional first-round bound: f_0, f_1 -> h_0, h_1.
Global: active set \\mathcal A_t -> \\mathcal C_t.
Plus definitions added or moved (sigma, delta, policy A, C_d^pack, KL in Section 6, bump centre),
eta -> sigma in our restatements of Singh (2021), generic X and c removed, D_t removed,
packing number defined for a generic set.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def scoped(t, start, end, fn, tag):
    assert t.count(start) == 1, (tag, start[:50], t.count(start))
    i = t.index(start)
    j = t.index(end, i + len(start))
    new = fn(t[i:j])
    return t[:i] + new + t[j:]


def tok(sym, rep):
    return lambda s: re.sub(r"(?<![A-Za-z\\])" + re.escape(sym) + r"(?![A-Za-z])", lambda m: rep, s)


def chain(*fns):
    def f(s):
        for g in fns:
            s = g(s)
        return s
    return f


def sub(t, old, new, tag):
    assert t.count(old) == 1, (tag, old[:60], t.count(old))
    return t.replace(old, new)


HYP = chain(tok("M", "J"), lambda s: s.replace("\\Theta", "\\mathcal H"))
A3 = chain(HYP, lambda s: s.replace("\\rho", "\\varrho"), lambda s: s.replace("\\alpha", "\\nu"))
QT = lambda s: re.sub(r"(?<![A-Za-z\\])M_(?=\{\\tau|t\(|0=)", "Q_", s)
GI = lambda s: s.replace("\\mathcal G", "\\mathcal I")
BALL = lambda s: re.sub(r"(?<![A-Za-z\\])B\(", "B^\\\\circ(", s)
H01 = lambda s: re.sub(r"(?<![A-Za-z\\])f_([01])(?![0-9])", r"h_\1", s)
ETA = lambda s: s.replace("\\eta^2", "\\sigma^2")


def common(t, L):
    T = L["tag"]
    t = scoped(t, L["A3"], L["A3_end"], A3, T + " A3")
    t = scoped(t, L["S6"], L["S6_end"], chain(HYP, ETA), T + " S6")
    t = scoped(t, L["A2"], L["A2_end"], lambda s: s.replace("\\alpha", "\\beta"), T + " A2")
    t = scoped(t, L["good"], L["good_end"], QT, T + " good")
    t = scoped(t, L["red"], L["red_end"], GI, T + " red")
    t = scoped(t, L["p4"], "\\end{proof}", BALL, T + " p4")
    t = scoped(t, L["first"], L["first_end"], H01, T + " first")
    t = scoped(t, L["A1singh"], L["A1singh_end"], ETA, T + " A1")
    n = t.count("\\mathcal A_t")
    assert n == 6, (T, "A_t", n)
    t = t.replace("\\mathcal A_t", "\\mathcal C_t")
    t = sub(t, "\\norm{x-c}", "\\norm{x-z}", T)
    for old, new in L["subs"]:
        t = sub(t, old, new, T)
    return t


JA = dict(
    tag="ja",
    A3="\\subsection{ノイズあり下界の既存の証明について}", A3_end="\\section{ノイズなし解析の証明}",
    S6="\\section{考察}", S6_end="% References",
    A2="\\subsection{反復平均Piyavskii--Shubert法との保証の比較}", A2_end="\\subsection{ノイズあり下界の既存の証明について}",
    good="\\begin{lemma}[良事象の確率]", good_end="\\begin{lemma}[包絡線の妥当性",
    red="\\begin{lemma}[観測後誤差と幾何項による上界]", red_end="\\begin{lemma}[一次元における係数の改善]",
    p4="\\begin{proof}[命題~\\ref{v3:cor-minimax}の証明]",
    first="\\noindent\\textbf{一次元の初回下界。}", first_end="\\section{ノイズあり解析の証明}",
    A1singh="\\citet[定理~9]{pmlr-v130-singh21a}は、分散代理", A1singh_end="\\subsection{反復平均Piyavskii--Shubert法との保証の比較}",
    subs=[
        ("\\citet{pmlr-v130-singh21a}のノイズあり下界の $\\sigma^2$ は、同論文のsub-Gaussianノイズの分散代理 $\\eta^2$ を本稿の記号で書いたものであり、",
         "$\\sigma^2$ は観測ノイズのsub-Gaussian分散代理であり（仮定~\\ref{ass:conditional_subgaussian_noise}）、\\citet{pmlr-v130-singh21a}の欄では同論文の分散代理を $\\sigma^2$ と書いた。"),
        ("LiP-UCBの累積リグレットが、少なくとも $1-\\delta$ の確率で",
         "LiP-UCBの累積リグレットが、任意の $\\delta\\in(0,1)$ に対して少なくとも $1-\\delta$ の確率で"),
        ("データ集合を\\(\\mathcal D_t\\coloneqq\\{(x_i,Y_i)\\}_{i=1}^t\\)と書く。\n", ""),
        ("データ集合\\(\\mathcal D_t=\\{(x_i,f_i)\\}_{i=1}^{t}\\)が与えられたとき",
         "評価済みの組\\(\\{(x_i,f_i)\\}_{i=1}^{t}\\)が与えられたとき"),
        ("ノイズなしのミニマックス値は\n",
         "方策を $\\mathcal A$ と書き、関数 $f$ に対して方策 $\\mathcal A$ が生じる累積リグレットを $R_T(\\mathcal A,f)$ と書く。ノイズなしのミニマックス値は\n"),
        ("\\((\\mathcal X,\\|\\cdot\\|)\\)を距離空間とし、\\(r>0\\)とする。\n\\(\\mathrm{Pack}(\\mathcal X,r)\\)を、すべての相異なる\\(x,y\\in S\\)に対して\\(\\|x-y\\|>r\\)を満たす部分集合\\(S\\subseteq\\mathcal X\\)の最大濃度とする。",
         "\\(A\\subseteq\\mathbb R^d\\)と\\(r>0\\)に対し、\\(\\mathrm{Pack}(A,r)\\)を、すべての相異なる\\(x,y\\in S\\)に対して\\(\\|x-y\\|>r\\)を満たす部分集合\\(S\\subseteq A\\)の最大濃度とする。"),
        ("ここで、\\(C_d^{\\mathrm{pack}}\\)は\\(d\\)だけに依存する。",
         "ここで、\\(C_d^{\\mathrm{pack}}\\)は補題~\\ref{lem:cube_packing_bound}で与える、\\(d\\)だけに依存する定数である。"),
        ("という関数を用いる。ここで $(u)_+=\\max\\{u,0\\}$ は正の部分を表す。",
         "という関数を用いる。ここで $z\\in\\X$ はピークの中心、$(u)_+=\\max\\{u,0\\}$ は正の部分を表す。"),
        ("$0<c\\le1$ のとき $\\min\\{T,cX\\}\\ge c\\min\\{T,X\\}$ であるから",
         "$0<\\beta\\le1$ と $u\\ge0$ について $\\min\\{T,\\beta u\\}\\ge\\beta\\min\\{T,u\\}$ であるから"),
        ("$d=1$ では $V_1=2$ なので", "$d=1$ では単位球の体積が $V_1=2$ なので"),
        ("補題~8は逆向きの和 $\\frac1{|\\mathcal H|}\\sum_{P\\in\\mathcal H}\\kl(P_0\\|P)$ の評価を仮定する。",
         "補題~8は逆向きの和 $\\frac1{|\\mathcal H|}\\sum_{P\\in\\mathcal H}\\kl(P_0\\|P)$ の評価を仮定する。"
         "ここで $\\kl(P\\|Q)=\\int\\log(dP/dQ)\\,dP$ はKLダイバージェンス、$P_0$ は基準となる分布（定理~9の証明では零関数の下での観測の分布）、$P_1,\\ldots,P_J$ は $J$ 個の仮説の下での分布、$\\mathcal H$ は仮説の分布の集合である。"),
    ],
)

EN = dict(
    tag="en",
    A3="\\subsection{On the Existing Proof of the Noisy Lower Bound}", A3_end="\\section{Proofs for the Noiseless Analysis}",
    S6="\\section{Discussion}", S6_end="% References",
    A2="\\subsection{Comparison of Guarantees with the Repeated-Averaging Piyavskii--Shubert Method}", A2_end="\\subsection{On the Existing Proof of the Noisy Lower Bound}",
    good="\\begin{lemma}[Probability of the good event]", good_end="\\begin{lemma}[Validity, monotonicity",
    red="\\begin{lemma}[Upper bound by the post-observation error and a geometric term]", red_end="\\begin{lemma}[Improved coefficient in one dimension]",
    p4="\\begin{proof}[Proof of Proposition~\\ref{v3:cor-minimax}]",
    first="\\noindent\\textbf{A first-round lower bound in one dimension.}", first_end="\\section{Proofs for the Noisy Analysis}",
    A1singh="\\citet[Theorem~9]{pmlr-v130-singh21a} gives the order", A1singh_end="\\subsection{Comparison of Guarantees with the Repeated-Averaging",
    subs=[
        ("In the noisy lower bounds of \\citet{pmlr-v130-singh21a}, $\\sigma^2$ is the variance proxy $\\eta^2$ of the sub-Gaussian noise of that paper written in our notation, and for fixed",
         "$\\sigma^2$ is the sub-Gaussian variance proxy of the observation noise (Assumption~\\ref{ass:conditional_subgaussian_noise}); in the entries of \\citet{pmlr-v130-singh21a}, the variance proxy of that paper is written as $\\sigma^2$. For fixed"),
        ("we show that, with probability at least $1-\\delta$, the cumulative regret of LiP-UCB",
         "we show that, for every $\\delta\\in(0,1)$, with probability at least $1-\\delta$, the cumulative regret of LiP-UCB"),
        ("We write the dataset as \\(\\mathcal D_t\\coloneqq\\{(x_i,Y_i)\\}_{i=1}^t\\).\n", ""),
        ("Given the dataset \\(\\mathcal D_t=\\{(x_i,f_i)\\}_{i=1}^{t}\\),", "Given the evaluated pairs \\(\\{(x_i,f_i)\\}_{i=1}^{t}\\),"),
        ("The noiseless minimax value is",
         "We write $\\mathcal A$ for a policy and $R_T(\\mathcal A,f)$ for its cumulative regret on the function $f$. The noiseless minimax value is"),
        ("Let \\((\\mathcal X,\\|\\cdot\\|)\\) be a metric space, and let \\(r>0\\).\nLet \\(\\mathrm{Pack}(\\mathcal X,r)\\) denote the maximum cardinality of a subset \\(S\\subseteq\\mathcal X\\) such that \\(\\|x-y\\|>r\\) for all distinct \\(x,y\\in S\\).",
         "For \\(A\\subseteq\\mathbb R^d\\) and \\(r>0\\), let \\(\\mathrm{Pack}(A,r)\\) denote the maximum cardinality of a subset \\(S\\subseteq A\\) such that \\(\\|x-y\\|>r\\) for all distinct \\(x,y\\in S\\)."),
        ("where \\(C_d^{\\mathrm{pack}}\\) depends only on \\(d\\).",
         "where \\(C_d^{\\mathrm{pack}}\\) is the constant of Lemma~\\ref{lem:cube_packing_bound}, which depends only on \\(d\\)."),
        ("Here $(u)_+=\\max\\{u,0\\}$ denotes the positive part. For $\\X=[0,1]^d$",
         "Here $z\\in\\X$ is the center of the peak and $(u)_+=\\max\\{u,0\\}$ denotes the positive part. For $\\X=[0,1]^d$"),
        ("For $0<c\\le1$ we have $\\min\\{T,cX\\}\\ge c\\min\\{T,X\\}$, so",
         "For $0<\\beta\\le1$ and $u\\ge0$ we have $\\min\\{T,\\beta u\\}\\ge\\beta\\min\\{T,u\\}$, so"),
        ("For $d=1$, $V_1=2$, so", "For $d=1$, the unit-ball volume is $V_1=2$, so"),
        ("whereas Lemma~8 assumes a bound on the reverse sum $\\frac1{|\\mathcal H|}\\sum_{P\\in\\mathcal H}\\kl(P_0\\|P)$.",
         "whereas Lemma~8 assumes a bound on the reverse sum $\\frac1{|\\mathcal H|}\\sum_{P\\in\\mathcal H}\\kl(P_0\\|P)$. "
         "Here $\\kl(P\\|Q)=\\int\\log(dP/dQ)\\,dP$ is the KL divergence, $P_0$ is a reference distribution (in the proof of Theorem~9, the distribution of the observations under the zero function), $P_1,\\ldots,P_J$ are the distributions under $J$ hypotheses, and $\\mathcal H$ is the set of hypothesis distributions."),
    ],
)

for d, L in (("japanese_reference", JA), ("tmlr_anonymous", EN)):
    p = ROOT / d / "main.tex"
    p.write_text(common(p.read_text(encoding="utf-8"), L), encoding="utf-8")
print("ok")
