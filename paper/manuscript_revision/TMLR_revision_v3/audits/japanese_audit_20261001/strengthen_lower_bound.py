"""Replace the cube-partition lower bound of Proposition 7 by a volume argument with a uniform prior on the peak centre.
Yields c_d ~ sqrt(d): V_T(L) = Theta(min{T, sqrt(d) L T^{(d-1)/d}}) with absolute constants."""
import pathlib
root = pathlib.Path(__file__).resolve().parents[2]
jp = root / 'japanese_reference' / 'main.tex'
src = jp.read_text()
def rep(old, new):
    global src
    assert src.count(old) == 1, (src.count(old), old[:90])
    src = src.replace(old, new)

# ---- Proposition 7 statement ----
rep(r'''$d\ge1$、$T\ge1$、$L>0$ とする。節~\ref{sec:problem_setting}で定義した、値域 $[0,1]$ の関数クラス $\mathcal F_L$ と適応的乱択方策に対する $V_T(L)$ は、
\begin{equation}
 c_d\min\{T,LT^{(d-1)/d}\}
 \le V_T(L)\le\min\{T,\,u_dLT^{(d-1)/d}\},
 \qquad
 c_d=\frac{1}{8\,2^{1/d}},\quad
 u_d=\begin{cases}2,&d=1,\\3\sqrt d,&d\ge2\end{cases}
 \label{eq:direct-lower}
\end{equation}
を満たす。したがって $V_T(L)=\Theta_d(\min\{T,LT^{(d-1)/d}\})$ である。
特に $0<L\le T^{1/d}$ では
\begin{equation}
 c_dLT^{(d-1)/d}\le V_T(L)\le u_dLT^{(d-1)/d}
 \label{eq:literature-lower}
\end{equation}
であり、$d=1$、$0<L\le T$ では
\begin{equation}
 \frac{L}{16}\le V_T(L)\le2L,
 \qquad V_T(L)=\Theta(L).
 \label{eq:minimax-order}
\end{equation}
隠れた定数は $L,T$ に依存しない。定数 $c_d$ の最適性は主張しない。''',
r'''$d\ge1$、$T\ge1$、$L>0$ とし、$V_d=\pi^{d/2}/\Gamma(d/2+1)$ を $\mathbb R^d$ の単位球の体積とする。節~\ref{sec:problem_setting}で定義した、値域 $[0,1]$ の関数クラス $\mathcal F_L$ と適応的乱択方策に対する $V_T(L)$ は、
\begin{equation}
 \frac12\min\bigl\{T,\,(2V_d)^{-1/d}LT^{(d-1)/d}\bigr\}
 \le V_T(L)\le\min\{T,\,u_dLT^{(d-1)/d}\},
 \qquad
 u_d=\begin{cases}2,&d=1,\\3\sqrt d,&d\ge2\end{cases}
 \label{eq:direct-lower}
\end{equation}
を満たす。$(2V_d)^{-1/d}\ge\sqrt d/(2\sqrt{2\pi e})$ なので、
\begin{equation}
 \frac{1}{4\sqrt{2\pi e}}\min\{T,\sqrt d\,LT^{(d-1)/d}\}
 \le V_T(L)\le3\min\{T,\sqrt d\,LT^{(d-1)/d}\}
 \label{eq:literature-lower}
\end{equation}
であり、$V_T(L)=\Theta(\min\{T,\sqrt d\,LT^{(d-1)/d}\})$ の隠れた定数は $d,L,T$ のいずれにも依存しない（$4\sqrt{2\pi e}<17$）。
特に $0<L\le T^{1/d}/\sqrt d$ では $(\sqrt d/17)\,LT^{(d-1)/d}\le V_T(L)\le3\sqrt d\,LT^{(d-1)/d}$ であり、$d=1$、$0<L\le T$ では
\begin{equation}
 \frac{L}{8}\le V_T(L)\le2L,
 \qquad V_T(L)=\Theta(L).
 \label{eq:minimax-order}
\end{equation}
定数の最適性は主張しない。''')

rep(r'''固定した $L$ に対して、条件 $L\le T^{1/d}$ は十分長いホライズンで成立する。
下界の証明では、\citet[ICML版命題~6]{malherbe2017}と同種の局所的なピークの構成を用い、値域制約と累積リグレットへの適用を本稿で明示する。
固定した $L$ に対する $T$ の指数は、\citet[定理~2]{gokcesu2022minimax}が平均リグレットについて被覆半径の議論で示した下界と一致する。命題~\ref{v3:cor-minimax}は、この下界を乱択方策の期待値と値域制約を含む形で有限の $T$ について述べたものである。''',
r'''固定した $d,L$ に対して、条件 $L\le T^{1/d}/\sqrt d$ は十分長いホライズンで成立する。
下界の証明では、\citet[ICML版命題~6]{malherbe2017}と同種の局所的なピークを、中心を一様に選んで隠し、ピークが評価点に当たる確率を体積で抑える。
固定した $L$ に対する $T$ の指数と $\sqrt d$ は、\citet[定理~2]{gokcesu2022minimax}が平均リグレットについて被覆半径の議論で示した下界と一致する。命題~\ref{v3:cor-minimax}は、この下界を乱択方策の期待値と値域制約を含む形で、有限の $T$ について定数を明示して述べたものである。''')

