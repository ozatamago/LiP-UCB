"""v4 step 13 (Japanese): shorten standard steps and trivial facts in proofs.

Policy: keep chains that carry the paper's argument line by line; reduce standard tools
(Cauchy--Schwarz, sum of k^{-1/2}, Hoelder, volume comparison, Gamma bound, exponent
substitution) to one line naming the tool; state trivial facts and edge cases in one sentence.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def cut(start, end, new, include_end=False):
    global t
    assert t.count(start) == 1, ("start", start[:50], t.count(start))
    i = t.index(start)
    j = t.index(end, i + len(start)) + (len(end) if include_end else 0)
    t = t[:i] + new + t[j:]


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


# B.1 Lemma (basic properties of the gap): proof in one sentence.
cut("\\begin{proof}\n第一の式は $\\Delta(x)-\\Delta(y)=f(y)-f(x)$", "\\end{proof}\n",
    "\\begin{proof}\n$\\Delta(x)-\\Delta(y)=f(y)-f(x)$、仮定~\\ref{asm:lipschitz}、$f(\\X)\\subseteq[0,1]$、$\\Delta(x^\\star)=0$ と $\\diam(\\X)=\\sqrt d$ から直ちに従う。\n\\end{proof}\n",
    include_end=True)

# B.1 repeated points: one sentence.
cut("\\noindent\\textbf{重複点。}", "\\subsection{ギャップの乗和と累積リグレットの評価}",
    "\\noindent\\textbf{重複点。}\n$i\\ne j$ で $x_i=x_j$ なら補題~\\ref{lem:inst_regret_2L_d}から $\\Delta_i=\\Delta_j=0$ なので、以下の和では重複点を残してよい。\n\n")

# B.2 Lemma (gap-sum bound by packing).
sub("$n=0$ の場合、両方の和を $0$ とする。ノイズあり解析", "ノイズあり解析")
cut("\\begin{proof}\n$a_i=0$ の添字は和に影響しないので", "\\end{proof}\n",
    r"""\begin{proof}
$a_i>0$ の添字だけを考えればよい。$\rho_i=a_i/(KL\sqrt d)\in(0,1]$ とし、$x_i$ を中心とする一辺 $2\rho_i$ の開立方体を $Q_i$ とする。
最大値ノルム $\|\cdot\|_\infty$ について $\norm{v}\le\sqrt d\|v\|_\infty$ なので、仮定から $\rho_i+\rho_j\le\norm{x_i-x_j}/\sqrt d\le\|x_i-x_j\|_\infty$ であり、$Q_i$ は互いに交わらない。
また $\rho_i\le1$ より、各座標で $(x_{i,k}-\rho_i,x_{i,k}+\rho_i)\cap[0,1]$ の長さは $\rho_i$ 以上なので、$\Vol(Q_i\cap\X)\ge\rho_i^d$ である。
体積を足すと $\sum_i\rho_i^d\le\Vol(\X)=1$ となり、式\eqref{eq:packing-moment}を得る。
第2式は、$d>1$ では指数 $d$ と $d/(d-1)$ に対するHölderの不等式から、$d=1$ では第1式から従う。
\end{proof}
""", include_end=True)

# Proof of Theorem 3, d = 1 part.
cut("\\step{任意の初期点のままで最適点を解析上追加する。}", "\\end{proof}\n",
    r"""\step{任意の初期点のままで最適点を解析上追加する。}
$T$ 個の評価点と解析用の $x^\star$ を座標順に $z_1\le\cdots\le z_{T+1}$ と並べ（重複は残す）、$a_k=\Delta(z_k)$ とおく。
$x^\star$ は評価せず、方策がその位置を知る必要もない。$\Delta(x^\star)=0$ なので $\sum_ka_k=R_T$ である。
隣接対の一方が $x^\star$ なら他方のギャップは距離の $L$ 倍以下なので、どの隣接対でも補題~\ref{lem:inst_regret_2L_d}から $a_k+a_{k+1}\le3L(z_{k+1}-z_k)$ である。
これを足し、$z_1\le x^\star\le z_{T+1}$ から従う $a_1+a_{T+1}\le L(z_{T+1}-z_1)$ を加えると
\begin{equation*}
 2R_T=\sum_{k=1}^{T}(a_k+a_{k+1})+a_1+a_{T+1}\le4L(z_{T+1}-z_1)\le4L.
\end{equation*}
\end{proof}
""", include_end=True)

# Proof of Proposition 4: volume constant.
cut("\\step{体積定数の評価。}", "\\step{上界と特別な場合。}",
    "\\step{体積定数の評価。}\n"
    "$\\Gamma(x+1)\\ge(x/e)^x$（$x>0$）から $\\Gamma(d/2+1)^{1/d}\\ge\\sqrt{d/(2e)}$ であり、$(2V_d)^{-1/d}=2^{-1/d}\\Gamma(d/2+1)^{1/d}/\\sqrt\\pi\\ge\\sqrt d/(2\\sqrt{2\\pi e})$ である。\n"
    "$0<\\beta\\le1$ では $\\min\\{T,\\beta u\\}\\ge\\beta\\min\\{T,u\\}$ なので、\\eqref{eq:direct-lower}の下界は $\\frac{1}{4\\sqrt{2\\pi e}}\\min\\{T,\\sqrt d\\,LT^{(d-1)/d}\\}$ 以上である。\n\n")

# C.3 validity lemma: Lipschitz property of minima and maxima.
cut("各伝播錐は $L$-Lipschitzである。", "\\end{proof}",
    "各伝播錐と定数関数 $0,1$ は $L$-Lipschitzであり、有限個の $L$-Lipschitz関数の最小値と最大値も $L$-Lipschitzなので、更新式への帰納法で結論を得る。\n")

# C.4 reduction lemma: empty index set remark.
sub("$\\mathcal I$ が空なら左辺は0とする。\n", "")

# C.5 sum of confidence radii.
cut("\\begin{proof}\n中心 $z$ に割り当てた回数を $a_z$ とする。", "\\end{proof}\n",
    r"""\begin{proof}
