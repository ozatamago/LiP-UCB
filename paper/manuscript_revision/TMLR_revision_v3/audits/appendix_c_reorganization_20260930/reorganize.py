"""Reassemble Appendix C from immutable source slices and update dependent text."""
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'main.before.tex'
TARGET=HERE.parent.parent/'japanese_reference/main.tex'
s=SOURCE.read_text()

def part(a,b):
    assert a in s and b in s,(a,b)
    return s[s.index(a):s.index(b,s.index(a))]

def once(old,new):
    global s
    assert s.count(old)==1,(old[:100],s.count(old))
    s=s.replace(old,new,1)

c_start=r'\section{ノイズあり解析の証明}\label{app:noisy_proofs}'
c_end=r'\section{実験の実装と詳細な結果}'
setup=part(r'\subsection{設定と記法}',r'\noindent\textbf{幅に基づく計数のための二進集合。}')
setup=setup[:setup.index(r'$r_m$ は $m$ について減少するから、')]
setup=setup.replace('セル統計と包絡線は節~', 'セル統計と包絡線は節~',1)
base=r'''\begin{equation}
 b_d=\begin{cases}2,&d=1,\\5\sqrt d,&d\ge2\end{cases}
 \label{eq:base-constant}
\end{equation}
ここで $b_d$ は幾何項の係数である。

'''
setup += base
clean=part(r'\subsection{良事象と伝播包絡線の妥当性}',r'\subsection{幅と観測後誤差に基づくリグレットへの帰着}')
geom=part('\\begingroup\n\\renewcommand{\\theaddedlemma}{19a}',r'\subsection{単位立方体に対する充填上界}')
geom=geom.replace('\\begingroup\n\\renewcommand{\\theaddedlemma}{19a}',r'\begingroup',1)
geom=geom.replace('\\begingroup\n\\renewcommand{\\theaddedlemma}{19b}',r'\begingroup',1)
packing=part(r'\subsection{単位立方体に対する充填上界}',r'\subsection{遠方項の上界}')
stat_prefix=part(r'\subsection{近傍観測による局所的な幅と観測後誤差の制御}',r'\begin{lemma}[活性セルが導く幅の上界]')
post_cell=part('\\begingroup\n\\renewcommand{\\theaddedlemma}{22a}',r'\subsection{近傍項の上界と観測後の信頼半径の総和}')
post_cell=post_cell.replace('\\begingroup\n\\renewcommand{\\theaddedlemma}{22a}',r'\begingroup',1)
radius=part('\\begingroup\n\\renewcommand{\\theaddedlemma}{24a}',r'\subsection{詳細な閾値形式と主定理の証明}')
radius=radius.replace('\\begingroup\n\\renewcommand{\\theaddedlemma}{24a}',r'\begingroup',1)
single=part('\\begingroup\n\\renewcommand{\\theaddedproposition}{25a}',r'\subsection{有限格子上での包絡線最大化}')
single=single.replace('\\begingroup\n\\renewcommand{\\theaddedproposition}{25a}',r'\begingroup',1)
width=part(r'\begin{lemma}[幅による瞬時リグレットの制御]',r'\begin{lemma}[累積幅による幅に基づく上界]')
grid=part(r'\subsection{有限格子上での包絡線最大化}',c_end)
grid=grid[:grid.index(r'\subsection{近最適次元による条件付きの精緻化}')]
grid=grid.replace('\\begingroup\n\\renewcommand{\\theaddedlemma}{13a}',r'\begingroup',1)

# The original expectation proof was inside Appendix A's comparison.
expect=part(r'\phantomsection\label{v3:proof-expectation}',
            r'固定した $L,\sigma>0$ と $\delta=T^{-2}$ では、期待累積リグレットは')
expect=expect.replace('定理~\\ref{thm:regret_bound_local_threshold_maintext}または系~\\ref{cor:finite_grid_maximization}', '定理~\\ref{thm:regret_bound_local_threshold_maintext}または系~\\ref{cor:finite_grid_maximization}')

celltotal=part(r'$r_m$ は $m$ について減少するから、',
               r'\noindent\textbf{幅に基づく計数のための二進集合。}')
celltotal=celltotal.replace('この評価には、付録~\\ref{app:cube_packing}の幾何学的な充填上界を用いる。',
                            'この評価には、上の充填上界を用いた。')
packing += r'''\begin{remark}[被覆定数の一つの実現方法]
各スケールの中心を極大 $r_m$-分離集合として選ぶと、中心の $r_m$-球は $\X$ を被覆し、仮定~\ref{ass:multiscale_cover}を $c=C_{\mathcal Z}=1$ で満たす。
この構成は被覆の存在例であり、実験で使う有限の格子中心に同じ定数が自動的に適用されるという意味ではない。
\end{remark}

'''+celltotal

