import pathlib, re
p = pathlib.Path('japanese_reference/main.tex'); s = p.read_text()
def rep(old, new):
    global s
    n = s.count(old); assert n == 1, (n, old[:80]); s = s.replace(old, new)

# 1. main text eq (27)
rep(r'''近似最大化では、同じ実行について
\begin{equation}
 \Delta_{t+1}\le2w_t(x_{t+1})+L\rho(\mathcal G)\label{eq:inst_regret_grid}
\end{equation}
も成り立つ。系~\ref{cor:finite_grid_maximization}の条件は同じ次数を保証する十分条件であり、必要条件とは主張しない。''',
 r'''系~\ref{cor:finite_grid_maximization}の条件は同じ次数を保証する十分条件であり、必要条件とは主張しない。''')

# 2. delete lemma 28
a = s.index(r'\begin{lemma}[幅による瞬時リグレットの制御]')
b = s.index(r'\begin{lemma}[一様な最大化誤差を許す観測後誤差上界]')
assert 'eq:width-instant' in s[a:b] and s[a:b].count(r'\end{proof}') == 1
s = s[:a] + s[b:]

# 3. App D excess paragraph
rep(r'''\eqref{eq:inst_regret_grid}の1ラウンドあたりの超過をホライズン全体で総和すると、粗い上界\((T-1)\{L\rho(\mathcal G)+\eta\}\)が得られる。
これらの設定では、この値は1次元で\(4.88\)から\(19.53\)、2次元で\(9.74\)から\(38.85\)の範囲にある。
35条件のいずれでも、この値は、\(T=10{,}000\)における40回の実行で求めたLiP-UCBの平均累積リグレットの5.1\%未満である。
この量は、各ラウンドの最大化誤差による超過の総和を抑える。独立に実行した格子上の最大化と厳密最大化のリグレット差を抑える量ではない。格子条件のもとでは、系~\ref{cor:finite_grid_maximization}の解析がこの超過をリグレットの次数に吸収するため、最終的な上界にこの粗い総和を別途加える必要はない。''',
 r'''系~\ref{cor:finite_grid_maximization}の証明では、各ラウンドの最大化誤差\(\zeta\)の総和\(T\zeta\)が上界に加わる。浮動小数点の許容幅を含めると、この総和は\((T-1)\{L\rho(\mathcal G)+\eta\}\)以下である。
これらの設定では、この値は1次元で\(4.88\)から\(19.53\)、2次元で\(9.74\)から\(38.85\)の範囲にある。
35条件のいずれでも、この値は、\(T=10{,}000\)における40回の実行で求めたLiP-UCBの平均累積リグレットの5.1\%未満である。
この量は、各ラウンドの最大化誤差による超過の総和を抑える。独立に実行した格子上の最大化と厳密最大化のリグレット差を抑える量ではない。格子条件のもとでは、系~\ref{cor:finite_grid_maximization}の解析が\(T\zeta\)をリグレットの次数に吸収するため、最終的な上界にこの総和を別途加える必要はない。''')

# 4. App G sentence
rep(r'''\(\overline f_t\)は\(L\)-Lipschitzなので、格子上の最大化点の損失は高々\(L\rho(\mathcal G)\)であり、この損失が\eqref{eq:inst_regret_grid}の1ラウンドあたりの超過である。''',
 r'''\(\overline f_t\)は\(L\)-Lipschitzなので、格子上の最大化点の損失は高々\(L\rho(\mathcal G)\)であり、この損失が系の証明で各ラウンドに加わる最大化誤差\(\zeta\)である。''')

# 5. D.4 opening
rep(r'''表~\ref{tab:prod-suite}に、\(\sigma\)を与えた四つの比較手法に対する、問題と観測モデルの35通りの組合せの結果をまとめる。
GridUCB coarseに対するLiP-UCBの勝・負・未決は、それぞれ9・26・0条件だった。
GridUCB matchedに対するLiP-UCBの勝・負・未決は、それぞれ20・15・0条件だった。
ZoomingとStoSOOに対するLiP-UCBの勝・負・未決は、いずれも35・0・0条件だった。
五つの手法の中でのLiP-UCBのリグレット中央値の順位は、1位が9条件、2位が11条件、3位が15条件であり、4位以下はなかった。
これらの結果は''', r'''表~\ref{tab:prod-suite}に、\(\sigma\)を与えた四つの比較手法に対する、問題と観測モデルの35通りの組合せの勝・負・未決と中央値の比の範囲をまとめる。
五つの手法の中でのLiP-UCBのリグレット中央値の順位は、1位が9条件、2位が11条件、3位が15条件であり、4位以下はなかった。
これらの結果は''')

