import pathlib
p = pathlib.Path('japanese_reference/main.tex'); s = p.read_text()
def rep(old, new):
    global s
    n = s.count(old); assert n == 1, (n, old[:80]); s = s.replace(old, new)
# 1. delete the width paragraph
rep(r'''\noindent\textbf{包絡線の幅との関係。}
同じ条件では、補題~\ref{lem:inst_regret_by_width}の証明から
\begin{equation}
 \Delta_{t+1}\le2w_t(x_{t+1})+\zeta
 \label{eq:approx-width}
\end{equation}
も成立する。式~\eqref{eq:inst_regret_grid}と付録~\ref{app:grid}の最大化誤差は、この評価に対応する。
格子条件は同じ次数を保証する十分条件であり、全ての関数・全ての選択則に対する必要条件とは主張しない。

''', '')
# 2. rewrite the incremental-update proof
rep(r'''\begin{proof}[増分更新の同値性]
$t$ で訪問されない既活性セルは $N_t=N_{t-1}$、$\widehat\mu_t=\widehat\mu_{t-1}$。
一方、$\delta_{t,m,z}$ は減少するので $\gamma_t\ge\gamma_{t-1}$ である。
従って
\begin{equation}
 U_{t,z,m}(x)\ge U_{t-1,z,m}(x)\ge\ub_{t-1}(x).
\end{equation}
このセルの錐は保存上界をさらに下げない。
未訪問で非活性のままのセルは、もともと最小値に入らない。
したがって、現在訪問されたセルの新上界と保存上界の最小値だけで同じ更新が得られる。
下側についても不等号を逆にして同様である。
\end{proof}''', r'''\begin{proof}[増分更新の同値性]
ここで更新対象となるのは、時刻 $t$ の観測点 $x_t$ を含むセルに対応する局所上側錐 $U_{t,z,m}$ である。
各局所錐はセル内に限らず全ての $x\in\X$ に対して定義され、その点ごとの最小値が大域的な上側包絡線を与えることに注意する。

時刻 $t$ に訪問されない既活性セル $(z,m)$ では
\begin{equation}
 N_t(z,m)=N_{t-1}(z,m),\qquad
 \widehat\mu_t(z,m)=\widehat\mu_{t-1}(z,m).
\end{equation}
一方、$\delta_{t,m,z}$ は $t$ について減少するので
\begin{equation}
 \gamma_t(z,m)\ge\gamma_{t-1}(z,m).
\end{equation}
従って、全ての $x\in\X$ について
\begin{equation}
 U_{t,z,m}(x)\ge U_{t-1,z,m}(x)\ge\ub_{t-1}(x).
 \label{eq:incremental-monotone}
\end{equation}
したがって、訪問されなかった既活性セルの局所錐を再計算しても、保存済みの大域上側包絡線 $\ub_{t-1}$ を新たに下げることはない。
未訪問で非活性のセルは、そもそも上側包絡線を構成する最小値には含まれない。

一方、時刻 $t$ の観測点を含むセルでは、$N_t$ と $\widehat\mu_t$ が更新されるため、その新しい局所錐 $U_{t,z,m}$ は小さくなり得る。
この局所錐はLipschitz伝播によってセル外を含む全ての $x\in\X$ に作用するので、他のセル領域上の大域上側包絡線を下げることもある。
この効果は、更新された局所錐と保存上界 $\ub_{t-1}$ の点ごとの最小値を取ることで全て反映される。

よって、時刻 $t$ の観測点を含むセルの局所錐だけを更新し、それらと保存上界 $\ub_{t-1}$ の点ごとの最小値を取る処理は、丸め誤差を除けば、全活性セルの局所錐を毎回再計算して最小値を取る更新式と数学的に同値である。
下側包絡線についても、不等号と最大・最小を逆にして同様である。
\end{proof}''')
assert 'eq:approx-width' not in s
p.write_text(s); print('ok')