roadmap=r'''\subsection{証明の見取り図}
\label{app:noisy_roadmap}
仮定~\ref{asm:lipschitz}とアルゴリズム~\ref{alg:noisy_ps_ucb_interval_tightening}の厳密最大化による選択則を用いる。
まず、良事象 $\mathcal E_T$ の確率を補題~\ref{lem:clean_event_probability}で評価する。
その事象上では、伝播包絡線の妥当性、時間単調性、空間Lipschitz性が成立する（補題~\ref{lem:validity_interval_tightening}）。
これらの性質と選択則により、累積リグレットを
\begin{equation}
 R_T\le b_dLT^{(d-1)/d}+2\sum_{t=1}^{T}\omega_t,
 \qquad \omega_t=\ub_t(x_t)-f(x_t)
 \label{eq:noisy-roadmap}
\end{equation}
と分ける。係数 $b_d$ と観測後誤差 $\omega_t$ は次節で定義する。
幾何項の証明は、ノイズなし解析の補題~\ref{v3:lem-gap-packing}を再利用する。

任意の保持スケール $m$ では、$\omega_t\le4Lr_m+2\gamma_t(z_t,m)$（補題~\ref{v3:lem-post-cell}）。
従って観測後誤差の和は $\eps_mT+4\sum_t\gamma_t(z_t,m)$ 以下であり、
後者は $8\sigma\sqrt{2\Lambda_T|\mathcal Z_m|T}$ 以下となる（補題~\ref{v3:lem-radius-sum}）。
この任意のスケールでの評価を命題~\ref{v3:prop-single-scale}にまとめる。
最後に、充填数によるセル数の上界（補題~\ref{lem:cube_packing_bound}、仮定~\ref{ass:multiscale_cover}）を代入し、
空間近似誤差と統計誤差が釣り合う保持スケールを解析上選ぶ。
この選択はアルゴリズムの深さや更新則を変更しない。

本稿のリグレット保証は入力次元 $d$ で述べる。
付録~\ref{app:experimental_implementation_details}の数値的な形状指標 $d_{\mathrm{near}}$ で保証の指数を置き換えることは主張しない。
以下の証明本体は、共通の問題設定・アルゴリズム・仮定の下で、必要な結果を順に示す。
付録Cの外から再利用する幾何補題は補題~\ref{v3:lem-gap-packing}である。

'''

stat=stat_prefix.replace('\\subsection{近傍観測による局所的な幅と観測後誤差の制御}\n\\label{app:noisy_local_width_control}',
                         '\\subsection{セルによる観測後誤差と信頼半径の総和}\n\\label{app:noisy_local_width_control}')
stat += post_cell + radius
geom=r'\subsection{観測後誤差によるリグレットの帰着（幾何項）}'+'\n'+r'\label{app:noisy_width_reduction}'+'\n'+geom
packing=packing.replace(r'\subsection{単位立方体に対する充填上界}',r'\subsection{充填上界とセル数}',1)
single=r'\subsection{任意の保持スケールによる上界と主定理の証明}'+'\n'+r'\label{app:proof_thm_regret_bound_local_threshold}'+'\n'+single
# Remove duplicate label from the old C.7 body (there was none after slicing).
grid=grid.replace(r'\subsection{有限格子上での包絡線最大化}',r'\subsection{有限格子上での包絡線最大化}',1)
grid=grid.replace(r'\label{app:finite_grid_maximization}',r'\label{app:finite_grid_maximization}'+'\n'+width,1)
grid += r'''\noindent\textbf{期待値上界への適用。}
系~\ref{v3:cor-expectation}の証明で示した期待値への移行は、
系~\ref{cor:finite_grid_maximization}の右辺にも適用できる。
この場合も、実行に用いた信頼水準と上界に代入する信頼水準を同一にする。

'''
C=c_start+'\n'+roadmap+setup+clean+geom+stat+packing+single+expect+grid
s=s[:s.index(c_start)]+C+s[s.index(c_end):]

# Move expectation proof out of Appendix A.
assert s.count(expect)==2
s=s.replace(expect,'',1)
once(r'固定した $L,\sigma>0$ と $\delta=T^{-2}$ では、期待累積リグレットは',
     r'系~\ref{v3:cor-expectation}により、固定した $L,\sigma>0$ と $\delta=T^{-2}$ では、期待累積リグレットは')

