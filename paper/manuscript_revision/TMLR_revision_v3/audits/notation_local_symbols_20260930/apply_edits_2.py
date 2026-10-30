import pathlib
p = pathlib.Path('japanese_reference/main.tex')
s = p.read_text()
def rep(old, new, count=1):
    global s
    n = s.count(old); assert n == count, (n, old[:90]); s = s.replace(old, new)
def slice_replace(start_marker, end_marker, new, include_end=False):
    global s
    a = s.index(start_marker); b = s.index(end_marker, a)
    if include_end: b += len(end_marker)
    s = s[:a] + new + s[b:]

THM = r'\ref{thm:regret_bound_local_threshold_maintext}'
# ---- A. merged corollary (replaces cor 14, 14a, 14b) ----
slice_replace(r'\begin{corollary}[正のノイズを固定した領域]',
              '証明は付録~\\ref{v3:proof-expectation}に示す。\n', r'''以下では、固定した正のノイズ水準において、定理~'''+THM+r'''の上界が漸近的に既知のminimaxオーダーと一致することを示す。
比較対象である\citet[定理~9]{pmlr-v130-singh21a}の下界は期待累積リグレットに対する下界であるため、同じ評価量でminimaxオーダーを比較するために期待値上界へ移行する。

\begin{corollary}[正のノイズを固定した領域における期待累積リグレット]
\label{cor:fixed_positive_noise_rate}
定理~'''+THM+r'''の条件の下で、$d,L,\sigma>0,c,C_{\mathcal Z}$ を $T$ と独立に固定する。
$\delta\in(0,1)$ も $T$ と独立に固定すると、十分大きい $T$ では、少なくとも $1-\delta$ の確率で
\begin{equation}
 R_T=O_{d,c,C_{\mathcal Z}}\!\left(
 (L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right).
 \label{eq:positive-noise}
\end{equation}
さらに $\delta=T^{-2}$ とすると、十分大きい $T$ で
\begin{equation}
 \E[R_T]=O_{d,c,C_{\mathcal Z}}\!\left(
 (L^d\sigma^2\log T)^{1/(d+2)}T^{(d+1)/(d+2)}\right).
 \label{eq:expected-bound}
\end{equation}
したがって、固定した $d,L,\sigma>0$ の下で、期待累積リグレットの $T$ と $\log T$ への依存性は、\citet[定理~9]{pmlr-v130-singh21a}の対応するLipschitzクラスの下界と一致する。
\end{corollary}
証明は付録~\ref{v3:proof-positive-noise}に示す。
二つの式の隠れた定数は $d,c,C_{\mathcal Z}$ のみに依存するが、「十分大きい $T$」の閾値は固定した $L,\sigma$ にも依存する。
''', include_end=True)