# ---- abstract & conclusion ----
rep(r'''一致する下界により、値域 $[0,1]$ のLipschitzクラスにおけるミニマックス累積リグレットが $\Theta_d(\min\{T,LT^{(d-1)/d}\})$ であることを確立する。''',
    r'''一致する下界により、値域 $[0,1]$ のLipschitzクラスにおけるミニマックス累積リグレットが、$d$ に依存しない定数の範囲で $\Theta(\min\{T,\sqrt d\,LT^{(d-1)/d}\})$ であることを確立する。''')
rep(r'''したがってPS方策は、ノイズなしLipschitz最適化のミニマックス率 $\Theta_d(\min\{T,LT^{(d-1)/d}\})$ を達成する''',
    r'''したがってPS方策は、ノイズなしLipschitz最適化のミニマックス率 $\Theta(\min\{T,\sqrt d\,LT^{(d-1)/d}\})$ を、$d$ に依存しない定数の範囲で達成する''')

# ---- Table 1 cells ----
rep(r'''\(O_d\!\left(L\,T^{(d-1)/d}\right)\)\\
{\footnotesize （本研究）}''', r'''\(O\!\left(\sqrt d\,L\,T^{(d-1)/d}\right)\)\\
{\footnotesize （本研究）}''')
rep(r'''\(\Omega_d\!\left(LT^{(d-1)/d}\right)\)\\
{\footnotesize 本稿の命題~\ref{v3:cor-minimax}}''', r'''\(\Omega\!\left(\sqrt d\,LT^{(d-1)/d}\right)\)\\
{\footnotesize 本稿の命題~\ref{v3:cor-minimax}}''')
rep(r'''ノイズなしの比較範囲 $0<L\le T^{1/d}$、''', r'''ノイズなしの比較範囲 $0<L\le T^{1/d}/\sqrt d$、''')

# ---- Appendix A.1 ----
rep(r'''ノイズなしの本研究の上下界は $0<L\le T^{1/d}$ の範囲で比較する。
下界は、\citet[ICML版命題~6]{malherbe2017}の証明と同種の局所的なピークの構成を値域 $[0,1]$ に合わせ、累積リグレットについて導いた命題~\ref{v3:cor-minimax}である。
固定した $L$ に対して、この条件は十分大きい $T$ で成立する。''',
r'''ノイズなしの本研究の上下界は $0<L\le T^{1/d}/\sqrt d$ の範囲で比較する。
下界は、\citet[ICML版命題~6]{malherbe2017}の証明と同種の局所的なピークの中心を一様に選び、値域 $[0,1]$ に合わせて累積リグレットについて導いた命題~\ref{v3:cor-minimax}である。
固定した $d,L$ に対して、この条件は十分大きい $T$ で成立する。''')
rep(r'''乱択方策の期待値、値域制約から生じる $\min\{T,\cdot\}$ の飽和、および定数は同論文では扱われないので、これらを明示した命題~\ref{v3:cor-minimax}と並記した。
一方、命題~\ref{v3:cor-minimax}の定数 $c_d$ は $\sqrt d$ を含まないため、$d$ への依存性では同論文の表示のほうが鋭い。''',
r'''乱択方策の期待値、値域制約から生じる $\min\{T,\cdot\}$ の飽和、および定数は同論文では扱われないので、これらを明示した命題~\ref{v3:cor-minimax}と並記した。
両者の $d$ への依存性 $\sqrt d$ は一致し、命題~\ref{v3:cor-minimax}では上界との比が $d$ に依存しない定数で抑えられる。''')

# ---- Appendix B.4: preface sentence and proof ----
rep(r'''この評価は、既存の単純リグレット下界からの直接的な帰結である。次に、局所的なピークを隠す標準的な構成により、値域と乱択の扱いを明示して、$L$ への依存性を一様に評価する命題~\ref{v3:cor-minimax}を証明する。''',
    r'''この評価は、既存の単純リグレット下界からの直接的な帰結であるが、$d$ への依存性は $1/\sqrt d$ である。次に、局所的なピークの中心を一様に選んで隠す構成により、値域と乱択の扱いを明示し、$L$ への依存性を一様に、$d$ への依存性を $\sqrt d$ に評価する命題~\ref{v3:cor-minimax}を証明する。''')