# Main-text dependencies and unused notation.
once(r'\newcommand{\logplus}{\log_{+}}'+'\n','')
once('解析用に $\\varepsilon_{M+1}=2^{-(M+1)}$ も定義するが、スケール $M+1$ のセルは保持しない。'+'\n','')
once('近傍・遠方の幅に基づく計数は、詳細な閾値評価と、追加の局所被覆・深さ条件を必要とする近最適次元の補足に用いる。','')
once('再スケーリングの後では、Lipschitz定数\\(L\\)が1より小さくなりうる。ノイズあり設定の複数スケール解析は、このとき生じる粗いスケールも扱う（仮定~\\ref{ass:scale_depth}、および付録~\\ref{app:near_term_bound}の補題~\\ref{lem:near_term_bound_local_threshold}）。',
     '再スケーリングの後では、Lipschitz定数\\(L\\)が1より小さくなりうる。ノイズあり設定の複数スケール解析は、このとき生じる粗いスケールも扱う（仮定~\\ref{ass:scale_depth}、付録~\\ref{v3:proof-lip-main}の証明）。')
old=part(r'\begin{definition}[信頼区間の対数因子と局所閾値]',r'\begin{theorem}[LiP-UCB の累積リグレット上界]')
new=r'''\begin{definition}[信頼区間の対数因子]
\label{def:confidence_log_factor}
\begin{equation}
 \Lambda_T=\log\frac{\pi^2T^2S_M}{3\delta},
 \qquad \overline\gamma_T(n)=\sigma\sqrt{\frac{2\Lambda_T}{n}}
 \quad(n\ge1).
 \label{eq:lambda}
\end{equation}
\end{definition}

'''
once(old,new)
s=s.replace('def:local_threshold_nmloc','def:confidence_log_factor')
old=r'''\begin{equation}
 b_d=\begin{cases}2,&d=1,\\5\sqrt d,&d\ge2\end{cases}
 \label{eq:base-constant}
\end{equation}
と置くと、各内部乱数実現について'''
new=r'''付録~\ref{app:noisy_setup}で定義する $b_d$（$d=1$ で $2$、$d\ge2$ で $5\sqrt d$）を用いると、各内部乱数実現について'''
once(old,new)
once('幅に基づく近傍・遠方の計数は、命題~\\ref{prop:noisy_regret_epsilon_form}と付録~\\ref{app:near_optimality_dimension}の補助解析として扱う。'+'\n'+'近最適次元による次数の精緻化には、局所被覆条件に加えて、必要なスケールを保持する深さ条件が必要である。'+'\n','')

# Empirical shape metric remains, but no theorem predicts its rate column.
once('near-optimality dimension \\(d_{\\mathrm{near}}\\)は数値的に推定した。'+'\n'+'理論値が既知の問題では、推定値は理論値と一致した。',
     '最適点近傍のセル数の増え方を表す\\(d_{\\mathrm{near}}\\)を、指定した有限の解像度範囲で数値的に推定した。この値は本稿のリグレット保証の指数ではない。')
once('最後の列は、解析が予測するレートの指数$(d_{\\mathrm{near}}+1)/(d_{\\mathrm{near}}+2)$である。',
     '$d_{\\mathrm{near}}$は数値的な形状指標であり、本稿の保証の指数を与えない。')
once(r'\begin{tabular}{lrrrrr}',r'\begin{tabular}{lrrrr}')
once(r'問題 & $d$ & $L$ & $f^\star$ & $d_{\mathrm{near}}$ & \shortstack{予測レート\\の指数} \\',
     r'問題 & $d$ & $L$ & $f^\star$ & $d_{\mathrm{near}}$ \\')
s=re.sub(r'^(\\texttt\{(?:triangle|sine|single|multi|ridge)[^\n]+?) & \$0\.[0-9]{3}\$ \\\\$' ,r'\1 \\\\',s,flags=re.M)
# The regex above targets the seven benchmark rows only; assert no old rate entries.
assert '予測レート' not in s

# Explain the balanced terms without deleting the additive coverage term.
start=s.index('命題~\\ref{prop:noisy_regret_epsilon_form}の\\(\\epsilon\\)形式では、統計項は')
end=s.index('この依存性のもとでは、LiP-UCBとHOOの和集合上界の違いだけで',start)
s=s[:start]+r'''命題~\ref{v3:prop-single-scale}に式~\eqref{eq:cell-bound}を代入すると、
式~\eqref{eq:single-scale-expanded}の上界を得る。
このうち保持スケールの選択に関わる二項は
$\eps_mT$ と $\sqrt{L^d\sigma^2\Lambda_TT\eps_m^{-d}}$ である。
これらを釣り合わせると、$(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}$ が現れる。
セル数上界の定数 $1$ に由来する $D_{\mathrm{cov}}\sigma\sqrt{\Lambda_TT}$ も式~\eqref{eq:single-scale-expanded}に残り、定理の証明では場合分けによって処理する。
HOOとの対数因子の比較は、この釣合式で $\Lambda_T$ と $\log T$ を入れ替える感度比較である。総上界の係数比や実測差の説明ではない。
'''+s[end:]
once('near-optimality dimensionの異なる二つの問題の間でGridUCBとの優劣が入れ替わるという予想は、中央値では支持された。',
     '数値的な形状指標 $d_{\\mathrm{near}}$ が異なる二つの問題では、GridUCBとの優劣が入れ替わるという予想が、中央値について支持された。この比較から保証の指数の改善は導かない。')