中心 $z$ に割り当てた回数を $a_z$ とすると $\sum_{z\in\mathcal Z_m}a_z=T$ である。$z$ への $k$ 回目の割当時刻では、現在の点を含めて当該セルに $k$ 点以上が入っているので、$N_t(z,m)\ge k$ である。
$\gamma_t(z,m)\le\overline\gamma_T(N_t(z,m))$、$\sum_{k=1}^{a}k^{-1/2}\le2\sqrt a$ およびCauchy--Schwarzの不等式から
\begin{equation*}
 \sum_{t=1}^{T}\gamma_t(z_t,m)
 \le2\sigma\sqrt{2\Lambda_T}\sum_{z\in\mathcal Z_m}\sqrt{a_z}
 \le2\sigma\sqrt{2\Lambda_T|\mathcal Z_m|T}.
\end{equation*}
\end{proof}
""", include_end=True)

# C.6 proof of the main theorem, steps 4 and 5.
cut("\\step{4．近似誤差と統計誤差を評価する。}", "以上から、例えば",
    r"""\step{4．近似誤差と統計誤差を評価する。}
式\eqref{eq:scale-selection}と $\max\{a,b\}\le a+b$ から
\begin{equation}
 \eps_mT<2\left[LT^{(d-1)/d}+(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right].
 \label{eq:bias-balanced}
\end{equation}
$\sigma>0$ のとき、式\eqref{eq:scale-conditions}の第2の条件を代入すると
\begin{equation}
 \sqrt{L^d\sigma^2\Lambda_TT\eps_m^{-d}}\le(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}
 \label{eq:variance-balanced}
\end{equation}
であり、$\sigma=0$ では両辺が0である。

\step{5．セル数上界の定数1に由来する項を吸収する。}
式\eqref{eq:single-scale-expanded}に残る項 $\sigma\sqrt{\Lambda_TT}$ を統計項と比べる。
$\sigma\sqrt{\Lambda_TT}\le LT$ なら、$(\sigma\sqrt{\Lambda_TT})^{d+2}\le(LT)^d\sigma^2\Lambda_TT$ の右辺は統計項の $d+2$ 乗に等しいので、$\sigma\sqrt{\Lambda_TT}$ は統計項以下である（$\sigma=0$ を含む）。
このとき、\eqref{eq:single-scale-expanded}、\eqref{eq:bias-balanced}、\eqref{eq:variance-balanced}から
\begin{equation*}
 R_T\le(b_d+2)LT^{(d-1)/d}
 +\left(2+16\sqrt{2K_{\mathrm{cov}}}\right)
  (L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}.
\end{equation*}
$\sigma\sqrt{\Lambda_TT}>LT$ なら同じ比較から統計項は $LT$ を超えるので、自明な $R_T\le L\sqrt d\,T$ から、$R_T$ は統計項の $\sqrt d$ 倍以下である。

""")

# Proof of Corollary 12.
cut("\\step{幾何項は統計項に漸近的に支配される。}", "十分大きい $T$ では幾何項が統計項以下となり、",
    "\\step{幾何項は統計項に漸近的に支配される。}\n"
    "$\\sigma>0$ なので、幾何項と統計項の比は $(L/\\sigma)^{2/(d+2)}\\Lambda_T^{-1/(d+2)}T^{-2/(d(d+2))}$ であり、固定した $L,\\sigma,d$ に対して0に収束する。\n")
cut("補題~\\ref{lem:clean_event_probability}より $\\Prob(\\mathcal E_T^c)\\le T^{-2}$ なので\n\\begin{align}", "\\end{align}\n",
    r"""補題~\ref{lem:clean_event_probability}より $\Prob(\mathcal E_T^c)\le T^{-2}$ なので
\begin{equation}
 \E[R_T]
 \le C_{d,c,C_{\mathcal Z}}\left[LT^{(d-1)/d}
   +(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right]
   +T^{-1}.
 \label{eq:expected-split}
\end{equation}
""", include_end=True)

# Proof of Corollary 11: absorption of T zeta.
cut("格子では式\\eqref{eq:grid_compatibility}から $\\zeta=L\\rho(\\mathcal G)\\le\\eps_M/4$ であり", "最後は $\\Lambda_T>1$ を使った。\n",
    "格子では式\\eqref{eq:grid_compatibility}から $\\zeta=L\\rho(\\mathcal G)\\le\\eps_M/4$ であり、一般の選択則でも $\\zeta\\le\\eps_M/4$ を仮定する。"
    "これと\\eqref{eq:depth-interval}、$\\Lambda_T>1$ から\n"
    "\\begin{equation*}\n T\\zeta\\le\\frac{T\\eps_T^\\star}{8}\n \\le\\frac18\\left[LT^{(d-1)/d}+(L^d\\sigma^2\\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\\right].\n\\end{equation*}\n",
    include_end=True)

P.write_text(t, encoding="utf-8")
print("ok")
