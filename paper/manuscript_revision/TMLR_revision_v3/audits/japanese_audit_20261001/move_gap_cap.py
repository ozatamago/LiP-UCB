# -*- coding: utf-8 -*-
"""問題設定の式(gap-cap)と自明な上界の導出を付録Bの補題へ移し、問題設定には一文の注記を残す。"""
p='japanese_reference/main.tex'; s=open(p,encoding='utf-8').read()
old_ps = r"""ギャップ関数は $L$-Lipschitzであり、
\begin{align}
 |\Delta(x)-\Delta(y)|&=|f(y)-f(x)|\le L\|x-y\|,\notag\\
 0\le\Delta(x)&\le\min\{1,L\|x-x^\star\|\}\le\min\{1,L\sqrt d\}.\label{eq:gap-cap}
\end{align}
したがって、方策によらず $R_T\le T\min\{1,L\sqrt d\}$ である。
"""
new_ps = r"""値域の制約から $0\le\Delta(x)\le1$ であり、方策によらず $R_T\le T\min\{1,L\sqrt d\}$ が成り立つ（付録~\ref{app:noiseless_proofs}の補題~\ref{lem:gap-basic}）。
"""
assert s.count(old_ps)==1; s=s.replace(old_ps,new_ps)

old_app = r"""\subsection{二点間のギャップ評価}\label{app:proof_inst_regret_2L_d}
\phantomsection\label{v3:proof-ps-pair}
\begin{lemma}[二点間のギャップ評価と最近傍上界]"""
new_app = r"""\subsection{二点間のギャップ評価}\label{app:proof_inst_regret_2L_d}
\begin{lemma}[ギャップの基本性質]
\label{lem:gap-basic}
仮定~\ref{asm:lipschitz}の下で、ギャップ関数 $\Delta(x)=f^\star-f(x)$ は $L$-Lipschitzであり、任意の $x,y\in\X$ について
\begin{align}
 |\Delta(x)-\Delta(y)|&=|f(y)-f(x)|\le L\|x-y\|,\notag\\
 0\le\Delta(x)&\le\min\{1,L\|x-x^\star\|\}\le\min\{1,L\sqrt d\}.\label{eq:gap-cap}
\end{align}
したがって、任意の方策について $R_T\le T\min\{1,L\sqrt d\}$ である。
\end{lemma}
\begin{proof}
第一の式は $\Delta(x)-\Delta(y)=f(y)-f(x)$ と仮定~\ref{asm:lipschitz}による。
$\Delta(x)\ge0$ は $f^\star$ の最大性による。
$f(\X)\subseteq[0,1]$ から $\Delta(x)\le1$ であり、$\Delta(x^\star)=0$ と第一の式から $\Delta(x)\le L\|x-x^\star\|\le L\sqrt d$ である。最後の不等式は $[0,1]^d$ の直径が $\sqrt d$ であることによる。
$R_T=\sum_{t=1}^T\Delta_t$ に代入すれば最後の主張を得る。
\end{proof}

\phantomsection\label{v3:proof-ps-pair}
\begin{lemma}[二点間のギャップ評価と最近傍上界]"""
assert s.count(old_app)==1; s=s.replace(old_app,new_app)

old_c = r"全事象では節~\ref{sec:problem_setting}の自明な上界 $R_T\le T\min\{1,L\sqrt d\}$ が成り立つ。"
new_c = r"全事象では補題~\ref{lem:gap-basic}の自明な上界 $R_T\le T\min\{1,L\sqrt d\}$ が成り立つ。"
assert s.count(old_c)==1; s=s.replace(old_c,new_c)
open(p,'w',encoding='utf-8').write(s); print("moved")