# Use the existing shared theorem counter. Remove all manually assigned numbers.
s=s.replace(r'\newtheorem{addedlemma}{補題}',r'\newtheorem{addedlemma}{補題}[section]')
s=s.replace(r'\newtheorem{addedcorollary}{系}',r'\newtheorem{addedcorollary}{系}[theorem]'+'\n'+r'\renewcommand{\theaddedcorollary}{\thetheorem\alph{addedcorollary}}')
s=s.replace(r'\newtheorem{addedproposition}{命題}',r'\newtheorem{addedproposition}{命題}[section]')
s=re.sub(r'\\renewcommand\{\\theadded(?:lemma|corollary|proposition)\}\{[^{}]+\}\n','',s)
# Remove empty number-scoping groups while retaining theorem bodies.
s=s.replace(r'\begingroup'+'\n'+r'\begin{added',r'\begin{added')
s=s.replace(r'\end{addedcorollary}'+'\n'+r'\endgroup',r'\end{addedcorollary}')
s=s.replace(r'\end{addedproposition}'+'\n'+r'\endgroup',r'\end{addedproposition}')
s=s.replace(r'\end{addedlemma}'+'\n'+r'\endgroup',r'\end{addedlemma}')

# Internal assertions before writing.
assert s.count(r'\label{app:noisy_setup}')==1
assert s.count(r'\label{app:cube_packing}')==1
assert s.count(r'\label{v3:proof-expectation}')==1
for banned in [r'\logplus',r'\varepsilon_{M+1}',r'n_m^{\mathrm{loc}}',r'\label{app:near_optimality_dimension}',r'\label{prop:noisy_regret_epsilon_form}',r'\label{lem:cum_regret_by_width}']:
    assert banned not in s,banned
s=s.replace('従って観測後誤差の和は $\\eps_mT+4\\sum_t\\gamma_t(z_t,m)$ 以下であり、\n後者は $8\\sigma\\sqrt{2\\Lambda_T|\\mathcal Z_m|T}$ 以下となる（補題~\\ref{v3:lem-radius-sum}）。',
            '従って $2\\sum_t\\omega_t\\le\\eps_mT+4\\sum_t\\gamma_t(z_t,m)$ であり、\n信頼半径の総和に対する補題~\\ref{v3:lem-radius-sum}から、最後の項は $8\\sigma\\sqrt{2\\Lambda_T|\\mathcal Z_m|T}$ 以下となる。')
s=s.replace('\\begin{proof}[系~\\ref{v3:cor-expectation}の証明]\n$\\mathcal E_T$ 上で $R_T\\le B_T(\\delta)$、$\\Prob(\\mathcal E_T^c)\\le\\delta$ である。',
            '\\begin{proof}[系~\\ref{v3:cor-expectation}の証明]\nまず、任意の非負確率変数 $R$ と事象 $E$ について、$\\Prob(E^c)\\le\\delta$、$E$ 上で $R\\le B$、全事象で $R\\le D$ なら、\\(\\E R\\le B+\\delta D\\) である。\nこれを $R=R_T$、$E=\\mathcal E_T$、$B=B_T(\\delta)$ に適用する。')
s=s.replace('問題の集合は、入力次元$d$、near-optimality dimension $d_{\\mathrm{near}}$、および','$d_{\\mathrm{near}}$は有限解像度で推定した形状指標である。問題の集合は、入力次元$d$、この指標、および',1)
s=s.replace('これらの性質と選択則により、累積リグレットを\n\\begin{equation}', 'これらの性質と選択則により、累積リグレットを次の形で抑える。係数 $b_d$ は $d=1$ で $2$、$d\\ge2$ で $5\\sqrt d$ とし、次節の式~\\eqref{eq:base-constant}で定義する。\n\\begin{equation}',1)
s=s.replace('と分ける。係数 $b_d$ と観測後誤差 $\\omega_t$ は次節で定義する。', 'と分ける。観測後誤差 $\\omega_t$ は次節で改めて定義する。',1)
s=s.replace('任意の保持スケール $m$ では、$\\omega_t\\le4Lr_m+2\\gamma_t(z_t,m)$', '任意の保持スケール $m$ で、$x_t$ を含むセルの中心を $z_t$ と選ぶと、$\\omega_t\\le4Lr_m+2\\gamma_t(z_t,m)$',1)
TARGET.write_text(s)
print('Reorganized Appendix C and its dependencies:',len(SOURCE.read_text().splitlines()),'->',len(s.splitlines()),'lines')