# ---- B. merged proof (replaces three proofs) ----
slice_replace(r'\phantomsection\label{v3:proof-positive-noise}', r'\subsection{有限格子上での包絡線最大化}', r'''\phantomsection\label{v3:proof-positive-noise}
\begin{proof}[系~\ref{cor:fixed_positive_noise_rate}の証明]
\step{幾何項は統計項に漸近的に支配される。}
$\sigma>0$ なので、幾何項と統計項の比は
\begin{align}
 \frac{LT^{(d-1)/d}}{(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}}
 &=L^{1-d/(d+2)}\sigma^{-2/(d+2)}\Lambda_T^{-1/(d+2)}
      T^{(d-1)/d-(d+1)/(d+2)}\\
 &=\left(\frac L\sigma\right)^{2/(d+2)}
      \Lambda_T^{-1/(d+2)}T^{-2/(d(d+2))}.
\end{align}
固定した $L,\sigma,d$ に対し、$\Lambda_T>1$ と $2/(d(d+2))>0$ から比は0に収束する。
十分大きい $T$ では幾何項が統計項以下となり、定理~'''+THM+r'''の右辺は統計項の $2C_{d,c,C_{\mathcal Z}}$ 倍以下である。
これが式\eqref{eq:positive-noise}である。
この主張は各予算で較正した方策についてのものであり、
異なる $T$ に対する全実行で同時に成立する一つの確率事象を主張していない。

\step{期待累積リグレットへ移行する。}
$\delta=T^{-2}$ とする。実行に用いる信頼水準と、上界に代入する信頼水準は同一である。
良事象 $\mathcal E_T$ 上では定理~'''+THM+r'''の上界が成り立ち、全事象では式\eqref{eq:trivial-regret}の $R_T\le T\min\{1,L\sqrt d\}$ が成り立つ。
補題~\ref{lem:clean_event_probability}より $\Prob(\mathcal E_T^c)\le T^{-2}$ なので
\begin{align}
 \E[R_T]
 &=\E[R_T\ind_{\mathcal E_T}]+\E[R_T\ind_{\mathcal E_T^c}]\\
 &\le C_{d,c,C_{\mathcal Z}}\left[LT^{(d-1)/d}
   +(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right]
   +T^{-2}\,T\min\{1,L\sqrt d\}\\
 &\le C_{d,c,C_{\mathcal Z}}\left[LT^{(d-1)/d}
   +(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right]
   +T^{-1}.
 \label{eq:expected-split}
\end{align}
$\delta=T^{-2}$ では $\Lambda_T=\log(\pi^2T^4S_M/3)$ である。
式\eqref{eq:total-cells}と $a_T\ge\min\{1,LT^{-1/d}\}$ より、$T>L^d$ では
$S_M\le C_{\mathcal Z}(M+1)[1+C_d^{\mathrm{pack}}(32/c)^dT]$ であり、$M=O(\log T)$ なので、十分大きい $T$ では $\log S_M\le2\log T$、したがって $\Lambda_T\le7\log T$ である。
前段より十分大きい $T$ では幾何項は統計項以下であり、$T^{-1}$ も統計項以下である。
よって式\eqref{eq:expected-split}の右辺は、十分大きい $T$ で
$(L^d\sigma^2\log T)^{1/(d+2)}T^{(d+1)/(d+2)}$ の $d,c,C_{\mathcal Z}$ のみに依存する定数倍以下となり、式\eqref{eq:expected-bound}を得る。

\step{下界と比較する。}
\citet[定理~9]{pmlr-v130-singh21a}の下界は、ノイズ水準を固定したLipschitzクラスに対する期待累積リグレットの下界であり、$T^{(d+1)/(d+2)}(\log T)^{1/(d+2)}$ の次数をもつ。
式\eqref{eq:expected-bound}の $T$ と $\log T$ への依存性はこれと一致する。
\end{proof}
''')

# ---- C. downstream references and conclusion ----
rep(r'系~\ref{v3:cor-expectation}により、固定した $L,\sigma>0$ と $\delta=T^{-2}$ では、期待累積リグレットは',
    r'系~\ref{cor:fixed_positive_noise_rate}により、固定した $L,\sigma>0$ と $\delta=T^{-2}$ では、期待累積リグレットは')
rep(r'系~\ref{v3:cor-expectation}の証明で示した期待値への移行は、', r'系~\ref{cor:fixed_positive_noise_rate}の証明で示した期待値への移行は、')
rep(r'固定した $d,L,\sigma>0$ では統計項が漸近的に支配的となり、$T$ の指数は既知のminimax指数と一致する。アルゴリズムに与えるノイズ上限も0なら、有限スケールのLiP-UCBにも同じ幾何的次数が成立する。',
    r'固定した $d,L,\sigma>0$ では統計項が漸近的に支配的となり、$\delta=T^{-2}$ とした期待累積リグレットの $T$ と $\log T$ への依存性は既知のminimax下界と一致する。')

# ---- D. unify numbering: drop addedcorollary ----
rep(r'''\newtheorem{addedcorollary}{系}[theorem]
\renewcommand{\theaddedcorollary}{\thetheorem\alph{addedcorollary}}
''', '')
rep(r'\begin{addedcorollary}[ノイズなし累積リグレットのminimax評価]', r'\begin{corollary}[ノイズなし累積リグレットのminimax評価]')
assert s.count(r'\end{addedcorollary}') == 1
s = s.replace(r'\end{addedcorollary}', r'\end{corollary}')
for bad in ['addedcorollary', 'v3:cor-expectation', 'v3:cor-zero-noise', 'B_T(', 'eq:lip-noiseless', 'v3:proof-zero-noise', 'v3:proof-expectation']:
    assert bad not in s, bad
p.write_text(s); print('ok', len(s.splitlines()))