start = src.index(r'\begin{proof}[命題~\ref{v3:cor-minimax}の証明]')
end = src.index(r'\end{proof}', start) + len(r'\end{proof}')
new_proof = r'''\begin{proof}[命題~\ref{v3:cor-minimax}の証明]
$\rho=(2TV_d)^{-1/d}$、$a=\min\{1,L\rho\}$ とおき、各 $z\in\X$ に対して
\begin{equation*}
 f_z(x)=\pos{a-L\norm{x-z}}
\end{equation*}
を作る。$B(x,\rho)$ は中心 $x$、半径 $\rho$ の開球を表す。

\step{関数クラスへの所属。}
距離関数は1-Lipschitzで、正部分を取る写像も1-Lipschitzなので
\begin{equation*}
 |f_z(x)-f_z(y)|\le L\big|\norm{x-z}-\norm{y-z}\big|
 \le L\norm{x-y}.
\end{equation*}
また $0\le f_z\le a\le1$、$f_z(z)=a=\max_{x\in\X}f_z(x)$ であり、$f_z\in\F$ である。
正の領域 $\{x:f_z(x)>0\}$ は半径 $a/L\le\rho$ の開球 $B(z,\rho)$ に含まれる。

\step{乱択を固定したときの履歴の一致。}
任意の適応的乱択方策を取り、全内部乱数を $u$ に固定する。
すべての観測が0であった場合の決定的な評価点列を
$x_1^0(u),\ldots,x_T^0(u)$ と書き、$E(u)=\bigcup_{t\le T}B(x_t^0(u),\rho)$ とおく。

$z\notin E(u)$ を満たす $z$ を固定する。
初回点は観測前なので、実際の $f_z$ の下でも $x_1^0(u)$ であり、$\norm{x_1^0(u)-z}\ge\rho\ge a/L$ から観測は0となる。
第 $t-1$ 回までの履歴が0の履歴と一致したなら、
第 $t$ 回の選択も $x_t^0(u)$ で、やはり観測は0となる。
帰納法により全 $T$ 回の履歴が一致し、$R_T(\mathcal A,f_z;u)=Ta$ である。

\step{中心の分布と体積評価。}
中心 $z$ を、方策の乱数とは独立に $\X$ 上の一様分布から選ぶ。
各 $u$ について、例外集合の体積は
\begin{equation*}
 \Vol(E(u)\cap\X)\le\sum_{t=1}^{T}\Vol(B(x_t^0(u),\rho))=TV_d\rho^d=\frac12
\end{equation*}
なので、$\Pr(z\notin E(u))\ge1/2$ であり、$\E_z[R_T(\mathcal A,f_z;u)]\ge Ta/2$ となる。
内部乱数の期待値を取ると
\begin{equation*}
 \sup_{f\in\F}\E_{\mathcal A}[R_T]
 \ge\E_z\E_{\mathcal A}[R_T(\mathcal A,f_z)]
 \ge\frac T2\min\{1,L\rho\}
 =\frac12\min\bigl\{T,(2V_d)^{-1/d}LT^{(d-1)/d}\bigr\}.
\end{equation*}
任意の方策について成立するので、式\eqref{eq:direct-lower}の下界を得る。
中心の分布は予算に依存するが、実現した乱数にも途中の評価点にも依存しない。

\step{体積定数の評価。}
$x>0$ に対して $\Gamma(x+1)=\int_0^\infty t^xe^{-t}\,dt\ge x^x\int_x^\infty e^{-t}\,dt=(x/e)^x$ なので、
$\Gamma(d/2+1)^{1/d}\ge\sqrt{d/(2e)}$、したがって
\begin{equation*}
 (2V_d)^{-1/d}=2^{-1/d}\,\frac{\Gamma(d/2+1)^{1/d}}{\sqrt\pi}
 \ge\frac12\sqrt{\frac{d}{2\pi e}}
 =\frac{\sqrt d}{2\sqrt{2\pi e}}.
\end{equation*}
$0<c\le1$ のとき $\min\{T,cX\}\ge c\min\{T,X\}$ であるから、\eqref{eq:direct-lower}の下界は
$\frac{1}{4\sqrt{2\pi e}}\min\{T,\sqrt d\,LT^{(d-1)/d}\}$ 以上である。

\step{上界と特別な場合。}
上界は、定理~\ref{thm:regret_bound_d_geometric}の $R_T\le u_dLT^{(d-1)/d}$ と、値域 $[0,1]$ から従う $R_T\le T$ を組み合わせる。
$u_d\le3\sqrt d$ なので $\min\{T,u_dLT^{(d-1)/d}\}\le3\min\{T,\sqrt d\,LT^{(d-1)/d}\}$ であり、式\eqref{eq:literature-lower}を得る。
$0<L\le T^{1/d}/\sqrt d$ では両辺の最小値が $\sqrt d\,LT^{(d-1)/d}$ となり、$4\sqrt{2\pi e}<17$ から述べた評価が従う。
$d=1$ では $V_1=2$ なので\eqref{eq:direct-lower}の下界は $\min\{T/2,L/8\}$ であり、$0<L\le T$ なら $L/8$ となる。上界の係数は $u_1=2$ であり、\eqref{eq:minimax-order}を得る。
\end{proof}'''
src = src[:start] + new_proof + src[end:]

jp.write_text(src)
print('ok')