# 6a. Table D.6: bold row minima
a = s.index(r'\label{tab:bernoulli-nine}'); b = s.index(r'\bottomrule', a)
block = s[a:b]
def bold_row(m):
    cells = [c.strip() for c in m.group(2).split('&')]
    vals = [int(c) for c in cells]; mn = min(vals)
    cells = [(r'\textbf{%s}' % c if int(c) == mn else c) for c in cells]
    return m.group(1) + ' & ' + ' & '.join(cells) + r' \\'
new_block, n = re.subn(r'^(\\texttt\{[^}]*\}) & ([0-9 &]+?) \\\\$', bold_row, block, flags=re.M)
assert n == 7, n
s = s[:a] + new_block + s[b:]
rep(r'''最終行は、七つの問題にわたるLiP-UCBの勝・負・未決の数であり、判定は表~\ref{tab:prod-suite}と同じ対応のあるブートストラップ信頼区間による。}''',
 r'''太字は各問題で中央値が最小の手法を示し、有意差を意味しない。最終行は、七つの問題にわたるLiP-UCBの勝・負・未決の数であり、判定は表~\ref{tab:prod-suite}と同じ対応のあるブートストラップ信頼区間による。}''')

# 6b. Table D.7: bold the smaller of LiP-UCB / GG
a = s.index(r'\label{tab:gg-comparison}'); b = s.index(r'\bottomrule', a)
block = s[a:b]
def bold_pair(m):
    x, y = int(m.group(2)), int(m.group(3))
    bx = r'\textbf{%d}' % x if x < y else str(x)
    by = r'\textbf{%d}' % y if y < x else str(y)
    return f'{m.group(1)} & {bx} & {by} & {m.group(4)}'
new_block, n = re.subn(r'^(\\texttt\{[^}]*\} & [^&]+?) & (\d+) & (\d+) & (.*)$', bold_pair, block, flags=re.M)
assert n == 10, n
s = s[:a] + new_block + s[b:]
rep(r'''比はLiP-UCBの中央値を反復平均法の中央値で割った値で、区間は同じシードの対を再標本化した95\%パーセンタイル・ブートストラップ信頼区間である。}''',
 r'''太字は各条件で中央値が小さい方の手法を示す。比はLiP-UCBの中央値を反復平均法の中央値で割った値で、区間は同じシードの対を再標本化した95\%パーセンタイル・ブートストラップ信頼区間である。}''')

# 7. Table D.8 paragraph: why GridUCB coarse is small
rep(r'''これらの列は参考値であり、表~\ref{tab:prod-suite}の比較には含めない。
図~\ref{fig:gaussian-remaining}に''', r'''これらの列は参考値であり、表~\ref{tab:prod-suite}の比較には含めない。
GridUCB coarseの累積リグレットが七つの問題のうち五つで最小となるのは、候補点が少ないためである。候補点が少ないと各点の観測回数が早く増え、信頼半径が早く縮むので、探索が早期に終わる。残る損失は格子の離散化誤差であり、これらの問題では小さい。一方、最大点が粗い格子点から離れている\texttt{triangle\_peak08}と\texttt{ridge\_2d}では、離散化誤差が残り、LiP-UCBの方が小さかった。
図~\ref{fig:gaussian-remaining}に''')

# 8. matched-variant wording
rep(r'''腕数をそろえた変種は、同じ離散化誤差と\(\sigma\sqrt{KT}\)を釣り合わせて\(K=(L\sqrt T/\sigma)^{2d/(d+2)}\)とする。''',
 r'''LiP-UCBと腕数をそろえた変種は、同じ離散化誤差と\(\sigma\sqrt{KT}\)を釣り合わせて\(K=(L\sqrt T/\sigma)^{2d/(d+2)}\)とする。この\(K\)は、LiP-UCBの統計項に対応するスケール\(\epsilon=(L^d\sigma^2/T)^{1/(d+2)}\)における解像度\((L/\epsilon)^d\)に等しい。''')
rep(r'''主比較の対象は、粗い格子のGridUCB、腕数をそろえたGridUCB、''', r'''主比較の対象は、粗い格子のGridUCB、LiP-UCBの最も細かいスケールと腕数をそろえたGridUCB、''')

assert 'eq:inst_regret_grid' not in s and 'lem:inst_regret_by_width' not in s
p.write_text(s); print('ok')
